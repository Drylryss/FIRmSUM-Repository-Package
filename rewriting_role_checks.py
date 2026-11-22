"""Research-only failure screens. Passing is not semantic verification."""
import re

OUTCOME = re.compile(r'\b(granted|denied|dismissed|affirmed|reversed|set aside|lifted|moot)\b',re.I)

def screen_role(role, source, draft):
    flags=[]
    if not draft.strip():return ['empty_generation']
    if role=='ISSUE':
        if not re.search(r'\bwhether\b|\?',draft,re.I):flags.append('issue_question_form_missing')
        if re.search(r'\b(?:court|commission|tribunal)\b.{0,50}\b(?:held|holds|ruled|rules|ordered|orders|granted|grants|denied|denies|found|finds)\b',draft,re.I):
            flags.append('issue_converted_to_finding')
    if role=='RULING':
        # Missing explicit outcomes are review triggers. Synonyms may be valid;
        # never treat this lexical check as automatic legal adjudication.
        source_outcomes={m.group().lower() for m in OUTCOME.finditer(source)}
        draft_outcomes={m.group().lower() for m in OUTCOME.finditer(draft)}
        for outcome in sorted(source_outcomes-draft_outcomes):
            flags.append('source_outcome_requires_review:'+outcome)
    # Novel termination is a narrow observed failure, not a general event detector.
    if re.search(r'\bterminat(?:ed|ion)\b',draft,re.I) and not re.search(r'\bterminat(?:ed|ion)\b',source,re.I):
        flags.append('unsupported_termination_event')
    return flags
