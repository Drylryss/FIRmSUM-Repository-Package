"""Apply explicitly recorded AI-edited rewrites, never unreviewed generation."""
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).parent
REGISTRY=ROOT/'data/reviewed_rewrites.json'

def sha(text):return hashlib.sha256(text.encode('utf8')).hexdigest()

def apply_reviewed_rewrites(result,delivery,registry=None,root=None):
    registry=registry if registry is not None else (json.loads(REGISTRY.read_text(encoding='utf8')) if REGISTRY.exists() else {})
    rows=result.get('sentences',[]);fingerprint=sha(' '.join(r['text'] for r in rows))
    entry=registry.get(fingerprint)
    if not entry:return delivery
    output=copy.deepcopy(delivery)
    try:
        root=Path(root) if root is not None else ROOT
        path=(root/entry['path']).resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError('Invalid review path')
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('Review record changed')
        record=json.loads(raw)
        if record['source_sha256']!=fingerprint or delivery.get('source_sha256')!=fingerprint:
            raise ValueError('Source fingerprint differs')
        source={r['id']:r['text'] for r in rows}
        if len(source)!=len(rows):raise ValueError('Duplicate source identifiers')
        if record.get('authorship')!='AI-edited source review' or not record.get('development_case'):
            raise ValueError('Missing authorship or development disclosure')
        if set(record['claims'])!={'FACT','ISSUE','RULING'} or not all(record['claims'].values()):
            raise ValueError('All three reviewed sections are required')
        changes={}
        for role,claims in record['claims'].items():
            section=output['sections'][role]
            if section['status']=='withheld':raise ValueError('Cannot override withheld source section')
            for claim in claims:
                if not claim['text'].strip() or not claim['supports'] or not claim.get('review_note'):
                    raise ValueError('Incomplete claim review')
                for support in claim['supports']:
                    if source.get(support['sentence_id'])!=support['text']:raise ValueError('Supporting passage differs')
            text=' '.join(c['text'] for c in claims)
            if role=='RULING':
                ids=result['verification']['disposition_sentence_ids']
                if ids!=record['protected_order_ids'] or not ids:raise ValueError('Final order differs')
                # Protect exact original order wording, including qualifications.
                text+=' '+' '.join(source[i] for i in ids)
            changes[role]=(text,claims)
        for role,(text,claims) in changes.items():
            section=output['sections'][role]
            section['source_excerpt_before_review']=section['display_text']
            section.update(text=text,display_text=text,status='source_reviewed_rewrite',
                output_kind='reviewed_rewrite_with_protected_order' if role=='RULING' else 'source_reviewed_rewrite',
                status_label='AI-edited rewrite with verbatim order · review required' if role=='RULING' else 'AI-edited source-supported rewrite · review required',
                claim_review=claims,authorship=record['authorship'],legal_accuracy_verified=False)
        output['artifact_type']='reviewed_hybrid_draft'
        output['reviewed_rewriting']=record
        output['warnings'].append('This known development case uses recorded AI-edited rewrites, not automatically accepted LegalPegasus output or independent attorney validation. The final order remains verbatim.')
        return output
    except (OSError,KeyError,TypeError,ValueError) as exc:
        output['warnings'].append('Reviewed rewrites were not applied: '+str(exc)+'. Source delivery retained.')
        return output
