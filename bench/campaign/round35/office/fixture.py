"""Small synthetic Office outputs with an editable chart, table or spreadsheet."""
import sys
from pathlib import Path
from docx import Document
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference


def write(path):
    if path.suffix == ".xlsx":
        doc = Workbook()
        ws = doc.active
        ws.title = "Sales"
        ws.append(["Site", "Units", "Price", "Sales"])
        ws.append(["Nice", 5, 10])
        ws.append(["Metz", 3, 10])
        ws.insert_rows(3)
        ws["A3"], ws["B3"], ws["C3"] = "Lille", 2, 15
        for n in range(2, 5):
            ws[f"D{n}"] = f"=B{n}*C{n}"
        ws["D5"] = "=SUM(D2:D4)"
        chart = BarChart()
        chart.add_data(Reference(ws, min_col=4, min_row=1, max_row=4), titles_from_data=True)
        chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=4))
        ws.add_chart(chart, "F2")
    elif path.suffix == ".pptx":
        doc = Presentation()
        for title in ("Revenus", "Équipe", "Répartition"):
            slide = doc.slides.add_slide(doc.slide_layouts[5])
            slide.shapes.title.text = title
        data = CategoryChartData()
        data.categories = ["Nice", "Lille", "Metz"]
        data.add_series("Sales", [50, 30, 30])
        slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(8), Inches(4), data)
    else:
        doc = Document()
        doc.add_heading("Rapport des ventes", 0)
        table = doc.add_table(rows=2, cols=2)
        for cell, value in zip(table._cells, ["Ville", "Total", "Nice", "50"]):
            cell.text = value
    doc.save(path)


def inspect(path):
    if path.suffix == ".xlsx":
        ws = load_workbook(path)["Sales"]
        assert [ws[f"D{i}"].value for i in range(2, 5)] == [f"=B{i}*C{i}" for i in range(2, 5)]
        assert ws["D5"].value == "=SUM(D2:D4)"
        assert len(ws._charts) == 1 and ws._charts[0].series[0].val.numRef.f.endswith("!$D$2:$D$4")
    elif path.suffix == ".pptx":
        doc = Presentation(path)
        assert len(doc.slides) == 3 and doc.slides[-1].shapes.title.text == "Répartition"
        assert tuple(doc.slides[-1].shapes[-1].chart.series[0].values) == (50, 30, 30)
    else:
        doc = Document(path)
        assert doc.tables[0].cell(1, 1).text == "50"
    print("Office verified")


if __name__ == "__main__":
    (write if sys.argv[1] == "build" else inspect)(Path(sys.argv[2]))
