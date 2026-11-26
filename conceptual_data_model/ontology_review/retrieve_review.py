"""Read-only, bounded BioPortal review; stores public responses, never credentials."""
import concurrent.futures
import json
from pathlib import Path
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bioportal_api'))
import client

SEARCHES = [
    ('Drug Product Specification', 'NCIT', 'classes'),
    ('stability specification', 'NCIT,AFO,OBI', 'classes'),
    ('has formulation', 'AFO,OBI', 'properties'),
    ('has composition', 'AFO', 'properties'),
    ('references', 'AFO,IAO', 'properties'),
    ('is about', 'IAO', 'properties'),
    ('has condition', 'AFO', 'properties'),
    ('has reference', 'AFO', 'properties'),
    ('has information derived from', 'AFO', 'properties'),
    ('has specified input', 'OBI', 'properties'),
    ('has specified output', 'OBI', 'properties'),
    ('has participant', 'OBOREL', 'properties'),
    ('causal agent in process', 'OBOREL', 'properties'),
    ('part of', 'OBI', 'properties'),
    ('occurs in', 'AFO,OBOREL', 'properties'),
    ('derives from part of', 'ENVO', 'properties'),
    ('contained in', 'AFO', 'properties'),
]

def retrieve(task):
    query, ontology, kind = task
    try:
        response = client.search_terms(query, ontology, 8, exact=True,
                                       require_definitions=False, kind=kind)
        return {'query': query, 'ontologies': ontology, 'kind': kind,
                'response': response}
    except ValueError as error:
        return {'query': query, 'ontologies': ontology, 'error': str(error)}

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        searches = list(pool.map(retrieve, SEARCHES))
    # Follow exact property hits to inspect definitions and domain/range metadata.
    detail_tasks = []
    for search in searches:
        for item in search.get('response', {}).get('collection', []):
            labels = item.get('label', item.get('prefLabel', []))
            labels = labels if isinstance(labels, list) else [labels]
            if search['query'].casefold() not in [str(x).casefold() for x in labels]:
                continue
            link = item.get('links', {}).get('self')
            if link and link.startswith(client.BASE_URL):
                detail_tasks.append((search['query'], link))
    def detail(task):
        query, link = task
        try:
            return {'query': query, 'response': client.get_json(link[len(client.BASE_URL):])}
        except ValueError as error:
            return {'query': query, 'error': str(error)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        details = list(pool.map(detail, detail_tasks))
    payload = {'date': '2026-11-26', 'coverage': 'Exact searches, first page, eight hits per query; not exhaustive. IOF and DCMI inspected separately.',
               'searches': searches, 'details': details}
    (Path(__file__).parent / 'bioportal_evidence.json').write_text(json.dumps(payload, indent=2) + '\n')
    for search in searches:
        print(json.dumps({'query': search['query'], 'error': search.get('error'), 'total': search.get('response', {}).get('totalCount'),
                          'hits': [{k: x.get(k) for k in ['@id','prefLabel','label','definition']} for x in search.get('response', {}).get('collection', [])]}, ensure_ascii=False))
    print('Saved exact hits and detail records to ontology_review/bioportal_evidence.json')
