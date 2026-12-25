"""Create a small independent synthetic XLSX source and cell-level answer keys.
Python standard library only. Does not modify the Word sources or their keys.
"""
import csv
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from .ziputil import add_xml

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "data"
OUT = DATA / "raw" / "excel_sources"
REF = REPO / "archive" / "data" / "gold"
OUT.mkdir(exist_ok=True)
S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
FILENAME = 'LNP101_supplemental_hold_tracker.xlsx'

def col(n):
    result = ''
    while n:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result

def write_csv(name, rows):
    with (REF / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def grid(rows):
    return [list(rows[0])] + [list(r.values()) for r in rows]

def main():
    studies, samples, results = [], [], []
    start = date(2025, 3, 1)
    # Same project seed as the Word generator, with an independent stream so the
    # workbook is not a straight line and does not disturb the Word draws.
    rng = random.Random(20261202)

    def noisy(value, scale, digits):
        return round(value + rng.gauss(0.0, scale), digits)
    for provider, batch, prefix, spec in [('Northstar','NS-B2401','NS','NS-STP-101-02'), ('Meridian','MF-B2413','MF','MF-STP-101-02')]:
        sid = f'{prefix}-HOLD-2501'
        studies.append(dict(study_id=sid, product='LNP-101', source_cdmo=provider, batch_id=batch,
                            study_type='Supplemental refrigerated hold', condition='5 ± 3 °C',
                            chamber=prefix+'-HOLD-CH1', start_date=str(start), planned_days='0;7;14;28',
                            study_design_source='This workbook, Study_design',
                            related_product_context_protocol=spec,
                            relationship='New study, same batch; not a continuation of the document REF arm',
                            prior_storage='Retained sealed vials from frozen stock; exact prior storage duration not supplied',
                            acceptance_criteria='Not supplied for this supplemental study; do not inherit DEMO-1/2',
                            snapshot_date='2025-03-16'))
        for day in [0,7,14,28]:
            planned = start + timedelta(days=day)
            # A genuinely late pull: actual sample age differs from nominal pull.
            actual = planned + timedelta(days=1 if provider=='Meridian' and day==7 else 0)
            sample = f'{prefix}-HOLD-S{day:02}'
            samples.append(dict(sample_id=sample, study_id=sid, batch_id=batch, nominal_age_day=day,
                                scheduled_pull_date=str(planned),
                                actual_pull_date='' if day==28 else str(actual),
                                sample_state='not_due' if day==28 else 'pulled',
                                notes='Future planned pull; no results expected at snapshot' if day==28 else 'One day after nominal schedule' if actual!=planned else 'On nominal schedule'))
            if day==28:
                continue
            particle = ('Mean particle diameter','nm','DLS-22', noisy(118 + day * 0.42 + 0.008 * day * day, 0.2, 1)) if provider=='Northstar' else ('Particle size','Å','PS-7', noisy((121 + day * 0.5 + 0.01 * day * day) * 10, 1.2, 1))
            integrity = ('RNA integrity','%','CE-RNA-3', noisy(96.4 * (2.718281828 ** (-0.004 * day)), 0.12, 1)) if provider=='Northstar' else ('Full length RNA','%','CE-11', noisy(95.2 * (2.718281828 ** (-0.006 * day)), 0.12, 1))
            if day == 0:
                potency_value = 100.0
            else:
                potency_value = noisy(100.0 * (2.718281828 ** (-(0.008 if provider=='Northstar' else 0.011) * day)), 0.15, 1)
            potency = ('Relative potency','% of T0','CELL-8', potency_value) if provider=='Northstar' else ('Cell expression vs initial','% of T0','BIO-3', potency_value)
            appearance = ('Appearance','text',prefix+'-VIS-1','Slightly opalescent' if provider=='Meridian' and day==14 else 'Clear, no visible particles')
            oxidation = ('Lipid oxidation marker','ug/mL','LIPID-PX-1','<0.10') if provider=='Northstar' else ('Oxidized lipid','mg/L','OX-LIP-2','<0.10')
            for attribute,unit,method,value in [particle,integrity,potency,appearance,oxidation]:
                pending = provider=='Meridian' and day==14 and attribute=='Cell expression vs initial'
                results.append(dict(source_row_id=f'XLS-{prefix}-{day}-{len(results)+1}', study_id=sid,
                                    sample_id=sample, batch_id=batch, source_cdmo=provider,
                                    nominal_age_day=day, source_attribute=attribute, source_value='' if pending else value,
                                    source_unit=unit, method_id=method,
                                    actual_test_date='' if pending else str(actual+timedelta(days=1)),
                                    result_state='pending' if pending else 'reported',
                                    notes='Testing pending at snapshot' if pending else 'Below quantitation limit 0.10; not zero' if str(value).startswith('<') else 'Relative to this study T0' if unit=='% of T0' else ''))

    with (REF/'expected_results.csv').open(newline='',encoding='utf-8') as f:
        word = list(csv.DictReader(f))
    original = next(r for r in word if r['source_batch_id']=='NS-B2401' and r['study_arm']=='Long-term frozen' and r['pull_value']=='6' and r['source_attribute']=='Mean particle diameter')
    conflict = next(r for r in word if r['source_batch_id']=='MF-B2413' and r['study_arm']=='Refrigerated hold' and r['pull_value']=='3' and r['source_attribute']=='Full length RNA')
    if conflict['source_value'] != '87.2':
        raise SystemExit('the report side of the unresolved conflict must stay 87.2')
    recon = []
    for key,r,value in [('COPY-01',original,original['source_value']),('CHECK-02',conflict,88.2)]:
        recon.append(dict(tracker_row_id=key, study_id=r['source_study_id'], batch_id=r['source_batch_id'],
                          nominal_age=r['pull_value'], age_unit=r['pull_unit'], source_attribute=r['source_attribute'],
                          copied_value=value, source_unit=r['source_unit'], method_id=r['source_method'],
                          related_report=r['source_document_id'], transcription_date='2025-03-16',
                          note='Sponsor transcription of existing report; not an independent assay; not a correction or replacement'))
    readme = [ ['Field','Value'], ['Dataset','SYNTHETIC POC ONLY; all organizations, studies and values fictional'],
               ['Owner','Fictional sponsor compilation of two provider worksheet exports'],
               ['Snapshot','2025-03-16; all date fields are ISO 8601 text'],
               ['Study_design','Two new supplemental studies on existing batches; design supplied in workbook'],
               ['Samples','Planned and actual pulls; day 28 is not due at snapshot; no fabricated result rows'],
               ['Results','Independent observations not present in Word reports. Blank with pending is not a measured zero.'],
               ['Censoring','<0.10 is a reported upper-bound result, not a missing value or exact numeric measurement'],
               ['Qualitative','Appearance is reported text; no acceptance criterion is supplied'],
               ['Report_reconciliation','Two copied assertions for existing document results; do not count as new assays or auto-supersede reports'],
               ['Comparison','Same batch does not imply same study or sample age; relative potency T0 resets for supplemental hold'],
               ['Limits','No new-study acceptance criteria, assay bridging, raw instrument output or real company data. Numeric hold results use a short kinetic drift plus seeded noise; day-0 relative expression stays 100. Word reports, not this sheet, carry n=3 replicates.'],
               ['Evaluation','Answer keys are external in extraction_reference; do not feed them into extraction evaluation'] ]
    sheets = {'Readme':readme, 'Study_design':grid(studies), 'Samples':grid(samples), 'Results':grid(results), 'Report_reconciliation':grid(recon)}
    # Minimal interoperable Office Open XML workbook with explicit numeric/string types.
    parts = {}
    for i,(name,rows) in enumerate(sheets.items(),1):
        xml = f'<worksheet xmlns="{S}"><dimension ref="A1:{col(len(rows[0]))}{len(rows)}"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetFormatPr defaultRowHeight="18"/><sheetData>'
        for row_idx,row in enumerate(rows,1):
            xml += f'<row r="{row_idx}">'
            for c,value in enumerate(row,1):
                address = f'{col(c)}{row_idx}'
                if isinstance(value,(int,float)):
                    xml += f'<c r="{address}"><v>{value}</v></c>'
                else:
                    xml += f'<c r="{address}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'
            xml += '</row>'
        xml += f'</sheetData><autoFilter ref="A1:{col(len(rows[0]))}{len(rows)}"/></worksheet>'
        parts[f'xl/worksheets/sheet{i}.xml'] = xml
    parts['xl/workbook.xml'] = f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets>' + ''.join(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i,name in enumerate(sheets,1)) + '</sheets></workbook>'
    parts['xl/_rels/workbook.xml.rels'] = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Id="rId{i}" Type="{R}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(sheets)+1)) + '</Relationships>'
    parts['_rels/.rels'] = f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    parts['[Content_Types].xml'] = '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(sheets)+1)) + '</Types>'
    path = OUT/FILENAME
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for part,xml in parts.items():
            ET.fromstring(xml)
            add_xml(z, part, xml)
    expected=[]
    for i,r in enumerate(results,2):
        raw=str(r['source_value'])
        expected.append({**r, 'source_filename':FILENAME,'source_sheet':'Results','source_cell':f'H{i}',
                         'value_kind':'missing' if not raw else 'upper_bound' if raw.startswith('<') else 'qualitative' if r['source_unit']=='text' else 'numeric',
                         'comparator':'<' if raw.startswith('<') else '', 'numeric_value':'' if not raw or r['source_unit']=='text' else raw.lstrip('<'),
                         'provenance_status':'synthetic_illustrative', 'extraction_reference_status':'generated_answer_key_not_extracted'})
    write_csv('expected_excel_results.csv',expected)
    write_csv('expected_excel_studies.csv',[{**r,'source_filename':FILENAME,'source_sheet':'Study_design','source_row':i} for i,r in enumerate(studies,2)])
    write_csv('expected_excel_samples.csv',[{**r,'source_filename':FILENAME,'source_sheet':'Samples','source_row':i} for i,r in enumerate(samples,2)])
    write_csv('expected_cross_source_cases.csv',[
        dict(case_id='XLS-DUP-01',source_filename=FILENAME,source_sheet='Report_reconciliation',source_cell='G2',related_record_id=original['record_id'],report_value=original['source_value'],tracker_value=str(recon[0]['copied_value']),expected_relation='duplicate_assertion_same_observation',expected_action='Retain both source assertions; count underlying measurement once'),
        dict(case_id='XLS-CONFLICT-01',source_filename=FILENAME,source_sheet='Report_reconciliation',source_cell='G3',related_record_id=conflict['record_id'],report_value=conflict['source_value'],tracker_value=str(recon[1]['copied_value']),expected_relation='unresolved_value_conflict',expected_action=f"Show {conflict['source_value']} versus 88.2; no replacement or correction evidence; do not average or select latest automatically")])
    # Read actual packaged cells, not in-memory sheet rows, for location/type validation.
    with ZipFile(path) as z:
        assert z.testzip() is None
        for name in z.namelist():
            ET.fromstring(z.read(name))
        xml=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
        cells={c.attrib['r']:c for c in xml.findall(f'.//{{{S}}}c')}
        for r in expected:
            c=cells[r['source_cell']]
            value=c.find(f'{{{S}}}v')
            actual=value.text if value is not None else ''.join(c.itertext())
            assert actual==str(r['source_value']), (r['source_cell'],actual)
            if r['value_kind']=='numeric':
                assert c.attrib.get('t')!='inlineStr'
    assert len(results)==30 and len(studies)==2 and len(samples)==8
    assert sum(r['result_state']=='pending' for r in results)==1
    assert sum(r['sample_state']=='not_due' for r in samples)==2
    assert all(r['sample_id'] in {s['sample_id'] for s in samples} for r in results)
    assert not any(r['nominal_age_day']==28 for r in results)
    write_csv('excel_source_manifest.csv',[dict(source_id='XLS-HOLD-001',filename='raw/excel_sources/'+FILENAME,source_type='xlsx',sheets=';'.join(sheets),result_slots=30,duplicate_or_conflict_assertions=2,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),provenance_status='synthetic_illustrative')])
    summary=dict(workbooks=1,sheets=5,new_studies=2,result_slots=30,numeric_results=17,upper_bound_results=6,qualitative_results=6,pending_results=1,future_samples_not_due=2,copied_document_assertions=2,validated_result_cells=30,validation='passed',visual_rendering='Not visually verified in Excel; package XML and cell types/locations checked')
    (REF/'excel_validation_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    # Idempotently add curated new questions without disturbing existing cases.
    qpath=REF/'demo_questions.csv'
    with qpath.open(newline='',encoding='utf-8') as f:
        questions=[r for r in csv.DictReader(f) if not r['case_id'].startswith('XLS-Q')]
    for id,q,answer,evidence,limit in [
     ('01','Are workbook hold results additional time points of the original REF study?','No. NS-HOLD-2501 and MF-HOLD-2501 are separate studies on retained vials from the same batches.','Study_design!A2:O3','Do not join by batch and nominal age alone; T0 is study-specific.'),
     ('02','Does <0.10 mean zero or an absent result?','No. It is a reported result with comparator < and upper bound 0.10 in the supplied concentration unit.','Results!H6:I6','Do not use 0.10 as an exact measurement.'),
     ('03','What is missing at the workbook snapshot?','Meridian day-14 relative expression is pending after sampling. Day-28 pulls for both studies are not due, so no result rows are expected yet.','Samples!A2:H9; Results!A29:M29','Distinguish pending, not due and the unavailable Word baseline.'),
     ('04','Should copied Word results in the tracker increase the measurement count?','No. COPY-01 repeats the Northstar frozen month-6 particle-size observation.','Report_reconciliation!A2:L2','Preserve two source assertions for one underlying observation.'),
     ('05','Which value should be used when the workbook says 88.2 and the report says 87.2?',f"The Meridian refrigerated month-3 RNA result is unresolved: show both 88.2% and {conflict['source_value']}%; no correction or supersession is supplied.",f"Report_reconciliation!A3:L3; {conflict['source_filename']} table {conflict['table_index']} row {conflict['row_index']} column {conflict['column_index']}",'A newer transcription date does not make it authoritative.'),
     ('06','Was the Meridian nominal day-7 sample actually pulled on day 7?','No. Scheduled 2025-03-08; actually pulled 2025-03-09 (study day 8) and tested 2025-03-10.','Samples!A7:H7; Results!K22','Keep nominal age, actual sample age and test date separate.'),
     ('07','Can the document DEMO-2 limits be applied to the new workbook studies?','No. Workbook acceptance criteria are not supplied. The linked protocols provide product context, not a protocol for these new studies.','Study_design!J2:O3','Do not report pass/fail for the supplemental studies.')]:
        questions.append(dict(case_id='XLS-Q'+id,source_category='synthetic_excel',question=q,expected_answer=answer,evidence=FILENAME+'; '+evidence,interpretation_limit=limit))
    write_csv('demo_questions.csv',questions)
    print(json.dumps(summary,indent=2))
