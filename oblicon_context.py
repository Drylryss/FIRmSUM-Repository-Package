"""Decision-local retrieval, not a database of external legal propositions."""
import re
import copy


def link_source_ids(value, packet):
    """Resolve model-selected IDs to original text; never repair unknown IDs."""
    sheet = copy.deepcopy(value)
    lookup = {e['sentence_id']: e['text'] for e in packet['evidence']}
    if not isinstance(sheet, dict) or not isinstance(sheet.get('claims'), list):
        raise ValueError('Claims list required')
    for claim in sheet['claims']:
        ids = claim.pop('source_ids', None)
        if not isinstance(ids, list) or not ids or any(type(i) is not int or i not in lookup for i in ids):
            raise ValueError('Unknown or missing source ID')
        claim['support'] = [dict(sentence_id=i, quote=lookup[i]) for i in dict.fromkeys(ids)]
    return sheet

INSTRUCTIONS = (
    'Philippine Obligations and Contracts digest: use only this decision, not remembered law. '
    'Distinguish the parties\' arguments, lower-court rulings, quoted precedents and the deciding '
    'court\'s own holding. Do not treat a cited precedent as this case\'s disposition. '
    'Preserve distinctions between a sale and a contract to sell, a right of first refusal '
    'and an option, stated consideration and payment, and an express and implied trust. '
    'Do not replace rescission, annulment, nullity or termination with each other. '
    'Include the conclusion, its source-stated legal reason, the remedy, and material '
    'conditions or exceptions when supported. Preserve who must pay or perform, whether '
    'an obligation is already due, and which awards are retained, modified or deleted. '
    'Never supply an article number, doctrine, interest rate or exception from memory. '
    'If the supplied source lacks a reason or qualification, do not invent one.'
)


def retrieve_ruling_context(rows, packet, max_chars=12000):
    """Bounded, contiguous windows after an explicit deciding-court heading.

    Retrieval is candidate evidence, not a conclusion that a passage is a holding.
    No heading means no inferred boundary and no automatic supplementation.
    """
    if not packet['available'] or packet['role'] != 'RULING':
        return packet
    heading = re.compile(r'\b(?:our ruling|the court[’\']s ruling|ruling of the court|the ruling of the court|the petition is meritorious|the petition has merit|the petition lacks merit)\b', re.I)
    starts = [i for i, row in enumerate(rows) if heading.search(row['text'])]
    if not starts:
        return packet
    start = starts[-1]
    end = next((i for i in range(start, len(rows))
                if re.search(r'\bSO ORDERED\b', rows[i]['text'])), len(rows)-1)
    scoring = re.compile(r'\b(?:article\s+\d+|because|therefore|held|hold|entitled|'
                         r'obligation|condition|WHEREFORE|damages|interest|affirmed|denied|granted)\b', re.I)
    ranked = sorted(range(start, end+1), key=lambda i: (
        bool(re.search(r'\bWHEREFORE\b', rows[i]['text'], re.I)),
        len(scoring.findall(rows[i]['text'])), i), reverse=True)
    selected = {e['sentence_id'] for e in packet['evidence']}
    size = sum(len(e['text']) for e in packet['evidence'])
    extra = {}
    for i in ranked:
        if not scoring.search(rows[i]['text']):
            continue
        window = rows[max(start,i-1):min(end+1,i+3)]
        missing = [s for s in window if s['id'] not in selected]
        cost = sum(len(s['text']) for s in missing)
        if size + cost > max_chars:
            continue  # Never cut a sentence or a window to meet the budget.
        for s in missing:
            extra[s['id']] = dict(sentence_id=s['id'],text=s['text'])
            selected.add(s['id'])
        size += cost
    return dict(packet, evidence=packet['evidence'] + [extra[i] for i in sorted(extra)],
        domain_context=dict(method='decision-local court-section windows',
                            added_sentence_ids=sorted(extra),
                            attribution_verified=False, external_knowledge_used=False))
