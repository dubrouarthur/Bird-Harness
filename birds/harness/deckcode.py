from __future__ import annotations

import io
import json
import re
import zipfile

NS = "urn:bird:deck:1"


def _descriptor(code: str, manifest: dict) -> bytes:
    from xml.sax.saxutils import escape

    xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<deck xmlns="{NS}"><script>{escape(code)}</script><manifest>{escape(json.dumps(manifest, ensure_ascii=False))}</manifest></deck>'
    return xml.encode("utf-8")


def embed(data: bytes, code: str, manifest: dict) -> bytes:
    zin = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    rels_name = "ppt/_rels/presentation.xml.rels"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in zin.infolist():
            if item.filename in ("customXml/birdDeck.xml",):
                continue
            body = zin.read(item.filename)
            if item.filename == "[Content_Types].xml" and b"/customXml/birdDeck.xml" not in body:
                body = body.replace(
                    b"</Types>",
                    b'<Override PartName="/customXml/birdDeck.xml" ContentType="application/xml"/></Types>',
                )
            elif item.filename == rels_name and b"birdDeck.xml" not in body:
                body = body.replace(
                    b"</Relationships>",
                    b'<Relationship Id="rIdBirdDeck" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" Target="../customXml/birdDeck.xml"/></Relationships>',
                )
            z.writestr(item, body)
        z.writestr("customXml/birdDeck.xml", _descriptor(code, manifest))
    return out.getvalue()


def embedded(data: bytes) -> tuple[str, dict] | None:
    from xml.etree import ElementTree as ET

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            raw = z.read("customXml/birdDeck.xml")
        root = ET.fromstring(raw)
        code = root.findtext(f"{{{NS}}}script") or ""
        man = json.loads(root.findtext(f"{{{NS}}}manifest") or "{}")
        return (code, man) if code.strip() and isinstance(man, dict) else None
    except (KeyError, zipfile.BadZipFile, ET.ParseError, ValueError):
        return None


def package_problems(data: bytes) -> list[str]:
    from xml.etree import ElementTree as ET

    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            if not name.endswith(".rels"):
                continue
            try:
                rels = ET.fromstring(z.read(name))
            except ET.ParseError:
                out.append(f"{name} is not readable")
                continue
            for r in rels:
                kind = str(r.get("Type") or "").rsplit("/", 1)[-1]
                target = str(r.get("Target") or "")
                if r.get("TargetMode") == "External":
                    if kind != "hyperlink":
                        out.append(
                            f"a {kind} linked from outside the file ({target[:60]}): only pictures given by Bird, inside the deck"
                        )
                    elif not re.match("(?i)(?:https?://|mailto:)", target):
                        out.append(f"a link to {target[:60]}: only web (https) and mail addresses")
                elif kind in ("oleObject", "package", "video", "audio", "media") and (
                    not name.startswith("ppt/charts/")
                ):
                    out.append(f"an embedded {kind}: a deck holds no embedded object, movie or sound")
    return list(dict.fromkeys(out))
