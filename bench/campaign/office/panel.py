"""Generate Office files in memory and invoke Bird's CLI parser and checker.

Run with python panel.py > results.json. Exit 1 signals a contract disagreement.
Readiness probes intentionally exceed the structural CLI contract.
"""

from __future__ import annotations

import json
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.shared import Inches
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE

from birds import office_check


def slides(kind):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    if kind == "notes":
        slide.notes_slide.notes_text_frame.text = "Notes only"
    elif kind == "missing":
        slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = "Graphique"
    elif kind == "spaces":
        slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = " \u200b\ufeff"
    elif kind == "title":
        slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = "Revenue"
    elif kind == "scatter":
        xy = XyChartData()
        xy.add_series("Net").add_data_point(0, -2)
        slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, 0, 0, Inches(4), Inches(3), xy)
    elif kind != "blank":
        data = CategoryChartData()
        data.categories = ["A", "B"]
        data.add_series("Net", [None, None] if kind == "empty" else [0, -5])
        if kind == "partial":
            data.add_series("Tax", [None, None])
        parent = slide.shapes.add_group_shape().shapes if kind == "group" else slide.shapes
        chart = parent.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, 0, 0, Inches(4), Inches(3), data).chart
        if kind == "nan":
            for val in chart.series[0]._element.xpath("./c:val//c:pt/c:v"):
                val.text = "NaN"
        if kind == "two":
            deck.slides.add_slide(deck.slide_layouts[6]).shapes.add_chart(
                XL_CHART_TYPE.LINE, 0, 0, Inches(4), Inches(3), data
            )
    return deck


def word(kind):
    doc = Document()
    if kind == "header":
        doc.sections[0].header.add_paragraph("Report")
    elif kind == "footer":
        doc.add_paragraph("Report")
        doc.sections[0].footer.add_table(1, 1, Inches(2)).cell(0, 0).text = "Totals"
    elif kind == "tabs":
        doc.add_paragraph("A\tB\nC\tD")
    elif kind == "spaces":
        doc.add_paragraph(" \u200b\ufeff")
    elif kind == "plain":
        doc.add_paragraph("合計")
    elif kind != "blank":
        doc.add_paragraph("Totals")
        t = doc.add_table(1, 2)
        cell = t.cell(0, 0)
        if kind == "nested":
            cell.add_table(1, 1).cell(0, 0).text = "0"
        elif kind == "merged":
            cell.merge(t.cell(0, 1)).text = "€50"
        elif kind == "empty":
            cell.text = "\t\u200b\ufeff"
        elif kind == "hidden":
            cell.paragraphs[0].add_run("invisible").font.hidden = True
        else:
            cell.text = "Total"
            doc.add_table(1, 1).cell(0, 0).text = "2"
    return doc


def workbook(kind):
    book = Workbook()
    tab = book.active
    tab.title = "Résultats"
    vals = {
        "zero": 0,
        "flag": False,
        "formula": "=1+2",
        "spaces": " \u200b\ufeff",
        "label": "Graphique",
        "error": "=#REF!",
        "name": 42,
    }
    if kind in vals:
        tab["A1"] = vals[kind]
    elif kind == "format":
        tab["A4"].number_format = "0.00"
    elif kind == "hidden":
        tab.sheet_state = "hidden"
        tab["A1"] = 3
        book.create_sheet("Blank")
    elif kind != "blank":
        tab.append(["Label", "Amount"])
        tab.append(["A", 0])
        tab.append(["B", 9])
        for pos in ["D2", "D20"] if kind == "double" else ["D2"]:
            chart = BarChart()
            if kind != "empty":
                col = 3 if kind == "missing" else 1 if kind == "text" else 2
                chart.add_data(Reference(tab, min_row=2, max_row=3, min_col=col))
                if kind == "dangling":
                    chart.series[0].val.numRef.f = "'Absent'!$B$2:$B$3"
            tab.add_chart(chart, pos)
    return book


# The oracle comes from each recipe's input, without using any Bird readers.
# "readiness" asks whether the result is usable beyond the command's stated contract.
MATRIX = {
    "pptx": (
        slides,
        [
            ("blank", False, ""),
            ("notes", False, ""),
            ("spaces", False, ""),
            ("title", False, "--slides 2"),
            ("missing", False, "--charts 1"),
            ("column", True, "--slides 1 --charts 1"),
            ("group", True, "--charts 1"),
            ("two", True, "--slides 2 --charts 2"),
            ("scatter", True, "--charts 1"),
            ("empty", False, "--charts 1"),
            ("partial", False, "--charts 1"),
            ("nan", False, "--charts 1"),
        ],
    ),
    "docx": (
        word,
        [
            ("blank", False, ""),
            ("spaces", False, ""),
            ("plain", True, ""),
            ("header", False, ""),
            ("footer", False, "--tables 1"),
            ("tabs", False, "--tables 1"),
            ("nested", True, "--tables 1"),
            ("merged", True, "--tables 1"),
            ("empty", False, "--tables 1"),
            ("two", True, "--tables 2"),
            ("hidden", False, "--tables 1", "readiness"),
        ],
    ),
    "xlsx": (
        workbook,
        [
            ("blank", False, ""),
            ("format", False, ""),
            ("hidden", False, ""),
            ("spaces", False, ""),
            ("zero", True, "--sheet Résultats"),
            ("flag", True, ""),
            ("formula", True, ""),
            ("name", False, "--sheet Résultats --sheet Other"),
            ("label", False, "--charts 1"),
            ("empty", False, "--charts 1"),
            ("double", True, "--charts 2"),
            ("single", True, "--charts 1"),
            ("missing", False, "--charts 1", "readiness"),
            ("text", False, "--charts 1", "readiness"),
            ("dangling", False, "--charts 1", "readiness"),
            ("error", False, "", "readiness"),
        ],
    ),
}


def run():
    rows = []
    with TemporaryDirectory() as path:
        for ext, (build, cases) in MATRIX.items():
            file = Path(path) / ("synthetic." + ext)
            for name, expected, args, *scope in cases:
                data = BytesIO()
                build(name).save(data)
                file.write_bytes(data.getvalue())
                out, err = StringIO(), StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    status = office_check.main([str(file), *args.split()])
                result = json.loads(out.getvalue())
                assert status == int(not result["ok"]) and not err.getvalue()
                assert file.read_bytes() == data.getvalue() and path not in out.getvalue()
                assert result["code"] not in {"dependency", "unreadable"}, (ext, name, result["code"])
                rows.append(
                    dict(
                        format=ext,
                        case=name,
                        scope=scope[0] if scope else "contract",
                        options=args,
                        expected_ok=expected,
                        observed=result["code"],
                        matched=result["ok"] is expected,
                    )
                )
    return rows


if __name__ == "__main__":
    rows = run()
    summary = {
        k: {"matched": sum(r["matched"] for r in rows if r["scope"] == k), "cases": sum(r["scope"] == k for r in rows)}
        for k in ("contract", "readiness")
    }
    print(json.dumps({"summary": summary, "results": rows}, indent=2, ensure_ascii=False))
    raise SystemExit(int(any(not r["matched"] and r["scope"] == "contract" for r in rows)))
