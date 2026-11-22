"""Structural ruling coverage checks, not a semantic legal verifier."""
import re


def assess_ruling(evidence, disposition, current_order_checked):
    ids={e['sentence_id'] for e in evidence}
    disposition=set(disposition)
    reasons=[]
    for e in evidence:
        if e['sentence_id'] in disposition:
            continue
        text=re.sub(r'^\s*(?:\[\d+\]|\d+)\s*','',e['text']).strip()
        # Bare conclusions/closings are not an explanation of the decision.
        if re.fullmatch(r'(?:SO ORDERED|We (?:agree|disagree|reverse|affirm)|'
                        r'The (?:petition|appeal) (?:is|has been) (?:granted|denied|dismissed))\s*\.',text,re.I):
            continue
        if len(re.findall(r'\b\w+\b',text))>=6:
            reasons.append(e['sentence_id'])
    checks=dict(current_court_order_checked=bool(current_order_checked),
                complete_identified_disposition=bool(disposition) and disposition<=ids,
                supporting_passages_present=bool(reasons),supporting_sentence_ids=reasons,
                essential_reasoning_verified=False,legal_accuracy_verified=False)
    problems=[]
    if not checks['current_court_order_checked']:
        problems.append('The deciding court\'s final order could not be independently checked against the source.')
    if not checks['complete_identified_disposition']:
        problems.append('The displayed ruling does not retain the complete identified final order.')
    if not reasons:
        problems.append('Only the outcome or bare conclusions are available; supporting reasoning needs review.')
    return checks,problems
