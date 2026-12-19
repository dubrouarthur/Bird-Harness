"""Experimental, task-specific Word checks layered over the unchanged public rubric.

This checks the four published synthetic briefs, not arbitrary business semantics.
The evaluator sees the task ID and OOXML, never the mutation name or expected class.
"""
from __future__ import annotations

import re
from unicodedata import normalize
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn


def norm(t):
    return " ".join(normalize("NFKC", t).casefold().replace("‑", "-").replace("‐","-")
                    .replace("−","-").replace("’","'").split())


def has(pattern, text):
    return bool(re.search(pattern, text))


def negative(s):
    return has(r"\b(?:not|never|no longer|without approval|unapproved|denied|disapproved|"
               r"aucun[e]?|non|pas|jamais|nullement|refusé[e]?|annulé[e]?|interdit[e]?)\b|n't\b", s)


def number(n):
    return rf"(?<![\d.,+\-]){n}(?!\d|[.,]\d)"


def money(s):
    """Read signed whole EUR amounts without confusing decimal parts or quantities."""
    n=r"[+-]?\s*(?:\d{1,3}(?:[ ,.]\d{3})+|\d+)"
    currency=r"(?<![a-z])(?:eur|euros?|€)(?![a-z])"
    pattern=rf"(?<![\d.,+\-])({n})\s*{currency}|{currency}\s*({n})(?!\d|[.,]\d)"
    return [int(re.sub(r"[ .,]", "", a or b)) for a,b in re.findall(pattern,s)]


def visible_text(doc):
    return not any(run.text.strip() and run.font.hidden for p in doc.paragraphs for run in p.runs)


def all_bold(row):
    for cell in row.cells:
        runs=[r for p in cell.paragraphs for r in p.runs if r.text.strip()]
        if not runs or not all(r.bold is True for r in runs):
            return False
    return True


def running_stories(doc, kind):
    section=doc.sections[0]
    yield getattr(section,kind)
    if section.different_first_page_header_footer:
        yield getattr(section,'first_page_'+kind)
    if doc.settings.odd_and_even_pages_header_footer and len(doc.paragraphs)>0:
        yield getattr(section,'even_page_'+kind)


def live_pages(footer):
    """Ignore caches only while inside an actual field, never in adjacent runs."""
    tokens=[]
    cmd=None
    for e in footer._element.iter():
        if e.tag==qn("w:fldSimple"):
            if e.get(qn("w:fldLock"),"0").lower() in {"1","true","on"}:return False
            code=e.get(qn("w:instr"),"").upper().split()
            if not code:return False
            tokens.append("{"+code[0]+"}")
        elif e.tag==qn("w:fldChar"):
            mode=e.get(qn("w:fldCharType"))
            if mode=="begin":
                if cmd is not None or e.get(qn("w:fldLock"),"0").lower() in {"1","true","on"}:return False
                cmd=""
            elif mode=="end":
                if not cmd or not cmd.split():return False
                tokens.append("{"+cmd.upper().split()[0]+"}")
                cmd=None
        elif e.tag==qn("w:instrText") and cmd is not None:
            cmd+=e.text or ""
        elif e.tag==qn("w:t") and cmd is None and not any(a.tag==qn("w:fldSimple") for a in e.iterancestors()):
            tokens.append(e.text or "")
    return cmd is None and " ".join("".join(tokens).split())=="Page {PAGE} sur {NUMPAGES}"


def briefing(doc,checks):
    ps=doc.paragraphs
    manual=[p for p in ps if p._p.xpath('.//w:br[@w:type="page"]')]
    heads=[p for p in ps if p.style.name=="Heading 1"]
    if len(manual)!=1 or len(heads)!=1:
        checks["logical_order"]=False
        return
    br=manual[0]
    body=list(doc._element.body)
    b=body.index(br._p)
    h=body.index(heads[0]._p)
    checks["logical_order"]=bool(not br.text.strip() and len(doc.sections)==1
        and not any(p.paragraph_format.page_break_before for p in ps)
        and body[0] is ps[0]._p and b<h and len(doc.tables)==1 and h<body.index(doc.tables[0]._tbl))
    s=norm(" ".join(p.text for p in ps[1:] if body.index(p._p)<b))
    reg=has(number(48)+r"\s+(?:personnes\s+)?inscrit(?:e)?s\b|\binscrit(?:e)?s\s*[:=]\s*"+number(48),s)
    attendance=has(number(36)+r"\s+(?:personnes\s+)?(?:étaient\s+|sont\s+|ont\s+été\s+)?présente?s\b|\bprésente?s\s*[:=]\s*"+number(36),s)
    checks["input_counts"]=reg and attendance and not negative(s)
    rates=re.findall(r"(?<![\d.,+\-])([+\-]?\s*\d+(?:[.,]\d+)?)\s*%",s)
    checks["attendance"]=bool(rates) and all(z.strip()==str(round(100*36/48)) for z in rates)
    checks["table_header"]=bool(len(doc.tables)==1 and doc.tables[0].rows and all_bold(doc.tables[0].rows[0]))


def minutes(doc,checks,path):
    with ZipFile(path) as z:
        checks["no_images"]=not any(k.startswith('word/media/') for k in z.namelist())
    ps=[norm(p.text) for p in doc.paragraphs if p.text.strip()]
    checks["section_shape"]=len(ps)==9 and not doc.tables and len(doc.sections)==1
    if not checks["section_shape"] or not checks["outline"]:return
    for lang,start,approved,deferred,quotes,date,early in [
        ("fr",2,"approuvé","reporté","deux devis","12 juin 2027",r"\bavant\b"),
        ("en",6,"approved","deferred","two quotes","12 june 2027",r"\b(?:before|prior to)\b"),
    ]:
        first,second,follow=ps[start:start+3]
        checks["approval_"+lang]=(has(r"\bl-17\b",first) and has(rf"\b{approved}\b",first)
            and not negative(first) and money(first)==[4800] and not has(r"\bl-(?!17\b)\d+",first))
        checks["deferral_"+lang]=(has(r"\bl-23\b",second) and has(rf"\b{deferred}\b",second)
            and has(rf"\b{quotes}\b",second) and not negative(second) and not has(r"\bl-(?!23\b)\d+",second))
        checks["follow_up_"+lang]=any(
            has(r"\bfinance\b",s) and has(r"\bl-17\b",s) and has(r"\b"+date+r"\b",s)
            and has(early,s) and not negative(s) and not has(r"\bl-(?!17\b)\d+",s)
            and has(r"\b(?:vérifi\w*|verif\w*|contrôl\w*|check\w*|review\w*)\b",s)
            and not has(r"\bfinance\s+(?:confiera|délègue|delegates)\b",s)
            for s in re.split(r"[.!?]",follow))


def policy(doc,checks):
    checks["dynamic_page_count"]=all(live_pages(s) for s in running_stories(doc,"footer"))
    ps=[norm(p.text) for p in doc.paragraphs if p.text.strip()]
    if not checks["outline"]:return
    opening=ps[ps.index('déclenchement')+1:ps.index('mode dégradé')]
    register=opening[1] if len(opening)>=2 else ""
    first=opening[0] if opening else ""
    checks["trigger"]=(has(r"\bresponsable de quart\b",first) and has(number(30)+r"\s+minutes\b",first)
        and has(r"\b(?:déclench\w*|activ\w*|lanc\w*)\b",first) and "réseau" in first
        and has(r"\b(?:perte|panne|sans|coupure|interruption|indisponibilité|absence)\b",first)
        and not negative(first))
    checks["paper_record"]=("registre papier" in register and "référence" in register and not negative(register))
    checks["reconciliation"]=checks["reconciliation"] and any(
        has(number(24)+r"\s+heures\b",s) and "écarts" in s and not negative(s) for s in ps[ps.index("reprise")+1:])
    checks["one_table"]=len(doc.tables)==1


def sourcing(doc,checks):
    ps=[norm(p.text) for p in doc.paragraphs if p.text.strip()]
    if not checks["outline"]:return
    rec=ps[ps.index("recommendation")+1:]
    checks["one_table"]=len(doc.tables)==1
    if len(rec)!=2:return
    winner,exclude=rec
    eur=money(winner)
    checks["winner"]=(has(r"^select (?:the )?cobalt\b",winner)
        and 6300 in eur and not any(v<0 for v in eur) and not negative(winner))
    checks["savings"]=(has(r"\bindigo\b",winner) and 120 in eur
        and has(r"\b(?:sav\w*|less|cheaper|below|lower|difference)\b",winner) and not negative(winner))
    numbers=re.findall(r"(?<![\d.+-])(\d+)\s*[- ]?days?\b",exclude)
    # A comparison may state the limit first, but the limit cannot be assigned to 16.
    bad_limit=has(r"\b16[ -]days? (?:limit|maximum|cap|threshold)\b|\b(?:limit|maximum|cap|threshold) (?:of |is )?16\b",exclude)
    checks["lead_time"]=(has(r"^exclude (?:the )?ochre\b",exclude) and not bad_limit and
        (numbers==["16","12"] or sorted(numbers)==["12","16"] and
         has(r"\b(?:12[ -]days? (?:limit|maximum|cap|threshold)|(?:limit|cap|maximum) (?:of )?12)\b",exclude)))


def evaluate(task,path,panel):
    checks=panel.measure(task,path).copy()
    if "valid_package" in checks or "native_readable" in checks: return checks
    try:
        doc=Document(path)
        checks["visible_text"]=visible_text(doc)
        if task=="word-briefing":
            briefing(doc,checks)
        else:
            expected={"word-policy":"LOG-04 · v2","word-sourcing":"SOURCING / INTERNAL",
                      "word-minutes":"ATLAS · Interne / Internal"}[task]
            checks["running_header"]=checks["running_header"] and all(
                " ".join(p.text for p in item.paragraphs).strip()==expected
                for item in running_stories(doc,"header"))
            if task=="word-minutes":minutes(doc,checks,path)
            if task=="word-policy":policy(doc,checks)
            if task=="word-sourcing":sourcing(doc,checks)
    except (ValueError,TypeError,AttributeError,IndexError,KeyError):
        checks["interpretation_error"]=False
    assert all(type(v) is bool for v in checks.values())
    return checks
