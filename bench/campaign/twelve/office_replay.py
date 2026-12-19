"""Reproduce the Office controls on synthetic fixtures. No inference or external files."""
from __future__ import annotations

import contextlib
import csv
import io
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
QUALITY = REPO / "bench/quality"
sys.path[:0] = [str(REPO), str(QUALITY), str(QUALITY / "audit/word")]

import mutations
import panel
import pptx_v2
import test_pptx_v2
import test_slides as slides
from birds import office_check


def convert(folder, paths):
    profile = (folder / "profile").as_uri()
    subprocess.run(
        ["soffice", f"-env:UserInstallation={profile}", "--headless", "--norestore",
         "--convert-to", "pdf", "--outdir", str(folder), *map(str, paths)],
        cwd=folder, capture_output=True, check=True, timeout=100,
    )


def words(pdf):
    data = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"], timeout=30)
    tree = ElementTree.fromstring(data)
    return [[(w.text, w.attrib) for w in p.findall(".//{*}word")] for p in tree.findall(".//{*}page")]


def measure(folder):
    fixtures = {slides.COVER: slides.cover(), slides.CHART: slides.repairs(), slides.STORY: slides.story(),
                "slides-briefing": test_pptx_v2._brief()}
    fixtures.update({"word-" + k: mutations.fixture(k) for k in mutations.BASE})
    paths = {}
    for task, doc in fixtures.items():
        dest = folder / (task + (".pptx" if task.startswith("slides-") else ".docx"))
        doc.save(dest)
        if not panel.package(dest):
            raise ValueError(f"{task} cannot be reopened")
        paths[task] = dest
    brief = fixtures["slides-briefing"]
    title = brief.slides[0].shapes[0].text_frame.paragraphs[0]
    if title.font.size.pt != 40 or title.runs[0].font.size is not None:
        raise ValueError("This title must inherit 40 pt from its paragraph")
    title.runs[0].font.size = title.font.size
    explicit = folder / "explicit.pptx"
    brief.save(explicit)
    convert(folder, [*paths.values(), explicit])
    left, right = (words(p.with_suffix(".pdf")) for p in (paths["slides-briefing"], explicit))
    if len(left) != 2 or not left[0] or left != right or not all(panel.measure("slides-briefing", explicit).values()):
        raise ValueError("Recheck inherited typography with this rendering engine")
    output = io.StringIO()
    table = csv.writer(output, lineterminator="\n")
    table.writerow(["task", "cli_exit", "pages", "original_passed", "original_total", "original_failed",
                    "pdf_passed", "pdf_total", "pptx_v2_passed", "pptx_v2_total"])
    for task, path in paths.items():
        pdf = path.with_suffix(".pdf")
        info = subprocess.check_output(["pdfinfo", str(pdf)], text=True, timeout=30, env={**os.environ, "LC_ALL": "C"})
        pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M)[1])
        fields = panel.measure(task, path, pdf=pdf)
        native = {k: v for k, v in fields.items() if not k.startswith("pdf_")}
        rendered = [v for k, v in fields.items() if k.startswith("pdf_")]
        v2 = pptx_v2.review_pptx(task, path, native.copy()) if path.suffix == ".pptx" else {}
        with contextlib.redirect_stdout(io.StringIO()):
            status = office_check.main([str(path)])
        table.writerow([task, status, pages, sum(native.values()), len(native), " ".join(k for k, v in native.items() if not v),
                        sum(rendered), len(rendered), sum(v2.values()) if v2 else "", len(v2) if v2 else ""])
    return output.getvalue()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report = measure(Path(tmp))
    if sys.argv[1:] == ["--check"] and report != (HERE / "office.csv").read_text():
        raise SystemExit("Results differ. Check the LibreOffice version and installed fonts.")
    print(report, end="")
