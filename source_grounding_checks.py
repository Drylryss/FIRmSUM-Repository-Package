"""Cleanup experiments and rejection-only signals; never certify legal accuracy."""
import hashlib
import re
from philippine_rewriting_candidate import review
from event_context_checks import inspect_event_context

# Exact observed publisher glyph sequence, not a fuzzy match on party names.
WATERMARK='\u2112\u03b1w\u03c1hi\u09f7'
STAGES=('schematic design','design development','contract document')
COURTS=('U.S. District Court','Second Circuit','Southern District of New York',
        'Court of Justice of the Philippines')


def enforcement_reference_flags(source,draft):
    """Narrow lexical absence checks; presence never verifies a proceeding."""
    flags=[]
    def commission(text):
        return bool(re.search(r'\bSecurities\s+and\s+Exchange\s+Commission\b',text,re.I)
                    or re.search(r'\bSEC\b(?!\.\s*\d)',text))
    if commission(draft) and not commission(source):
        flags.append('unsupported_institution:Securities and Exchange Commission')
    references={
        'Securities Act of 1933':r'\bSecurities\s+Act\s+of\s+1933\b',
        'Rule 10b-5':r'\bRule\s+10\s*b\s*[-–]\s*5\b',
        'anti-money-laundering':r'\banti[\s-]+money[\s-]+laundering\b',
    }
    for name,pattern in references.items():
        if re.search(pattern,draft,re.I) and not re.search(pattern,source,re.I):
            flags.append('unsupported_enforcement_reference:'+name)
    return flags


def clean_source(raw):
    """Replace only an exact standalone artifact with spaces, preserving offsets."""
    edits=[]
    pattern=re.compile(r'(?<!\S)'+re.escape(WATERMARK)+r'(?!\S)')
    chars=list(raw)
    for match in pattern.finditer(raw):
        start,end=match.span()
        edits.append(dict(start=start,end=end,removed=match.group(),replacement=' '*(end-start),
                          reason='exact_known_publisher_watermark'))
        chars[start:end]=' '*(end-start)
    cleaned=''.join(chars)
    assert len(cleaned)==len(raw)
    return dict(raw=raw,cleaned=cleaned,edits=edits,offsets_preserved=True,
                raw_sha256=hashlib.sha256(raw.encode('utf8')).hexdigest(),
                cleaned_sha256=hashlib.sha256(cleaned.encode('utf8')).hexdigest())


def stage_percentages(text):
    """Only compare unambiguous single-stage clauses with one distinct percent."""
    found={stage:set() for stage in STAGES}
    clauses=re.split(r'(?<=[.!?;])\s+',text)
    for clause in clauses:
        stages=[stage for stage in STAGES if stage in clause.lower()]
        values={float(m.group(1)) for m in re.finditer(r'\b(\d+(?:\.\d+)?)\s*(?:%|percent\b)',clause,re.I)}
        if len(stages)==1 and len(values)==1:
            found[stages[0]].update(values)
    return found


def assess(role,source,draft):
    flags=review(role,source,draft)['flags']
    flags.extend(enforcement_reference_flags(source,draft))
    flags.extend(inspect_event_context(source,draft)['flags'])
    # Losing an express condition is a review trigger, not proof that the
    # transaction became unconditional. Other source wording may explain it.
    if (re.search(r'\bdeed of conditional sale\b',source,re.I)
            and re.search(r'\bdeed of sale\b',draft,re.I)
            and not re.search(r'\b(?:conditional|conditioned|subject to)\b',draft,re.I)):
        flags.append('conditional_sale_qualification_requires_review')
    # A shared amount or date does not support a changed kind of charge.
    for kind in ('early','late'):
        pattern=r'\b'+kind+r'\s+payment\s+charges?\b'
        if re.search(pattern,draft,re.I) and not re.search(pattern,source,re.I):
            flags.append('unsupported_payment_charge_type:'+kind)
    for court in COURTS:
        if court.lower() in draft.lower() and court.lower() not in source.lower():
            flags.append('unsupported_court_reference:'+court)
    source_rates=stage_percentages(source)
    draft_rates=stage_percentages(draft)
    for stage in STAGES:
        if len(source_rates[stage])==len(draft_rates[stage])==1 and source_rates[stage]!=draft_rates[stage]:
            flags.append('stage_percentage_mismatch:'+stage)
    # Detection is intentionally narrow; unflagged drafts still require review.
    return dict(flags=sorted(set(flags)),requires_source_review=True,
                automatic_acceptance=False,legal_accuracy_verified=False,
                action='reject_or_source_review' if flags else 'source_review_required')
