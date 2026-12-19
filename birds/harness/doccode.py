from __future__ import annotations

import io
import json
import re
import zipfile

KINDS = {
    "docx": {"rels": "word/_rels/document.xml.rels", "what": "document"},
    "xlsx": {"rels": "xl/_rels/workbook.xml.rels", "what": "workbook"},
}
PART = "customXml/birdDoc.xml"
NS = "urn:bird:doc:1"


def embed(data: bytes, code: str, manifest: dict, kind: str) -> bytes:
    from xml.sax.saxutils import escape

    xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<doc xmlns="{NS}"><script>{escape(code)}</script><manifest>{escape(json.dumps(manifest, ensure_ascii=False))}</manifest></doc>'
    rels = KINDS[kind]["rels"]
    zin = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in zin.infolist():
            if item.filename == PART:
                continue
            body = zin.read(item.filename)
            if item.filename == "[Content_Types].xml" and f"/{PART}".encode() not in body:
                body = body.replace(
                    b"</Types>",
                    f'<Override PartName="/{PART}" ContentType="application/xml"/></Types>'.encode(),
                )
            elif item.filename == rels and b"birdDoc.xml" not in body:
                body = body.replace(
                    b"</Relationships>",
                    b'<Relationship Id="rIdBirdDoc" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" Target="../customXml/birdDoc.xml"/></Relationships>',
                )
            z.writestr(item, body)
        z.writestr(PART, xml.encode("utf-8"))
    return out.getvalue()


def embedded(data: bytes) -> tuple[str, dict] | None:
    from xml.etree import ElementTree as ET

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            raw = z.read(PART)
        root = ET.fromstring(raw)
        code = root.findtext(f"{{{NS}}}script") or ""
        man = json.loads(root.findtext(f"{{{NS}}}manifest") or "{}")
        return (code, man) if code.strip() and isinstance(man, dict) else None
    except (KeyError, zipfile.BadZipFile, ET.ParseError, ValueError):
        return None


def package_problems(data: bytes, kind: str) -> list[str]:
    from xml.etree import ElementTree as ET

    charts = ("word/charts/", "xl/charts/")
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
                typ = str(r.get("Type") or "").rsplit("/", 1)[-1]
                target = str(r.get("Target") or "")
                if r.get("TargetMode") == "External":
                    if typ != "hyperlink":
                        out.append(
                            f"a {typ} linked from outside the file ({target[:60]}): only pictures given by Bird"
                        )
                    elif not re.match("(?i)(?:https?://|mailto:)", target):
                        out.append(f"a link to {target[:60]}: only web (https) and mail addresses")
                elif typ in (
                    "oleObject",
                    "package",
                    "video",
                    "audio",
                    "media",
                    "attachedTemplate",
                    "subDocument",
                ) and (not name.startswith(charts)):
                    out.append(f"an embedded {typ}: a {KINDS[kind]['what']} holds no embedded object or file")
    return list(dict.fromkeys(out))
