"""Question-guided Ruling evidence, with final orders retained in source order."""
import re

STOP=set('whether the a an and or of to in on is was were are be been that this it as only had have has court petition petitioner petitioners respondent respondents agreed agreement stated question issue'.split())

def terms(text):
    return {w for w in re.findall(r'[a-z]+|\d+(?:,\d{3})*(?:\.\d+)?',text.lower())
            if w not in STOP and (len(w)>2 or w.isdigit())}

def focus_ruling(packet):
    if packet.get('sheet_mode')!='automatic' or packet.get('role')!='RULING' or not packet.get('issue_questions'):
        return packet
    evidence=packet.get('evidence',[]);query=terms(' '.join(packet['issue_questions']))
    # An overlap for one question must not prune evidence needed by another.
    for question in packet['issue_questions']:
        if not any(len(terms(question) & terms(e.get('reading_text',e['text'])))>=2
                   and not re.search(r'\b(?:threshold issue|issues? (?:is|are)|whether)\b',e['text'],re.I)
                   for e in evidence):
            return packet
    anchors=[i for i,e in enumerate(evidence) if len(query & terms(e.get('reading_text',e['text'])))>=2
             and not re.search(r'\b(?:threshold issue|issues? (?:is|are)|whether)\b',e['text'],re.I)]
    disposition=next((i for i,e in enumerate(evidence) if re.search(
        r'\b(?:WHEREFORE|IN LIGHT OF ALL THE FOREGOING|ACCORDINGLY|IN VIEW OF THE FOREGOING)\b',e['text'],re.I)),None)
    # No clear question match or operative boundary: keep the original evidence.
    if not anchors or disposition is None:return packet
    selected=set(range(disposition,len(evidence)))
    for i in anchors:
        selected.update(range(max(0,i-1),min(len(evidence),i+2)))
    # Retain source windows around explicit statutory bases in the current ruling.
    for i,e in enumerate(evidence):
        if re.search(r'\bArticle\s+\d+',e['text'],re.I):
            selected.update(range(max(0,i-1),min(len(evidence),i+2)))
    chosen=[e for i,e in enumerate(evidence) if i in selected]
    # Context IDs remain available for valid citations even when not targets.
    lookup={e['sentence_id']:e for e in evidence}
    keep={e['sentence_id'] for e in chosen}
    for e in chosen:keep.update(c['sentence_id'] for c in e.get('attribution_context',[]) if c['sentence_id'] in lookup)
    return dict(packet,evidence=[e for e in evidence if e['sentence_id'] in keep],
        ruling_focus_audit={'method':'question-term overlap plus statutory and disposition windows',
            'retained_source_ids':sorted(keep),'excluded_source_ids':[e['sentence_id'] for e in evidence if e['sentence_id'] not in keep],
            'complete_issue_coverage_verified':False})
