"""Secondary rubric for trusted, already scored OOXML. Never overwrite frozen results."""

import re
from dataclasses import replace
from itertools import combinations

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE as Kind

if __package__:
    from . import slides
else:
    import slides


def _behind(text, previous, background):
    # Only unrotated opaque rectangular backings, wholly behind the editable label.
    if text.fill:
        return text.fill
    for b in reversed(previous):
        if not b.fill or not slides._overlap(b, text):
            continue
        if (
            b.kind == "rect"
            and not b.text
            and b.x <= text.x
            and b.y <= text.y
            and b.right >= text.right
            and b.bottom >= text.bottom
        ):
            return b.fill
        return ""
    return background


def _dark_enough_on_white(ink):
    if not re.fullmatch(r"[A-F0-9]{6}", ink):
        return False
    rgb = [int(ink[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
    lum = sum(x * w for x, w in zip(linear, (0.2126, 0.7152, 0.0722)))
    return 1.05 / (lum + 0.05) >= 3


def _pages(deck, checks, task):
    pages, backgrounds = [], []
    palette = checks.get("cover_copy", False)
    visible = True
    for slide in deck.slides:
        bg = slides._color(slide.element.find("p:cSld/p:bg/p:bgPr", slides._NS))
        shapes = [slides._shape(s._element) for s in slide.shapes]
        # Match the existing 0.1 pt on_slide tolerance for rounded widescreen widths.
        if shapes:
            first = shapes[0]
            if (
                first.kind == "rect"
                and not first.text
                and first.fill
                and first.x == first.y == 0
                and abs(first.w - deck.slide_width / 12700) <= 0.1
                and abs(first.h - deck.slide_height / 12700) <= 0.1
            ):
                bg = first.fill
        backgrounds.append(bg)
        palette &= bg == "102941"
        for i, shape in enumerate(shapes):
            if not shape.text:
                continue
            backing = _behind(shape, shapes[:i], bg)
            visible &= not (shape.ink and shape.ink == backing)
            palette &= (shape.ink == "FFFFFF" and backing == "102941") or (
                backing == "FFFFFF" and _dark_enough_on_white(shape.ink)
            )
        pages.append(shapes)
    checks["no_identical_ink_and_backing"] = visible
    if task == "slides-lighthouse":
        checks["night_palette"] = palette
    elif len(pages) == 3:
        # Normalize only the third-page numerical field. Re-evaluate order, font and counts.
        pages[2] = [replace(s, text="75 %") if s.text == "75%" else s for s in pages[2]]
        revised = slides._reuse(pages, backgrounds, deck.slide_width / 12700, deck.slide_height / 12700)
        for key in ("ordered_copy", "reuse_rate", "closing_order"):
            checks[key] = revised[key]


def _walk(shapes):
    for s in shapes:
        if s._element.xpath('./*/p:cNvPr[@hidden="1" or @hidden="true" or @hidden="on"]'):
            continue
        if s.shape_type == Kind.GROUP:
            yield from _walk(s.shapes)
        else:
            yield s


def _painted(s):
    if s.shape_type != Kind.AUTO_SHAPE or s.text.strip() or min(s.width, s.height) <= 0:
        return False

    def blank(where):
        return bool(s._element.xpath(where + "/a:noFill | " + where + '/a:solidFill/*/a:alpha[@val="0"]'))

    return not (blank("p:spPr") and blank("p:spPr/a:ln"))


def _brief(deck, checks):
    pages = [list(_walk(slide.shapes)) for slide in deck.slides]
    checks["editable_geometry"] = bool(pages) and sum(_painted(s) for s in pages[0]) >= 2
    checks["native_shapes"] = all(
        s.shape_type in {Kind.AUTO_SHAPE, Kind.TEXT_BOX, Kind.LINE} for page in pages for s in page
    )
    checks["visible_pages"] = all(s.element.get("show") not in {"0", "false"} for s in deck.slides)
    if len(pages) != 2:
        return
    texts = [[s for s in page if s.has_text_frame and s.text.strip()] for page in pages]
    checks["visible_labels"] = all(
        set(keys) <= {s.text for s in page}
        for page, keys in zip(
            texts,
            [("Service recovery", "April review"), ("Backlog", "March 240", "April 180", "Reduction 25%")],
        )
    )
    checks["title_scale"] = any(
        sizes and all(size is not None and size.pt >= 36 for size in sizes)
        for s in texts[0]
        if s.text == "Service recovery"
        for sizes in [
            [r.font.size or p.font.size for p in s.text_frame.paragraphs for r in p.runs if r.text.strip()]
        ]
    )
    # Shapes with identical rectangles in the same coordinate system obscure one another.
    checks["distinct_label_positions"] = not any(
        a._element.getparent() is b._element.getparent()
        and (a.left, a.top, a.width, a.height) == (b.left, b.top, b.width, b.height)
        for page in texts
        for a, b in combinations(page, 2)
    )


def _repairs(deck, checks):
    (chart,) = [s.chart for s in deck.slides[0].shapes if s.has_chart]
    axis = chart.value_axis
    checks["data_in_axis_range"] = (axis.maximum_scale is None or axis.maximum_scale >= 92) and (
        axis.minimum_scale is None or axis.minimum_scale < 76
    )
    # A percent operator multiplies the given whole numbers by 100. A quoted or escaped % does not.
    # Series-level overrides take precedence over plot-wide formatting.
    bars = slides._find(chart._chartSpace, "c:chart/c:plotArea/c:barChart")
    fmt = slides._find(bars, "c:ser/c:dLbls/c:numFmt")
    if fmt is None:
        fmt = slides._find(bars, "c:dLbls/c:numFmt")
    pattern = fmt.get("formatCode", "") if fmt is not None else ""
    positive = re.sub(r'"[^"]*"|\\.', "", pattern).split(";")[0]
    checks["whole_number_display"] = "%" not in positive


def review_pptx(task, path, raw):
    """Call after panel.measure. Unsupported visuals need human review."""
    checks = raw.copy()
    if task not in {*slides.TASKS, "slides-briefing"} or len(raw) < 8:
        return checks
    try:
        deck = Presentation(path)
        if task == "slides-briefing":
            _brief(deck, checks)
        elif raw.get("valid_presentation") and raw.get("native_objects") and raw.get("page_count"):
            if task == "slides-repairs":
                _repairs(deck, checks)
            else:
                _pages(deck, checks, task)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        checks["pptx_review_readable"] = False
    return checks
