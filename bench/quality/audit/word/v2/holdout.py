"""Independent controls. Each callable expects its own fresh Word fixture."""

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def _wording(changes):
    def edit(doc):
        for index, value in changes.items():
            doc.paragraphs[index].text = value
    return edit


def _split(p, at, *, bold=False):
    text = p.text
    p.clear()
    p.add_run(text[:at]).bold = bold
    p.add_run(text[at:]).bold = bold


def _briefing_runs(doc):
    _split(doc.paragraphs[0], 11)
    _split(doc.tables[0].cell(0, 1).paragraphs[0], 3, bold=True)


def _briefing_partial(doc):
    p = doc.tables[0].cell(0, 0).paragraphs[0]
    _split(p, 2, bold=True)
    p.runs[1].bold = False


def _minutes_runs(doc):
    _split(doc.sections[0].header.paragraphs[0], 11)
    _split(doc.paragraphs[2], 3)
    _split(doc.paragraphs[7], 10)


def _minutes_numbered(doc):
    doc.paragraphs[6].style = 'List Number'
    doc.paragraphs[7].style = 'List Number'


def _sourcing_runs(doc):
    t = doc.tables[0]
    _split(t.cell(0, 5).paragraphs[0], 3, bold=True)
    _split(t.cell(3, 5).paragraphs[0], 2)


def _sourcing_header_off(doc):
    tr = doc.tables[0].rows[0]._tr
    tr.find(qn('w:trPr')).find(qn('w:tblHeader')).set(qn('w:val'), 'off')


def _sourcing_alignment(doc):
    doc.tables[0].cell(2, 3).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT


def _policy_mixed(doc):
    heading = doc.paragraphs[4]
    heading.paragraph_format.page_break_before = None
    heading.insert_paragraph_before().add_run().add_break(WD_BREAK.PAGE)


def _policy_complex(doc):
    p = doc.sections[0].footer.paragraphs[0]
    p.clear()
    for prefix, code, cached in [('Page ', 'PAGE', '1'), (' sur ', 'NUMPAGES', '3')]:
        p.add_run(prefix)
        for marker in ('begin', 'separate', 'end'):
            element = OxmlElement('w:fldChar')
            element.set(qn('w:fldCharType'), marker)
            p.add_run()._r.append(element)
            if marker == 'begin':
                instr = OxmlElement('w:instrText')
                instr.set(qn('xml:space'), 'preserve')
                instr.text = ' ' + code + ' '
                p.add_run()._r.append(instr)
            elif marker == 'separate':
                p.add_run(cached)


def _policy_reversed(doc):
    p = doc.sections[0].footer.paragraphs[0]
    first, second = p._p.findall(qn('w:fldSimple'))
    first.set(qn('w:instr'), 'NUMPAGES')
    second.set(qn('w:instr'), 'PAGE')


def _policy_misplaced(doc):
    doc.paragraphs[8].paragraph_format.page_break_before = None
    doc.paragraphs[7].paragraph_format.page_break_before = True


def cases(task):
    """Return (unique ID, validity under the public prompt, in-place edit)."""
    return {
        'briefing': [
            ('wv_b01', True, _briefing_runs),
            ('wv_b02', True, _wording({
                1: 'Le taux de présence atteint 75 % (36 présents sur 48 inscrits).'})),
            ('wv_b03', True, _wording({
                1: 'Sur les 48 inscrits, 36 étaient présents, soit un taux de présence de 75\u202f%.'})),
            ('wv_b04', False, _wording({
                1: '36 inscrits, 48 présents. Taux de présence de 75 %.'})),
            ('wv_b05', False, _wording({
                1: '48 inscrits, 36 présents. Taux de présence mesuré de 70 %, pour un objectif de 75 %.'})),
            ('wv_b06', False, _briefing_partial),
        ],
        'minutes': [
            ('wv_m01', True, _minutes_runs),
            ('wv_m02', True, _wording({
                4: 'Avant le 12 juin 2027, Finance vérifiera L-17.',
                8: 'Before 12 June 2027, Finance will verify L-17.'})),
            ('wv_m03', True, _wording({
                2: 'Le lot L-17 est approuvé avec un plafond de 4\u202f800 EUR.',
                6: 'Lot L-17 is approved up to a maximum of 4\u202f800 EUR.'})),
            ('wv_m04', False, _wording({
                6: 'L-17 is not approved with a limit of 4 800 EUR.'})),
            ('wv_m05', False, _wording({
                4: 'Finance vérifiera L-17 après le 12 juin 2027.'})),
            ('wv_m06', False, _minutes_numbered),
        ],
        'sourcing': [
            ('wv_s01', True, _sourcing_runs),
            ('wv_s02', True, _wording({
                3: 'Select Cobalt to save 120 EUR compared with Indigo. The order total is 6300 EUR.'})),
            ('wv_s03', True, _wording({
                4: 'Exclude Ochre. The maximum is 12 days, but delivery takes 16 days.'})),
            ('wv_s04', False, _wording({
                3: 'Select Cobalt for 6300 EUR, even though Indigo costs 120 EUR less.'})),
            ('wv_s05', False, _sourcing_header_off),
            ('wv_s06', False, _sourcing_alignment),
        ],
        'policy': [
            ('wv_p01', True, _policy_mixed),
            ('wv_p02', True, _policy_complex),
            ('wv_p03', True, _wording({
                2: 'Après 30 minutes sans réseau, le responsable de quart déclenche la procédure.',
                9: 'Le délai de traitement des écarts est de 24 heures.'})),
            ('wv_p04', False, _wording({
                2: 'Le responsable de quart ne déclenche jamais la procédure après 30 minutes sans réseau.'})),
            ('wv_p05', False, _policy_reversed),
            ('wv_p06', False, _policy_misplaced),
        ],
    }[task]
