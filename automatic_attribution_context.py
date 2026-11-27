"""Keep the speaker of requested relief visible in automatic evidence."""
import re

def restore_reference_context(rows, packet):
    """Retain nearby antecedents for explicit references such as 'the said rule'."""
    selected={e['sentence_id']:e for e in packet['evidence']}
    audit=[]
    for i,row in enumerate(rows):
        if row['id'] not in selected or not re.search(r'\b(?:the said|this|that|such) (?:rule|provision|article)\b',row['text'],re.I):
            continue
        context=[{'sentence_id':r['id'],'text':r['text']} for r in rows[max(0,i-2):i]]
        if not context:continue
        item=selected[row['id']]
        merged={c['sentence_id']:c for c in item.get('attribution_context',[])+context}
        selected[row['id']]=dict(item,attribution_context=list(merged.values()),
            source_context=item.get('source_context','')+' Resolve references using the preceding source context; do not guess a rule number.')
        for ctx in context:selected.setdefault(ctx['sentence_id'],dict(ctx,context_only=True))
        audit.append({'sentence_id':row['id'],'context_ids':[c['sentence_id'] for c in context]})
    return dict(packet,evidence=[selected[k] for k in sorted(selected)],reference_context_audit=audit)

def restore_prayer_context(rows, packet):
    if packet['role'] not in {'FACT','RULING'}:
        return packet
    selected={e['sentence_id']:e for e in packet['evidence']}
    changes=[]
    for i,row in enumerate(rows):
        if not re.search(r'\b(?:he|she|plaintiff|petitioner|respondent)\s+prayed\b|\bcomplaint\b.*\bpraying\b',row['text'],re.I):
            continue
        end=i+1
        while end<len(rows) and end<i+15:
            text=rows[end]['text']
            if not re.search(r'^\s*(?:\d+[.)]?\s*)?(?:declaring|ordering|to pay|for such|\d+[.)]?$)',text,re.I):
                break
            end+=1
        hits=[r for r in rows[i+1:end] if r['id'] in selected]
        if not hits:
            continue
        # Provide one complete attributed quotation, avoiding detached order fragments.
        anchor=dict(sentence_id=row['id'],text=row['text'],context_only=True)
        selected[row['id']]=anchor
        for prev in rows[max(0,i-3):i]:
            selected.setdefault(prev['id'],dict(sentence_id=prev['id'],text=prev['text'],context_only=True))
        for hit in hits:
            selected[hit['id']]=dict(selected[hit['id']],source_context='Requested relief in a party pleading, not an adjudicated order',
                                    attribution_context=[{'sentence_id':r['id'],'text':r['text']} for r in rows[max(0,i-3):i+1]])
        changes.append({'prayer_sentence_id':row['id'],'requested_relief_ids':[r['id'] for r in hits]})
    if not changes:return packet
    return dict(packet,evidence=[selected[k] for k in sorted(selected)],prayer_context_audit=changes)


def restore_argument_context(rows, packet):
    """Attach the introductory speaker to enumerated party submissions."""
    selected={e['sentence_id']:dict(e) for e in packet['evidence']}
    for i,row in enumerate(rows):
        if not re.search(r'\b(?:petitioners?|respondents?|plaintiffs?|defendants?)\s+(?:aver|avers|argue|argues|assert|asserts|contend|contends)\s+(?:that)?\s*:',row['text'],re.I):
            continue
        for item in rows[i+1:i+12]:
            text=item['text'].strip()
            if not (text.isupper() or re.match(r'^(?:[IVX]+[.)]|\d+[.)])\s',text)):
                break
            if item['id'] in selected:
                e=selected[item['id']]
                e['source_context']='Enumerated party submission: preserve the introductory speaker; not an unqualified factual finding.'
                context=e.setdefault('attribution_context',[])
                if not any(c['sentence_id']==row['id'] for c in context):
                    context.append({'sentence_id':row['id'],'text':row['text']})
                selected.setdefault(row['id'],dict(sentence_id=row['id'],text=row['text'],context_only=True))
    return dict(packet,evidence=[selected[k] for k in sorted(selected)])
