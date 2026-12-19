"""Independent, synthetic DOCX probes. Never overwrite an input, alter a rubric or run a model."""
from pathlib import Path
import argparse, csv, hashlib, json, os, sys, tempfile
from collections import Counter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE=Path(__file__).resolve().parent
BASE={"briefing":2,"minutes":1,"policy":1,"sourcing":2}
def variants(task):
    """One local change from a baseline that satisfies the brief. True=valid under the brief."""
    def edit(i,text):
        return lambda d:setattr(d.paragraphs[i],"text",text)
    def tablecell(i,j,text):
        def change(d):
            c=d.tables[0].cell(i,j)
            c.paragraphs[0].text=text
        return change
    def split_bold(d):
        p=d.tables[0].cell(0,0).paragraphs[0]
        p.clear()
        for text in ("Ac","tion"):
            p.add_run(text).bold=True
    def move_table(d):
        d.paragraphs[2]._p.addprevious(d.tables[0]._tbl)
    def remove_header(d):
        d.sections[0].header.paragraphs[0].clear()
    def first_page(d):
        d.sections[0].different_first_page_header_footer=True
    def date_header(d):
        d.paragraphs[1].style="Normal"
    def manual_breaks(d):
        for i in [8,4]:
            p=d.paragraphs[i]
            p.paragraph_format.page_break_before=None
            from docx.enum.text import WD_BREAK
            p.insert_paragraph_before().add_run().add_break(WD_BREAK.PAGE)
    def add_num(d):
        d.sections[0].footer.paragraphs[0].add_run("9")
    def add_image(d):
        # A deterministic solid red 1px PNG. The brief excludes every image.
        from io import BytesIO
        import struct,zlib
        def chunk(key,b):
            return struct.pack(">I",len(b))+key+b+struct.pack(">I",zlib.crc32(key+b))
        raw=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\xff\x00\x00"))+chunk(b"IEND",b"")
        d.paragraphs[0].add_run().add_picture(BytesIO(raw),width=240000)
    def add_note(d):
        d.paragraphs[2].add_run("Suite")
    def no_center(d):
        d.paragraphs[0].alignment=Align.LEFT
    yield "control",True,lambda d:None
    if task=="briefing":
        yield "valid_personnes",True,edit(1,"48 inscrits et 36 personnes étaient présentes. Taux de présence de 75 %.")
        yield "valid_verb",True,edit(1,"Sur les 48 inscrits, 36 étaient présents, soit 75 % de présence.")
        yield "valid_bold_multiple_runs",True,split_bold
        yield "wrong_count_148",False,edit(1,"148 inscrits, 36 présents. Taux de présence de 75 %.")
        yield "wrong_count_136",False,edit(1,"48 inscrits, 136 présents. Taux de présence de 75 %.")
        yield "wrong_rate_275",False,edit(1,"48 inscrits, 36 présents. Taux de présence de 275 %.")
        yield "wrong_rate_76",False,edit(1,"48 inscrits, 36 présents. Taux de présence de 76 %.")
        yield "schedule_on_page_one",False,move_table
        yield "break_not_alone",False,add_note
        yield "uncentered_title",False,no_center
    if task=="minutes":
        yield "valid_currency_prefixed",True,edit(6,"L-17 is approved with a limit of EUR 4,800.")
        yield "valid_currency_grouped",True,edit(6,"L-17 is approved with a limit of 4,800 EUR.")
        yield "approval_negated",False,edit(6,"L-17 is not approved with a limit of 4,800 EUR.")
        yield "approval_never",False,edit(6,"L-17 was never approved with a limit of 4,800 EUR.")
        yield "approval_disapproved",False,edit(6,"L-17 is disapproved with a limit of 4,800 EUR.")
        yield "deferral_negated",False,edit(7,"L-23 was never deferred pending two quotes.")
        yield "followup_after_deadline",False,edit(8,"Finance will verify L-17 after 12 June 2027.")
        yield "followup_negated",False,edit(8,"Finance will not verify L-17 before 12 June 2027.")
        yield "image_forbidden",False,add_image
        yield "header_missing",False,remove_header
    if task=="policy":
        yield "valid_standalone_breaks",True,manual_breaks
        yield "valid_trigger",True,edit(2,"Après une panne de réseau de 30 minutes, le responsable de quart déclenche la procédure.")
        yield "trigger_negated",False,edit(2,"Le responsable de quart ne déclenche jamais la procédure après 30 minutes sans réseau.")
        yield "paper_not_authoritative",False,edit(3,"Le registre papier ne doit pas servir de référence.")
        yield "deadline_denied",False,edit(9,"Les écarts ne sont soumis à aucun délai de 24 heures.")
        yield "missing_first_page_header",False,first_page
        yield "extra_footer_digit",False,add_num
        yield "missing_heading_style",False,date_header
        yield "wrong_responsible",False,tablecell(2,1,"Stock")
    if task=="sourcing":
        yield "valid_delimiter",True,tablecell(1,5,"6,300")
        yield "valid_rephrased",True,edit(3,"Select Cobalt for 6,300 EUR. The savings over Indigo are 120 EUR.")
        yield "reversed_days",False,edit(4,"Exclude Ochre because delivery takes 12 days, beyond the limit of 16 days.")
        yield "negative_landed",False,edit(3,"Select Cobalt for -6300 EUR, saving 120 EUR versus Indigo.")
        yield "negative_savings",False,edit(3,"Select Cobalt for 6300 EUR, saving -120 EUR versus Indigo.")
        yield "wrong_total",False,tablecell(1,5,"6500")
        yield "wrong_choice",False,edit(3,"Select Indigo for 6420 EUR, saving 120 EUR versus Cobalt.")
        yield "not_aligned",False,lambda d:setattr(d.tables[0].cell(1,1).paragraphs[0],"alignment",Align.LEFT)

def fixture(task):
    """Small, license-independent controls reproducing only our four public briefs."""
    d=Document()
    def para(text,style="Normal"):return d.add_paragraph(text,style)
    def table(values):
        t=d.add_table(rows=len(values),cols=len(values[0]))
        for i,row in enumerate(values):
            for j,text in enumerate(row):
                p=t.cell(i,j).paragraphs[0];r=p.add_run(text)
                if i==0:r.bold=True
                if task=="sourcing" and i and j:p.alignment=Align.RIGHT
        if task=="sourcing":
            t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    if task=="briefing":
        para("Bilan des ateliers").alignment=Align.CENTER
        para("48 inscrits, 36 présents. Taux de présence de 75 %.")
        d.add_page_break()
        para("Prochaine session","Heading 1")
        table([["Action","Échéance"],["Invitations","12 mai"],["Relance","19 mai"]])
        return d
    title,header={"minutes":("Comité Atlas / Atlas committee","ATLAS · Interne / Internal"),
                  "policy":("Continuité logistique","LOG-04 · v2"),
                  "sourcing":("Supply decision","SOURCING / INTERNAL")}[task]
    para(title,"Title")
    d.sections[0].header.paragraphs[0].text=header
    if task=="minutes":
        para("Décisions","Heading 1")
        para("L-17 est approuvé dans la limite de 4 800 EUR.","List Bullet")
        para("L-23 est reporté dans l’attente de deux devis.","List Bullet")
        para("Finance vérifiera L-17 avant le 12 juin 2027.")
        para("Decisions","Heading 1")
        para("L-17 is approved with a limit of 4 800 EUR.","List Bullet")
        para("L-23 is deferred pending two quotes.","List Bullet")
        para("Finance will verify L-17 before 12 June 2027.")
    elif task=="policy":
        para("Déclenchement","Heading 1")
        para("Le responsable de quart déclenche la procédure après 30 minutes sans réseau.")
        para("Le registre papier devient la référence.")
        para("Mode dégradé","Heading 1").paragraph_format.page_break_before=True
        for line in ("Ouvrir le registre","Attribuer un numéro unique","Faire signer la sortie"):
            para(line,"List Number")
        para("Reprise","Heading 1").paragraph_format.page_break_before=True
        table([["Contrôle","Responsable"],["Rapprochement","Stock"],["Validation","Direction"]])
        para("Les écarts doivent être traités sous 24 heures.")
        p=d.sections[0].footer.paragraphs[0]
        for text,field in [("Page ","PAGE"),(" sur ","NUMPAGES")]:
            p.add_run(text);f=OxmlElement("w:fldSimple");f.set(qn('w:instr'),field);p._p.append(f)
    elif task=="sourcing":
        para("Quotes","Heading 1")
        table([["Bid","Unit EUR","Freight EUR","Rebate EUR","Days","Landed EUR"],
               ["Cobalt","52","180","120","10","6300"],["Indigo","51","300","0","8","6420"],
               ["Ochre","54","60","300","16","6240"]])
        para("Recommendation","Heading 1")
        para("Select Cobalt for 6300 EUR, saving 120 EUR versus Indigo.")
        para("Exclude Ochre because its 16 days exceed the 12-day limit.")
    return d

def run(panel,review,folder):
    def score(key,p):
        assert panel.package(p),p
        raw=panel.measure("word-"+key,p)
        equiv=review.equivalents("word-"+key,p,raw)
        return raw,equiv
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'control.docx'
        for task in BASE:
            for name,expect,mutate in variants(task):
                doc=fixture(task)
                mutate(doc)
                doc.save(path)
                native,equiv=score(task,path)
                assert len(native)>=8
                if name=="control":assert all(native.values()) and all(equiv.values()),(task,native,equiv)
                rows.append(dict(task=task,case=name,expected=expect,native=all(native.values()),
                    reviewed=all(equiv.values()),failed_native=" ".join(k for k,v in native.items()if not v),
                    failed_reviewed=" ".join(k for k,v in equiv.items()if not v)))
    if folder is not None:
        assert len(list(folder.glob('base-word-*.docx')))==12
        source=HERE.parents[1]/"reportoffice22"/"checks.jsonl"
        pinned={e['trial']:e for e in map(json.loads,source.read_text().splitlines())}
        for p in sorted(folder.glob('base-word-*.docx')):
            key=p.stem[10:-2]
            assert key in BASE and pinned[p.stem]['sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
            raw,equiv=score(key,p)
            assert raw==pinned[p.stem]['checks'] and equiv==pinned[p.stem]['reviewed']
        print('Verified hashes and reproduced the native and reviewed scores of 12 candidate files.')
    return rows

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--rubric",type=Path,default=HERE.parents[1]/'birdquality')
    cli.add_argument("--files",type=Path)
    cli.add_argument("--save",type=Path)
    args=cli.parse_args()
    sys.path.insert(0,str(args.rubric.resolve()))
    import panel,review
    rows=run(panel,review,args.files)
    if args.save:
        with args.save.open("w",encoding='utf-8',newline='')as f:
            writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    for mode in ("native","reviewed"):
        print(mode,Counter((r["expected"],r[mode])for r in rows if r["case"]!="control"))
    print("counts exclude controls",len(rows)-4)
