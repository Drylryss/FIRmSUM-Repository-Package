"""Exact-document extraction profiles; never apply a case profile by filename."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).parent
REGISTRY=ROOT/'data/reviewed_extractions.json'

def digest(data):return hashlib.sha256(data).hexdigest()

def apply_profile(raw,pdf,registry=None,root=None):
    root=Path(root) if root is not None else ROOT
    registry=registry if registry is not None else (json.loads(REGISTRY.read_text(encoding='utf8')) if REGISTRY.exists() else {})
    audit=dict(applied=False,warnings=[],pdf_sha256=digest(pdf),raw_text_sha256=digest(raw.encode()))
    entry=registry.get(audit['pdf_sha256'])
    if not entry:return raw,audit
    try:
        path=(root/entry['path']).resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError('Profile path outside project')
        data=path.read_bytes()
        if digest(data)!=entry['profile_sha256']:raise ValueError('Profile fingerprint mismatch')
        profile=json.loads(data)
        if profile['pdf_sha256']!=audit['pdf_sha256'] or profile['raw_text_sha256']!=audit['raw_text_sha256']:
            raise ValueError('Original PDF or extraction differs')
        text=profile['text']
        if digest(text.encode())!=profile['text_sha256']:raise ValueError('Reviewed text fingerprint mismatch')
        if not profile.get('provenance') or not profile.get('limitations') or not text.strip():
            raise ValueError('Incomplete review record')
        audit.update(applied=True,profile=profile,original_extracted_text=raw,
            warnings=['A document-specific extraction profile was applied after AI source review. This is a development case, not independent validation; inline citation and spelling artifacts may remain.'])
        return text,audit
    except (OSError,KeyError,ValueError,TypeError) as exc:
        audit['warnings']=['Reviewed extraction was not applied: '+str(exc)+'. Original extraction retained.']
        return raw,audit
