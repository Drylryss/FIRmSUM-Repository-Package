"""Recover explicit issue statements from source text without case-specific IDs."""
import re

ANCHOR = re.compile(r'\b(?:(?:sole|single|main|principal|central|threshold) issue (?:in this case |to be resolved |before (?:us|the court) )?(?:is|concerns|to be|in this case)|issues? (?:before the court|advanced for|presented for|to be resolved)|our task is|the issues are|the following issues|raises? the following (?:issues|questions)|faulting the appellate court)\b',re.I)
QUESTION = re.compile(r'\bwhether\b',re.I)

def recover_issue_evidence(rows, packet, *, allow_petition_grounds=True):
    if packet['role'] != 'ISSUE':
        return packet
    selected={e['sentence_id']:e for e in packet['evidence']}
    recovered=[]
    for i,row in enumerate(rows):
        text=row['text']
        if not ANCHOR.search(text):
            continue
        # Avoid trial-court narratives presented as the deciding court's questions.
        if re.search(r'\b(?:trial court ruled|rtc ruled|in that case|in its appeal)\b',text,re.I):
            continue
        chosen=[row]
        if (not QUESTION.search(text) and not re.search(r'\b(?:concerns|our task is)\b',text,re.I)):
            for nxt in rows[i+1:i+15]:
                value=nxt['text'].strip()
                if QUESTION.search(value) or re.fullmatch(r'(?:[IVX]+|\d+)[.)]?',value) or (value.isupper() and len(value)>10):
                    chosen.append(nxt)
                else:
                    break
        for item in chosen:
            if item['id'] not in selected:
                selected[item['id']]={'sentence_id':item['id'],'text':item['text']}
                recovered.append(item['id'])
    if not selected and allow_petition_grounds:
        # Current petition grounds can support questions, with attribution preserved.
        grounds = re.compile(r"\b(?:now petitioners in this case|petitioners? (?:in this case )?(?:argue|assert|contend|maintain)s? that)\b", re.I)
        for i,row in enumerate(rows):
            if not grounds.search(row['text']):
                continue
            for item in rows[i:i+6]:
                if re.search(r"\b(?:ruling of the court|our ruling|in their comment)\b",item['text'],re.I):
                    break
                selected[item['id']]={'sentence_id':item['id'],'text':item['text']}
                recovered.append(item['id'])
            break
    if not recovered:
        return packet
    return dict(packet,evidence=[selected[i] for i in sorted(selected)],available=True,problems=[],
                issue_recovery={'method':'explicit source issue markers','sentence_ids':recovered,
                                'previous_problems':packet.get('problems',[]),
                                'semantic_support_verified':False})
