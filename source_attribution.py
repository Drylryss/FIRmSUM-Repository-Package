"""Preserve attribution evidence and block unsafe blending, without guessing roles."""
import re

VERSION='source-attribution-v1'


def prepare_attribution(role, evidence, cleaned):
    records=[]
    for item in evidence:
        text=cleaned[item['sentence_id']]
        markers=[]
        patterns={
            'party_account':r'\b(?:claimed|claims|alleged|alleges|contended|countered|pleaded|version of|according to)\b',
            'prior_court':r'\b(?:trial court|Regional Trial Court|Court of Appeals|RTC|CA)\b',
            'present_court':r'\b(?:this Court|we (?:hold|find|rule|concur)|Supreme Court)\b',
            'holding':r'\b(?:ruled|held|ordered|finding|concurs|we (?:hold|find|rule)|denied|granted|affirmed|reversed)\b',
        }
        for kind,pattern in patterns.items():
            for match in re.finditer(pattern,text,re.I):
                markers.append(dict(kind=kind,text=match.group(),start=match.start(),end=match.end()))
        records.append(dict(sentence_id=item['sentence_id'],text=text,markers=markers,
                            attribution_resolved=False))
    kinds={m['kind'] for r in records for m in r['markers']}
    reasons=[]
    if 'party_account' in kinds:
        reasons.append('Party accounts require explicit speaker and allegation attribution before rewriting.')
    if 'prior_court' in kinds:
        reasons.append('Earlier court proceedings require explicit court and outcome attribution before rewriting.')
    if role=='ISSUE' and 'holding' in kinds:
        reasons.append('Issue evidence includes a holding or disposition; do not rewrite it as an unanswered question.')
    return dict(version=VERSION,records=records,generation_allowed=not reasons,reasons=reasons,
                semantic_accuracy_verified=False,
                limitation='Markers are routing signals, not resolved legal actors. Unmarked evidence is not certified accurate.')
