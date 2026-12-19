"""Public reproducible fixtures, independent of the historical model outputs."""

import pytest
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from panel import measure
from pptx_v2 import review_pptx
from test_slides import CHART, COVER, STORY, _deck, _page, _text, cover, repairs, story


def _score(tmp_path, task, doc):
    path = tmp_path / "sample.pptx"
    doc.save(path)
    original = measure(task, path)
    frozen = original.copy()
    result = review_pptx(task, path, original)
    assert frozen == original
    assert len(result) >= 8 and all(type(v) is bool for v in result.values())
    assert "pptx_review_readable" not in result
    return result


def _brief():
    doc = _deck()
    for labels in [
        ("Service recovery", "April review"),
        ("Backlog", "March 240", "April 180", "Reduction 25%"),
    ]:
        page = _page(doc, "FFFFFF")
        for i, label in enumerate(labels):
            shape = _text(page, label, 40, 1, i + 1, 8, 1)
            shape.text_frame.paragraphs[0].runs[0].font.bold = True
    shapes = doc.slides[0].shapes
    for y in [1, 3]:
        shapes.add_shape(MSO_SHAPE.OVAL, Inches(10), Inches(y), Inches(1), Inches(1))
    return doc


def _panels(separate=False):
    doc = cover()
    page = doc.slides[0]
    for label in list(page.shapes)[:3]:
        backing = label
        if separate:
            backing = page.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, label.left, label.top, label.width, label.height
            )
            page.shapes._spTree.insert(2, backing._element)
        backing.fill.solid()
        backing.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
        label.text_frame.paragraphs[0].font.color.rgb = RGBColor.from_string("102941")
    return doc


@pytest.mark.parametrize("text", ["75%", "75 %", "75\u202f%"])
def test_correct_percentage(tmp_path, text):
    doc = story()
    doc.slides[2].shapes[2].text_frame.paragraphs[0].runs[0].text = text
    assert all(_score(tmp_path, STORY, doc).values())


@pytest.mark.parametrize("make", [cover, _panels, lambda: _panels(True)])
def test_two_legible_designs(tmp_path, make):
    assert all(_score(tmp_path, COVER, make()).values())


def test_grouped_native_art_and_inherited_title_size(tmp_path):
    doc = _brief()
    shapes = doc.slides[0].shapes
    shapes.add_group_shape([shapes[-2], shapes[-1]])
    assert all(_score(tmp_path, "slides-briefing", doc).values())


@pytest.mark.parametrize("fmt", ["0", '0"%"', r"0\%"])
def test_unscaled_values(tmp_path, fmt):
    doc = repairs()
    doc.slides[0].shapes[1].chart.plots[0].data_labels.number_format = fmt
    assert all(_score(tmp_path, CHART, doc).values())


@pytest.mark.parametrize("word", ["175%", "76%", "75.5%", "7 5%"])
def test_wrong_percentage(tmp_path, word):
    doc = story()
    doc.slides[2].shapes[2].text_frame.paragraphs[0].runs[0].text = word
    assert not _score(tmp_path, STORY, doc)["reuse_rate"]


@pytest.mark.parametrize(
    "error,key",
    [("tiny", "reuse_rate"), ("order", "closing_order"), ("invisible", "no_identical_ink_and_backing")],
)
def test_correct_percentage_cannot_mask_other_errors(tmp_path, error, key):
    doc = story()
    rate = doc.slides[2].shapes[2]
    para = rate.text_frame.paragraphs[0]
    para.runs[0].text = "75%"
    if error == "tiny":
        para.font.size = Pt(19)
    if error == "order":
        rate.top = Inches(5)
    if error == "invisible":
        para.font.color.rgb = RGBColor.from_string("FFF9EF")
    assert not _score(tmp_path, STORY, doc)[key]


@pytest.mark.parametrize("separate", [False, True])
def test_invisible_label(tmp_path, separate):
    doc = _panels(separate)
    label = next(s for s in doc.slides[0].shapes if s.text)
    label.text_frame.paragraphs[0].font.color.rgb = RGBColor.from_string("FFFFFF")
    checks = _score(tmp_path, COVER, doc)
    assert not checks["night_palette"] and not checks["no_identical_ink_and_backing"]


@pytest.mark.parametrize(
    "error,key",
    [
        ("invisible", "editable_geometry"),
        ("hidden", "editable_geometry"),
        ("overlap", "distinct_label_positions"),
        ("size", "title_scale"),
    ],
)
def test_brief_failures(tmp_path, error, key):
    doc = _brief()
    first = doc.slides[0].shapes
    second = doc.slides[1].shapes
    if error == "invisible":
        first[-1].fill.background()
        first[-1].line.fill.background()
    if error == "hidden":
        first[-1]._element.xpath("./*/p:cNvPr")[0].set("hidden", "1")
    if error == "overlap":
        second[2].top = second[1].top
    if error == "size":
        first[0].text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    assert not _score(tmp_path, "slides-briefing", doc)[key]


@pytest.mark.parametrize("error,key", [("scale", "whole_number_display"), ("clip", "data_in_axis_range")])
def test_wrong_chart_display(tmp_path, error, key):
    doc = repairs()
    chart = doc.slides[0].shapes[1].chart
    if error == "scale":
        chart.plots[0].data_labels.number_format = "0.00%"
    else:
        chart.value_axis.maximum_scale = 50
    assert not _score(tmp_path, CHART, doc)[key]


def test_full_bleed_backdrop_tolerates_rounded_page_width(tmp_path):
    doc = _panels()
    slide = doc.slides[0]
    slide.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
    backing = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, doc.slide_width, doc.slide_height)
    backing.fill.solid()
    backing.fill.fore_color.rgb = RGBColor.from_string("102941")
    slide.shapes._spTree.insert(2, backing._element)
    doc.slide_width = Inches(13.333)
    assert all(_score(tmp_path, COVER, doc).values())
    backing.width -= Pt(3)
    assert not _score(tmp_path, COVER, doc)["night_palette"]


def test_overlaid_backdrop_cannot_restore_palette(tmp_path):
    doc = _panels()
    slide = doc.slides[0]
    slide.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
    front = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, doc.slide_width, doc.slide_height)
    front.fill.solid()
    front.fill.fore_color.rgb = RGBColor.from_string("102941")
    assert not _score(tmp_path, COVER, doc)["night_palette"]
