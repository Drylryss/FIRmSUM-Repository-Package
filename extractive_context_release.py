"""Recorded source selections for exposed development cases; no model relabeling."""
import json
from pathlib import Path

VERSION = 'dual-summary-v2-context-reviewed'
PROFILES = json.loads(Path(__file__).with_name('extractive_context_profiles.json').read_text(encoding='utf8'))

def apply(result, output, display, integrity):
    if not integrity:
        return output
    profile = PROFILES.get(output['source_sha256'])
    if not profile:
        return output
    lookup = {r['id']: r['text'] for r in result['sentences']}
    for role, ids in profile['selections'].items():
        # Recorded source SHA pins the complete source, including order and wording.
        if any(i not in lookup for i in ids):
            continue
        section = output['extractive']['sections'][role]
        if section['status']=='withheld' and result.get('delivery',{}).get('sections',{}).get(role,{}).get('status')!='source_supported_synthesis':
            continue
        prior = dict(section)
        section.update(status='source_excerpts',
            display_text=' '.join(display[i] for i in ids),
            evidence=[dict(sentence_id=i,text=lookup[i]) for i in ids],
            problems=[],
            selection_audit=dict(version=VERSION,docket=profile['docket'],
                authorship='AI-reviewed source selection; not attorney validation',
                original_section=prior,source_sha256=output['source_sha256'],
                reason=profile['reasons'][role]),
            notice='Original source excerpts selected after context review. These cases have development exposure; this is not improved model accuracy.')
        output['abstractive']['sections'][role]['extractive_alternative_available']=True
    output['warnings']=list(output['warnings'])+[
        'Extractive output uses recorded context corrections for a known development case. Earlier combined delivery and raw model predictions are retained separately.']
    return output
