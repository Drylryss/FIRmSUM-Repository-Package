"""Conservative issue-to-reasoning hints, never entailment or legal validation."""
import re
from grounding import terms

GENERIC = set('whether issue issues question questions trial appellate supreme decision judgment '
              'erred error proper properly raised rendering basis present circumstances '
              'following single sole given foregoing'.split())
ANSWER = re.compile(r'\b(?:because|cannot|never|not|must|liable|entitled|justifies|'
                    r'agrees|finds|holds|rules|reduced|reduces|retains|affirmed|denied|granted)\b', re.I)


def assess_issue_coverage(sections, disposition_ids):
    """Flag absent lexical candidates; a match is explicitly only a candidate.

    Check the delivered paragraphs, excluding the disposition, so a bare
    grant/denial cannot stand in for explanations of all enumerated questions.
    """
    issue = sections.get('ISSUE', {})
    ruling = sections.get('RULING', {})
    text = issue.get('text', '')
    starts = list(re.finditer(r'\bwhether\b', text, re.I))
    questions = []
    candidates = [e for e in ruling.get('evidence', []) if e['sentence_id'] not in disposition_ids]
    for n,match in enumerate(starts):
        question = text[match.start():starts[n+1].start() if n+1<len(starts) else len(text)].strip()
        query = set(terms(question)) - GENERIC
        supporting = []
        for e in candidates:
            overlap = query & (set(terms(e['text'])) - GENERIC)
            if len(overlap) >= 2 and ANSWER.search(e['text']):
                supporting.append({'sentence_id': e['sentence_id'], 'matched_terms': sorted(overlap)})
        questions.append({'number': n+1, 'question': question,
            'status': 'candidate_reasoning_found' if supporting else 'review_required',
            'broad_appellate_question': bool(not supporting and len(query)<=5 and re.search(
                r'\b(?:sustain|affirm|uphold)\w*\s+[^.;?]{0,90}\b(?:complaint|judgment|decision)\b',question,re.I)),
            'candidate_evidence': supporting, 'answer_verified': False})
    warnings=[]
    broad=[q['number'] for q in questions if q['broad_appellate_question']]
    missing=[q['number'] for q in questions if q['status']=='review_required' and not q['broad_appellate_question']]
    if broad:
        warnings.append('Broad appellate question(s) '+', '.join(map(str,broad))+': automatic word matching cannot determine whether the selected reasoning is complete. Review the procedural and substantive reasons; a lexical mismatch alone does not establish missing evidence.')
    if missing:
        warnings.append('Issue coverage needs review: no clear reasoning match was found for question(s) '+
                        ', '.join(map(str,missing))+'. This heuristic can miss paraphrases; compare with the full decision.')
    if not questions:
        warnings.append('Issue coverage could not be assessed: no explicit whether-question was available. Review the full decision.')
    return {'method':'lexical_candidates_excluding_disposition_v2_broad_questions',
            'completeness_verified':False, 'questions':questions, 'warnings':warnings}
