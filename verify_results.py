from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent
read=lambda p:json.loads((ROOT/p).read_text(encoding='utf8'))
rows=read('results/section_metrics.json')
assert len(rows)==96 and len({(r['docket'],r['role'],r['workflow']) for r in rows})==96
revised=read('outputs/all_eight_rubric_revision_20261106/revised_summaries.json')
for r in rows:
    for k in ('prediction','reference'):
        assert hashlib.sha256(r[k].encode()).hexdigest()==r[k+'_sha256']
    if r['workflow']=='FIRmSUM': assert r['prediction']==revised[r['docket']][r['role']]
for d in revised:
    for role in ('FACT','ISSUE','RULING'):
        assert len({r['reference'] for r in rows if r['docket']==d and r['role']==role})==1
    assert (ROOT/'raw_cases'/('G.R. No. '+d+'.pdf')).read_bytes()==(ROOT/'outputs/all_eight_rubric_revision_20261106/full_cases'/(d+'.pdf')).read_bytes()
annotations=[json.loads(s) for s in (ROOT/'data/attorney_approved_20261127/sentences.jsonl').read_text(encoding='utf8').splitlines()]
assert len(annotations)==570 and all(r['final_label']==r['label'] and r['review_status']=='APPROVED' for r in annotations)
packet=read('data/additional_packet_approved_20261127/workbook_rows.json')
assert len(packet)==374 and sum(r['evaluation_included'] for r in packet)==370
assert sum(r['evaluation_included'] and r['unit_type']=='sentence' for r in packet)==329
assert all(r['final_label']==r['proposed_label'] and r['review_status']=='APPROVED' for r in packet)
print('Verified 96 comparison pairs, identical references, eight raw PDFs, and both approved annotation datasets.')
