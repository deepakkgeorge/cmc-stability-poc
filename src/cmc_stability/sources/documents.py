"""Build six synthetic DOCX inputs and separate extraction references; stdlib only.
Run this script directly. No public measurements are copied here.
"""
import csv
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from cmc_stability.sources import mock_records
from cmc_stability.sources.ziputil import add_xml

ROOT = Path(__file__).resolve().parents[3] / "data"
DOCS = ROOT / "raw" / "cdmo_documents"
REF = ROOT / "gold"
DOCS.mkdir(parents=True, exist_ok=True)
REF.mkdir(parents=True, exist_ok=True)
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W}
PREFIX = {'Northstar': 'NS', 'Meridian': 'MF', 'Summit': 'SB'}
STYLE = {'Northstar': ('Calibri', '234E70'), 'Meridian': ('Cambria', '376345'), 'Summit': ('Arial', '744B28')}

def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def p(value, bold=False, size=19, color=None):
    props = f'<w:rPr><w:sz w:val="{size}"/>' + ('<w:b/>' if bold else '') + (f'<w:color w:val="{color}"/>' if color else '') + '</w:rPr>'
    return '<w:p><w:pPr><w:spacing w:after="60"/></w:pPr><w:r>' + props + '<w:t xml:space="preserve">' + escape(str(value)) + '</w:t></w:r></w:p>'

class Doc:
    def __init__(self, docid, cdmo, title):
        self.docid, self.cdmo, self.title = docid, cdmo, title
        self.body, self.tables, self.page = [], [], 0
    def page_start(self, title):
        if self.page:
            self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        self.page += 1
        self.body += [p(self.cdmo + ' | ' + self.title, True, 27, STYLE[self.cdmo][1]),
                      p(f'{self.docid} | Revision 02 | Section sheet {self.page}', True), p(title, True, 23)]
    def para(self, text):
        self.body.append(p(text))
    def table(self, caption, rows, widths=None):
        self.body.append(p(caption, True))
        idx = len(self.tables) + 1
        widths = widths or [int(10000 / len(rows[0]))] * len(rows[0])
        xml = '<w:tbl><w:tblPr><w:tblW w:w="10000" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>'
        for side in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            xml += f'<w:{side} w:val="single" w:sz="4" w:color="BAC5CD"/>'
        xml += '</w:tblBorders><w:tblCellMar><w:top w:w="50" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
        xml += ''.join(f'<w:gridCol w:w="{x}"/>' for x in widths) + '</w:tblGrid>'
        for i, row in enumerate(rows):
            xml += '<w:tr><w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if i == 0 else '') + '</w:trPr>'
            for j, val in enumerate(row):
                xml += f'<w:tc><w:tcPr><w:tcW w:w="{widths[j]}" w:type="dxa"/>'
                if i == 0:
                    xml += '<w:shd w:fill="E7EEF3"/>'
                xml += '</w:tcPr>' + p(val, i == 0, 17) + '</w:tc>'
            xml += '</w:tr>'
        self.body.append(xml + '</w:tbl>')
        self.tables.append(rows)
        return idx
    def save(self):
        font, _ = STYLE[self.cdmo]
        section = '<w:sectPr><w:headerReference w:type="default" r:id="rId1"/><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/><w:pgMar w:top="600" w:right="600" w:bottom="600" w:left="600" w:header="240" w:footer="240"/></w:sectPr>'
        document = f'<w:document xmlns:w="{W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>' + ''.join(self.body) + section + '</w:body></w:document>'
        content = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        for part, typ in [('document', 'document.main'), ('styles', 'styles'), ('header1', 'header'), ('footer1', 'footer')]:
            content += f'<Override PartName="/word/{part}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{typ}+xml"/>'
        content += '</Types>'
        relationships = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        relationships += '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
        parts = {'[Content_Types].xml': content,
                 '_rels/.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
                 'word/document.xml': document, 'word/_rels/document.xml.rels': relationships,
                 'word/styles.xml': f'<w:styles xmlns:w="{W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/><w:sz w:val="19"/></w:rPr></w:rPrDefault></w:docDefaults></w:styles>',
                 'word/header1.xml': f'<w:hdr xmlns:w="{W}">' + p('SYNTHETIC POC EXAMPLE • Fictional provider, product and results', True, 16) + '</w:hdr>',
                 'word/footer1.xml': f'<w:ftr xmlns:w="{W}">' + p(self.docid + ' | Not for clinical or regulatory use | Page ', size=16)[:-6] + '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'}
        target = DOCS / (self.docid + '.docx')
        with ZipFile(target, 'w', ZIP_DEFLATED) as z:
            for name, data in parts.items():
                ET.fromstring(data)
                add_xml(z, name, data)
        return target

def main():
    source = mock_records.__dict__
    SELECT = source['SELECT']
    arms_for = source['arms_for']
    # Match CSV-style strings without writing intermediate, duplicate datasets.
    rows = [{k: '' if v is None else str(v) for k, v in r.items() if not str(k).startswith('_')} for r in source['rows']]
    specs = [{k: '' if v is None else str(v) for k, v in r.items()} for r in source['spec_rows']]
    active = [r for r in rows if r['source_batch_id'] in SELECT.get(r['source_cdmo'], [])]

    def date_sentence(group):
        pulls = list(dict.fromkeys(r['pull_value'] for r in group))
        bits = []
        for t in pulls:
            at_pull = [r for r in group if r['pull_value'] == t]
            sample = at_pull[0]
            missing_names = [r['source_attribute'] for r in at_pull if not r['test_date']]
            tested = next((r['test_date'] for r in at_pull if r['test_date']), 'not reported')
            note = ''
            if missing_names:
                note = ' (no test date for ' + ', '.join(missing_names) + '; not evaluated)'
            bits.append(f"{t} {sample['pull_unit']}: pull {sample['pull_date']}, test {tested}{note}")
        return ('Nominal age, pull date and test date are distinct. ' + '; '.join(bits)
                + '. Reported numbers are means of n=3 replicates. The report issue date is not a test date.')
    manifest, truth, context = [], [], []

    for cdmo, batches in SELECT.items():
        pre = PREFIX[cdmo]
        pid, rid = f'{pre}-STP-101-02', f'{pre}-STR-101-02'
        provider = [r for r in active if r['source_cdmo'] == cdmo]
        attributes = list(dict.fromkeys(r['source_attribute'] for r in provider))
        base = {a: next(r for r in provider if r['source_attribute'] == a) for a in attributes}
        protocol = Doc(pid, cdmo, 'Stability protocol')
        protocol.page_start('1. Study definition and sampling plan')
        protocol.para('Protocol issue: 15 January 2024. Report snapshot: 15 February 2025. Study start: 01 February 2024. This fictional study uses one product across the storage arms in the schedule.')
        protocol.para('LNP-101 drug product; 0.10 mg RNA/mL; 1.0 mL fill in 2 mL Type I glass vial with bromobutyl stopper; protected from light.')
        protocol.para(f'Fictional manufacturing site: {cdmo} Site A. Batches covered: ' + ', '.join(batches) + '. Each batch has a separate study ID for each arm.')
        plan = [['Batch', 'Study ID', 'Arm', 'Storage', 'Planned pulls', 'Chamber']]
        for batch in batches:
            for _key, arm in arms_for(cdmo, batch):
                r = next(r for r in provider if r['source_batch_id'] == batch and r['study_arm'] == arm['study_arm'])
                plan.append([batch, r['source_study_id'], arm['study_arm'], arm['display_condition'], arm['pulls_text'], f"{pre}-CH-{arm['code']}"])
                context.append({'protocol_id': pid, 'report_id': rid, 'source_cdmo': cdmo, 'batch_id': batch,
                                'study_id': r['source_study_id'], 'study_arm': arm['study_arm'], 'condition': arm['display_condition'],
                                'planned_pulls': arm['pulls_text'], 'study_start': '2024-02-01', 'chamber': f"{pre}-CH-{arm['code']}",
                                'product': 'LNP-101', 'strength': '0.10 mg RNA/mL', 'fill_volume': '1.0 mL',
                                'container': '2 mL Type I glass vial / bromobutyl stopper', 'manufacturing_site': cdmo + ' Site A',
                                'provenance_status': 'synthetic_illustrative'})
        protocol.table('Sampling schedule', plan, [1400,1700,2200,2200,1800,1400])
        if cdmo == 'Northstar':
            protocol.para('Frozen and refrigerated arms use ambient humidity, uncontrolled. Excursion containers remain closed and protected from light. NS-B2401 also has three ICH Q1-style stress arms: long-term 25 °C/60% RH, intermediate 30 °C/65% RH and accelerated 40 °C/75% RH. Those arms are not the proposed storage condition for this product.')
        else:
            protocol.para('Frozen and refrigerated arms use ambient humidity, uncontrolled; RH is not a numeric acceptance condition. Excursion containers remain closed and protected from light.')
        protocol.para('DEMO-1 applies to the first two planned pulls of an arm. DEMO-2 applies from the third planned pull onward. An arm with only two pulls stays on DEMO-1. This per-pull revision rule is fictional.')
        protocol.para('Pull date is the study start plus the nominal age. Test date is two days after the pull for every reported result. A result that is not evaluated keeps the pull date and has no test date. The report issue date is not a test date.')
        protocol.para('All listed tests are planned at every pull. A missing result is retained as not evaluated. Relative expression is calculated against the same batch and arm T0, set to 100%. Reported numeric results are means of three replicates.')
        protocol.page_start('2. Analytical panel and fictional acceptance criteria')
        panel = [['Test as supplied', 'Unit', 'Local method', 'DEMO-1', 'DEMO-2']]
        for a in attributes:
            limits = []
            for version in ('DEMO-1', 'DEMO-2'):
                s = next(s for s in specs if s['source_cdmo'] == cdmo and s['source_attribute'] == a and s['source_spec_version'] == version)
                lo, hi = s['demo_lower_limit'], s['demo_upper_limit']
                limits.append(f'{lo} to {hi}' if lo and hi else f'≥ {lo}' if lo else f'≤ {hi}')
            panel.append([a, base[a]['source_unit'], base[a]['source_method'], *limits])
        protocol.table('Local tests and limits (fictional)', panel, [2700,1200,1900,1900,1900])
        protocol.para('Limits are invented extraction examples. Do not derive marketed-product shelf life or regulatory conclusions from them. Protocol specifies planned work; report contains observed results.')
        protocol.para('Sample reference convention: batch / arm code / nominal pull + unit. Nominal age, pull date and test date are three different facts.')
        if cdmo == 'Summit':
            protocol.para('Addendum incorporated in revision 02: use ZAVG-5R for Z-average from LT month 6 onward; other arms retain ZAVG-5. No method bridging data are supplied. At LT month 0, RNA EE for SB-B2423 is expected but unavailable in the report.')
        elif cdmo == 'Meridian':
            protocol.para('The worksheet may label MF-B2412 as MF-B2412 / MB-71. The relationship of MB-71 to the controlled lot number is unconfirmed; keep both strings and flag identity review. Local label Osmolarity is printed with mOsm/kg; terminology requires review.')
        else:
            protocol.para('DEMO-2 tightens Mean particle diameter to 145 nm. Comparison to other local assays requires method review; unit normalization alone does not establish assay equivalence. The ICH stress arms use the same fictional criteria and the same per-pull version rule.')
        ppath = protocol.save()

        report = Doc(rid, cdmo, 'Stability results report')
        for batch in batches:
            for _key, arm in arms_for(cdmo, batch):
                code, cond = arm['code'], arm['display_condition']
                group = [r for r in provider if r['source_batch_id'] == batch and r['study_arm'] == arm['study_arm']]
                pulls = list(dict.fromkeys(r['pull_value'] for r in group))
                lookup = {(r['pull_value'], r['source_attribute']): r for r in group}
                chunks = [group[i:i+20] for i in range(0,len(group),20)] if cdmo == 'Summit' else [group]
                for chunk_i, chunk in enumerate(chunks):
                    report.page_start(f'{batch} | {arm["study_arm"]}' + (f' | worksheet {chunk_i+1}' if cdmo == 'Summit' else ''))
                    report.para(f'Protocol: {pid} | Study: {group[0]["source_study_id"]} | Product: LNP-101 | Storage: {cond} | Chamber: {pre}-CH-{code}')
                    report.para('Report issue: 15 February 2025. Package, strength and study start are specified in the linked protocol. ' + date_sentence(group))
                    if cdmo == 'Meridian' and batch == 'MF-B2412':
                        report.para('Worksheet lot label: MF-B2412 / MB-71. MB-71 is unresolved; no identity resolution is asserted.')
                    if cdmo == 'Northstar':
                        grid = [['Age (' + group[0]['pull_unit'] + ')', 'Spec'] + [a + ' [' + base[a]['source_unit'] + ']' for a in attributes]]
                        for t in pulls:
                            grid.append([t, lookup[t,attributes[0]]['source_spec_version']] + [lookup[t,a]['source_value'] for a in attributes])
                        tid = report.table('Time-point matrix', grid, [700,950] + [1040]*8)
                        locs = [(r, tid, pulls.index(r['pull_value'])+2, attributes.index(r['source_attribute'])+3, r['source_value']) for r in group]
                        report.table('Methods used for this worksheet', [['Test','Method']] + [[a,base[a]['source_method']] for a in attributes], [5500,4500])
                    elif cdmo == 'Meridian':
                        grid = [['Readout / local unit','Method'] + [f'{t} {group[0]["pull_unit"]}' for t in pulls]]
                        grid.append(['Applicable specification',''] + [lookup[t,attributes[0]]['source_spec_version'] for t in pulls])
                        for a in attributes:
                            grid.append([a + ' (' + base[a]['source_unit'] + ')', base[a]['source_method']] + [lookup[t,a]['source_value'] for t in pulls])
                        tid = report.table('Analytical readouts (test-oriented layout)', grid, [2600,1400] + [int(6000/len(pulls))]*len(pulls))
                        locs = [(r,tid,attributes.index(r['source_attribute'])+3,pulls.index(r['pull_value'])+3,r['source_value']) for r in group]
                    else:
                        grid = [['Age','Determination','Result','Unit','Procedure','Spec']]
                        for r in chunk:
                            grid.append([r['pull_value'] + ' ' + r['pull_unit'], r['source_attribute'], r['source_value'] or 'NE*', r['source_unit'],r['source_method'],r['source_spec_version']])
                        tid = report.table('Result listing', grid, [1000,2700,1000,1300,1800,1800])
                        locs = [(r,tid,i+2,3,r['source_value'] or 'NE*') for i,r in enumerate(chunk)]
                    report.para('All acceptance criteria are in protocol section 2. Unit “1” denotes dimensionless PDI; % of T0 is a within-arm relative readout, not absolute potency.')
                    if cdmo == 'Summit':
                        report.para('NE* = not evaluated; baseline RNA EE result not available, no replacement value. ZAVG-5R begins at LT month 6; comparability to ZAVG-5 has not been demonstrated.')
                    elif cdmo == 'Meridian':
                        report.para('Particle size is supplied in Å. Oxidized lipid uses mg/L. Osmolarity / mOsm/kg is retained as supplied for terminology review.')
                        if batch == 'MF-B2413' and code == 'REF':
                            initial = lookup['0', 'Full length RNA']['source_value']
                            final = lookup['3', 'Full length RNA']['source_value']
                            report.para(f'Observation: Full length RNA falls from {initial}% at month 0 to {final}% at month 3, below the fictional DEMO-2 minimum of 91%. No investigation or cause is supplied.')
                    else:
                        report.para('Observation: trajectories differ by storage arm. Compare only matched conditions and pull units. ICH stress arms, where present, are not the proposed storage condition. No shelf-life estimate is assigned.')
                    if any('borderline_out_of_trend' in r['synthetic_case_tags'] for r in chunk):
                        report.para('Review flag: one result on this worksheet is inside the fictional limit but above both neighbouring pulls. Illustrative out-of-trend marker only; no formal trend investigation is supplied.')
                    flagged = [r for r in chunk if 'borderline_out_of_specification' in r['synthetic_case_tags']]
                    if flagged:
                        hit = flagged[0]
                        report.para(f"Review flag: {hit['source_attribute']} at nominal {hit['pull_value']} {hit['pull_unit']} is {hit['source_value']}, just below the fictional minimum of 90. Illustrative only; no investigation is supplied.")
                    for r, table, row, col, text_value in locs:
                        truth.append({**r,
                                      'source_document_id': rid, 'source_filename': rid+'.docx', 'protocol_id':pid,
                                      'source_location': f'word/document.xml; table {table}; row {row}; column {col}',
                                      'section_sheet': report.page, 'table_index':table,'row_index':row,'column_index':col,
                                      'source_text':text_value, 'sample_reference':f'{batch}/{code}/{r["pull_value"]}{r["pull_unit"]}',
                                      'result_status':'not_evaluated' if not r['source_value'] else 'reported',
                                      'extraction_reference_status':'generated_answer_key_not_extracted'})
        rpath = report.save()
        for typ, doc, path in [('protocol', protocol, ppath), ('report',report,rpath)]:
            manifest.append({'document_id':doc.docid, 'document_type':typ, 'source_cdmo':cdmo,
                             'filename':str(path.relative_to(ROOT)), 'linked_document_id':rid if typ=='protocol' else pid,
                             'batch_ids':';'.join(batches), 'logical_sheets':doc.page,
                             'result_count':sum(r['source_document_id']==rid for r in truth) if typ=='report' else 0,
                             'sha256':hashlib.sha256(path.read_bytes()).hexdigest(), 'provenance_status':'synthetic_illustrative'})

    def place(row):
        return f"{row['source_filename']}; {row['source_location']}"

    def one(**kwargs):
        hits = [row for row in truth if all(row[key] == str(value) for key, value in kwargs.items())]
        if len(hits) != 1:
            raise SystemExit(f'{kwargs} matched {len(hits)}')
        return hits[0]

    def refresh_demo_questions():
        path = REF / 'demo_questions.csv'
        with path.open(newline='', encoding='utf-8') as handle:
            questions = list(csv.DictReader(handle))
        by_id = {row['case_id']: row for row in questions}
        ns0 = one(source_batch_id='NS-B2401', study_arm='Long-term frozen', pull_value='0', source_attribute='RNA integrity')
        ns12 = one(source_batch_id='NS-B2401', study_arm='Long-term frozen', pull_value='12', source_attribute='RNA integrity')
        delta = round(float(ns12['source_value']) - float(ns0['source_value']), 1)
        by_id['Q01'].update({
            'expected_answer': f"{ns0['source_value']}% to {ns12['source_value']}%; change {delta:.1f} percentage points.",
            'evidence': f"{place(ns0)} | {place(ns12)}",
        })
        ns_ps = one(source_batch_id='NS-B2401', study_arm='Long-term frozen', pull_value='0', source_attribute='Mean particle diameter')
        mf_ps = one(source_batch_id='MF-B2412', study_arm='Long-term frozen', pull_value='0', source_attribute='Particle size')
        converted = round(float(mf_ps['source_value']) * 0.1, 2)
        by_id['Q02'].update({
            'expected_answer': f"Northstar {ns_ps['source_value']} nm; Meridian {mf_ps['source_value']} Å x 0.1 = {converted:.2f} nm.",
            'evidence': f"{place(ns_ps)} | {place(mf_ps)}",
        })
        mf0 = one(source_batch_id='MF-B2413', study_arm='Refrigerated hold', pull_value='0', source_attribute='Full length RNA')
        mf3 = one(source_batch_id='MF-B2413', study_arm='Refrigerated hold', pull_value='3', source_attribute='Full length RNA')
        if mf3['source_value'] != '87.2':
            raise SystemExit('the report/workbook conflict must stay 87.2 versus 88.2')
        drop = round(float(mf0['source_value']) - float(mf3['source_value']), 1)
        by_id['Q03'].update({
            'expected_answer': f"{mf0['source_value']}% at baseline to 87.2% at month 3; 87.2% < DEMO-2 minimum 91%; decline {drop:.1f} percentage points.",
            'evidence': f"{place(mf0)} | {place(mf3)} | MF-STP-101-02.docx; table 2; Full length RNA row; DEMO-2 column",
        })
        missing = one(source_batch_id='SB-B2423', study_arm='Long-term frozen', pull_value='0', source_attribute='RNA EE')
        by_id['Q04'].update({'evidence': place(missing)})
        z3 = one(source_batch_id='SB-B2423', study_arm='Long-term frozen', pull_value='3', source_attribute='Z-average')
        z6 = one(source_batch_id='SB-B2423', study_arm='Long-term frozen', pull_value='6', source_attribute='Z-average')
        by_id['Q05'].update({'evidence': f"{place(z3)} | {place(z6)} | SB-STP-101-02.docx; section 2 addendum"})
        ns6 = one(source_batch_id='NS-B2401', study_arm='Long-term frozen', pull_value='6', source_attribute='Mean particle diameter')
        if float(ns6['source_value']) > 145:
            raise SystemExit('month-6 particle size was supposed to stay within the fictional 145 nm limit')
        by_id['Q07'].update({
            'expected_answer': f"DEMO-2: ≤145 nm; observed {ns6['source_value']} nm is within this fictional limit.",
            'evidence': f"{place(ns6)} | NS-STP-101-02.docx; section 1 revision rule and table 2",
        })
        osm = one(source_batch_id='MF-B2413', study_arm='Refrigerated hold', pull_value='3', source_attribute='Osmolarity')
        by_id['Q08'].update({'evidence': f"{place(osm)} | MF-STP-101-02.docx; section 2"})
        ns_lip = one(source_batch_id='NS-B2401', study_arm='Long-term frozen', pull_value='0', source_attribute='Lipid oxidation marker')
        mf_lip = one(source_batch_id='MF-B2412', study_arm='Long-term frozen', pull_value='0', source_attribute='Oxidized lipid')
        by_id['Q09'].update({
            'expected_answer': f"No. 1 mg/L = 1 µg/mL, but LIPID-PX-1 and OX-LIP-2 lack evidence of analyte/assay equivalence. Source results: {ns_lip['source_value']} ug/mL and {mf_lip['source_value']} mg/L.",
            'evidence': f"{place(ns_lip)} | {place(mf_lip)}",
        })
        p0 = one(source_batch_id='NS-B2401', study_arm='Temperature excursion', pull_value='0', source_attribute='Relative potency')
        p3 = one(source_batch_id='NS-B2401', study_arm='Temperature excursion', pull_value='3', source_attribute='Relative potency')
        loss = round(float(p0['source_value']) - float(p3['source_value']), 1)
        by_id['Q10'].update({
            'expected_answer': f"{p0['source_value']}% of T0 to {p3['source_value']}% of T0; loss {loss:.1f} percentage points.",
            'evidence': f"{place(p0)} | {place(p3)}",
        })
        by_id['Q12'].update({
            'question': 'What was the actual test date for the NS-B2401 frozen month-12 RNA integrity result?',
            'expected_answer': f"Pull date {ns12['pull_date']}; test date {ns12['test_date']}. The report issue date 2025-02-15 is not the test date.",
            'evidence': f"{place(ns12)} | NS-STP-101-02.docx; section 1 date rule | NS-STR-101-02.docx; NS-B2401 Long-term frozen date paragraph",
            'interpretation_limit': 'Nominal age, pull date and test date stay distinct. Do not substitute the report issue date.',
        })
        write_csv(path, questions)

    write_csv(REF/'expected_results.csv', truth)
    write_csv(REF/'expected_studies.csv', context)
    write_csv(REF/'document_manifest.csv', manifest)
    write_csv(REF/'expected_specifications.csv', [s for s in specs if s['source_cdmo'] in SELECT])
    write_csv(REF/'expected_term_mappings.csv', source['term_mapping_rows']())

    expected_studies = sum(len(arms_for(cdmo, batch)) for cdmo, batches in SELECT.items() for batch in batches)
    expected_slots = sum(len(arm['pulls']) * len(source['attrs']) for cdmo, batches in SELECT.items() for batch in batches for _key, arm in arms_for(cdmo, batch))
    # Validate the actual packages against every expected table cell, including NE*.
    assert len(truth) == expected_slots and len({r['record_id'] for r in truth}) == expected_slots
    assert len(context) == expected_studies and len(manifest) == 6
    parsed = {}
    for item in manifest:
        with ZipFile(ROOT/item['filename']) as z:
            assert z.testzip() is None
            for name in z.namelist():
                ET.fromstring(z.read(name))
            root = ET.fromstring(z.read('word/document.xml'))
            parsed[item['document_id']] = root.findall('w:body/w:tbl', NS)
    for r in truth:
        table = parsed[r['source_document_id']][int(r['table_index'])-1]
        cell = table.findall('w:tr',NS)[int(r['row_index'])-1].findall('w:tc',NS)[int(r['column_index'])-1]
        text = ''.join(cell.itertext())
        assert text == r['source_text'], (r['record_id'], text, r['source_text'])
        if r['source_value']:
            v = float(r['source_value'])
            s = next(s for s in specs if all(s[k] == r[k] for k in ['source_cdmo','source_spec_version','source_attribute']))
            expected = 'below_demo_limit' if s['demo_lower_limit'] and v < float(s['demo_lower_limit']) else 'above_demo_limit' if s['demo_upper_limit'] and v > float(s['demo_upper_limit']) else 'within_demo_limit'
            assert r['demo_spec_status'] == expected
        if r['pull_value'] == '0' and r['source_unit'] == '% of T0':
            assert float(r['source_value']) == 100.0
    refresh_demo_questions()
    summary = {'docx_files':len(manifest), 'linked_studies':len(context), 'result_slots':len(truth),
               'numeric_results':sum(bool(r['source_value']) for r in truth),
               'missing_results':sum(not r['source_value'] for r in truth),
               'out_of_specification':sum('outside_demo_spec' in r['synthetic_case_tags'] for r in truth),
               'out_of_trend':sum('borderline_out_of_trend' in r['synthetic_case_tags'] for r in truth),
               'ich_studies':sum(row['study_arm'].startswith('ICH') for row in context),
               'seed': source['SEED'],
               'validated_result_cell_locations':len(truth), 'validation':'passed',
               'rendering':'Not visually rendered; logical sheets may paginate differently by Word version.'}
    (REF/'validation_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))

