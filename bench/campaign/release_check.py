"""Release gate. Recompute the public dashboard without changing the checkout."""
import os
from dashboard import ROOT, dashboard, generate, readme


def main():
    for item, expected in generate().items():
        if (ROOT / item).read_bytes() != expected.encode():
            raise SystemExit(f"Out of date: {item}. Run bench/campaign/publish_results.py")
    for lang, file in (("en", "README.md"), ("fr", "docs/fr.md"), ("en", "bench/README.md"),
                       ("fr", "bench/resultats.md"), ("fr", "bench/campaign/README.md"),
                       ("fr", "bench/quality/README.md")):
        path = ROOT.parents[1] / file
        render = readme if file in ("README.md", "docs/fr.md") else dashboard
        section = "\n".join(render(lang == "en", os.path.relpath(ROOT, path.parent)))
        if section not in path.read_text(encoding="utf-8"):
            raise SystemExit(f"Out of date: {file}. Run bench/campaign/publish_results.py")
    print("Release dashboards match the registered trial receipts.")


if __name__ == "__main__":
    main()
