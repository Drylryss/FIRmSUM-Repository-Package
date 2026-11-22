"""Apply locally reviewed exact-document edits; never guess amounts globally."""
import hashlib
import json
from pathlib import Path

REGISTRY=Path(__file__).with_name('data')/'reviewed_source_corrections.json'

def apply_reviewed_corrections(text,pdf_bytes,registry=None):
    digest=hashlib.sha256(pdf_bytes).hexdigest()
    entries=registry if registry is not None else (json.loads(REGISTRY.read_text(encoding='utf8')) if REGISTRY.exists() else {})
    record=entries.get(digest)
    audit=dict(applied=False,edits=[],pdf_sha256=digest,raw_text_sha256=hashlib.sha256(text.encode('utf8')).hexdigest(),warnings=[])
    if not record:return text,audit
    if audit['raw_text_sha256']!=record['raw_text_sha256']:
        audit['warnings']=['A reviewed correction exists for this PDF, but its extracted text differs; no corrections were applied.']
        return text,audit
    edits=sorted(record['edits'],key=lambda e:e['start'])
    end=0
    for e in edits:
        if e['start']<end or text[e['start']:e['end']]!=e['before'] or not e.get('source_url') or not e.get('source_page'):
            audit['warnings']=['Reviewed corrections failed their exact-source checks; no corrections were applied.']
            return text,audit
        end=e['end']
    corrected=text
    for e in reversed(edits):corrected=corrected[:e['start']]+e['after']+corrected[e['end']:]
    audit.update(applied=True,edits=edits,original_extracted_text=text,
        corrected_text_sha256=hashlib.sha256(corrected.encode('utf8')).hexdigest(),
        review_method=record['review_method'])
    return corrected,audit
