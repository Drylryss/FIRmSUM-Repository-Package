"""Narrow event-context review signals. Never infer that unflagged text is true."""
import re

# Deliberately limited to explicit active returned-check clauses. No entity
# resolution is guessed: a renamed recipient is a review signal, not a verdict.
RETURN = re.compile(
    r'\breturned\s+(?:the\s+|said\s+)?checks?\s+to\s+'
    r'(?P<recipient>[^.;:\n]+?)(?=\s+by\s+way\s+of\b|\s+through\b|[.;:\n]|$)', re.I)
REFUSAL = re.compile(r'\b(?:refus\w*|reject\w*|object\w*|did\s+not\s+(?:agree|consent)|without\s+consent)\b',re.I)
TERMINATION = re.compile(r'\b(?:pre[\s-]*terminat\w*|early\s+termination|terminat\w*.{0,30}\blease|lease.{0,30}\bterminat\w*)',re.I)

def recipients(text):
    def normalize(value):
        value=re.sub(r'\s*[-–]\s*','-',value.casefold())
        return re.sub(r'\s+',' ',value).strip()
    return {normalize(m['recipient']) for m in RETURN.finditer(text)}

def inspect_event_context(source,draft):
    flags=[]
    source_recipients=recipients(source)
    draft_recipients=recipients(draft)
    if len(source_recipients)==1 and draft_recipients-source_recipients:
        flags.append('returned_check_recipient_requires_review')
    if (TERMINATION.search(source) and REFUSAL.search(source)
            and TERMINATION.search(draft) and not REFUSAL.search(draft)):
        flags.append('lease_termination_refusal_context_requires_review')
    return dict(flags=flags,source_return_recipients=sorted(source_recipients),
        draft_return_recipients=sorted(draft_recipients),automatic_acceptance=False,
        limitation='Limited lexical patterns. Aliases and unrelated refusals require source review; omission is not necessarily a false claim. No entailment certification.')
