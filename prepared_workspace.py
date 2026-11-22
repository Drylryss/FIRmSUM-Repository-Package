"""Expose immutable revised assisted summaries in the three-tab workspace."""
import hashlib
import json
import io
import re
from functools import lru_cache
from pathlib import Path
from delivery import prepare_delivery
from dual_summary import prepare_outputs

ROOT = Path(__file__).resolve().parent
RELEASE = ROOT/'outputs/all_eight_rubric_revision_20261106'
CASES = ('106063','114950','127206','174012','176697','202989','211972','212038')
# Editorial selections for the saved demonstration outputs only. Keep model labels intact.
PREPARED_ISSUE_EXCERPTS = {
    '106063': [115],
    '114950': [147],
    '174012': [19, 20, 21, 22],
    '202989': [25, 31, 33, 35],
    '211972': [63],
}


def load_case(docket):
    if docket not in CASES:
        raise ValueError('Unknown prepared case')
    result = json.loads((ROOT/'outputs/eight_case_v13_20261102'/f'{docket}.json').read_bytes())
    summaries = json.loads((RELEASE/'revised_summaries.json').read_bytes())[docket]
    references = json.loads((RELEASE/'source_passages.json').read_bytes())[docket]
    issue_mapping = json.loads((RELEASE/'issue_sentence_references.json').read_bytes()).get(docket)
    result['execution_mode'] = 'prepared'
    result['delivery'] = prepare_delivery(result)
    result['summary_outputs'] = prepare_outputs(result)
    extract_issue = result['summary_outputs']['extractive']['sections']['ISSUE']
    if extract_issue['status'] == 'withheld' and docket in PREPARED_ISSUE_EXCERPTS:
        lookup = {row['id']: row['text'] for row in result['sentences']}
        evidence = [{'sentence_id': sid, 'text': lookup[sid]}
                    for sid in PREPARED_ISSUE_EXCERPTS[docket]]
        original_problems = list(extract_issue.get('problems', []))
        extract_issue.update(status='source_excerpts',
            display_text=' '.join(item['text'] for item in evidence),
            evidence=evidence, problems=[],
            selection_audit={'origin': 'prepared_editorial_source_selection',
                             'original_withholding_reasons': original_problems,
                             'automatic_selection': False},
            notice='Exact source excerpts selected for the saved prepared output; not a new automatic selection.')
    abstract = result['summary_outputs']['abstractive']
    abstract.update(sheet_mode='prepared', producer='Saved AI-assisted revised summary',
                    release='all_eight_rubric_revision_20261106', generated_this_request=False,
                    prepared_sheet_lookup_enabled=True, prepared_source_supplements_enabled=True,
                    notice='Saved revised assisted output; not a fresh automatic generation.')
    # These passages are a case-level support collection, not sentence-level citations.
    result['prepared_release'] = {'release': abstract['release'], 'source_passages': references,
        'source_passage_scope': 'case-level editorial support; not an exhaustive per-claim mapping',
        'summary_sha256': hashlib.sha256(json.dumps(summaries, sort_keys=True).encode()).hexdigest()}
    for role in ('FACT','ISSUE','RULING'):
        selected = result['summary_outputs']['extractive']['sections'][role].get('evidence', [])
        if not selected:
            selected = result['delivery']['sections'].get(role, {}).get('evidence', [])
        lookup = {row['id']: row['text'] for row in result['sentences']}
        evidence = [dict(item) for item in selected
                    if lookup.get(item.get('sentence_id')) == item.get('text')]
        scope = 'Selected source context for this section; not verified support for every revised statement.'
        if role == 'ISSUE' and issue_mapping:
            if issue_mapping['issue_sha256'] != hashlib.sha256(summaries[role].encode()).hexdigest():
                raise ValueError('Issue references require review after summary changes')
            evidence = issue_mapping['evidence']
            if not all(lookup.get(item['sentence_id']) == item['text'] for item in evidence):
                raise ValueError('Issue reference no longer matches the source sentence')
            scope = ('AI-assisted sentence references supporting the revised question. '
                     'Some passages state the Court’s reasoning or resolution rather than a verbatim question.')
        abstract['sections'][role].update(display_text=summaries[role], status='assisted_revised',
            sheet_origin='AI-prepared development sheet with editorial revision', evidence=evidence,
            evidence_scope=scope,
            problems=[], legal_accuracy_verified=False, automatic_acceptance=False)
    result['qwen'] = {}  # Historical raw drafts do not explain the revised wording.
    return result


def matching_pdf(data):
    digest = hashlib.sha256(data).digest()
    for docket in CASES:
        path = RELEASE/'full_cases'/f'{docket}.pdf'
        if path.is_file() and hashlib.sha256(path.read_bytes()).digest() == digest:
            return docket
    try:
        from pypdf import PdfReader
        text = '\n'.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages)
        return matching_source_text(text)
    except Exception:
        # Invalid/unreadable PDFs must go through the normal upload validation.
        return None


def words(text):
    return re.findall(r'[a-z0-9]+', text.lower())


def shingles(tokens):
    return set(tuple(tokens[i:i+5]) for i in range(len(tokens)-4))


@lru_cache(maxsize=8)
def reference_text(docket):
    from pypdf import PdfReader
    return '\n'.join(page.extract_text() or '' for page in PdfReader(RELEASE/'full_cases'/f'{docket}.pdf').pages)


def matching_source_text(text):
    """Require near-identical full decision content, never trust the filename."""
    tokens = words(text)
    if len(tokens) < 300:
        return None
    candidates = []
    header = text[:6000]
    for docket in CASES:
        if not re.search(r'G\s*\.?\s*R\s*\.?\s*(?:No\.?\s*)?'+docket+r'\b', header, re.I):
            continue
        reference = words(reference_text(docket))
        if tokens == reference:
            candidates.append(docket)
            continue
        if not 0.95 <= len(tokens)/len(reference) <= 1.05:
            continue
        supplied, expected = shingles(tokens), shingles(reference)
        overlap = len(supplied & expected)
        if overlap / len(supplied) >= 0.97 and overlap / len(expected) >= 0.97:
            candidates.append(docket)
    if len(candidates) == 1:
        return candidates[0]
    return None
