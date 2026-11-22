"""Explicit corpus context and unsupported-jurisdiction screens; research only."""
import re
from rewriting_role_checks import screen_role

FOREIGN_TERMS=('U.S.','United States','New York','California','Massachusetts','Florida',
               'Second Circuit','Southern District','Eastern District','District of Columbia')

def model_input(role,source):
    if role not in ('FACT','ISSUE','RULING'):raise ValueError('Unknown FIR role')
    # Corpus metadata, not an invented quotation or a new fact about the dispute.
    return 'Philippine Supreme Court decision.\n'+role+': '+source

def review(role,source,draft):
    flags=screen_role(role,source,draft)
    for term in FOREIGN_TERMS:
        if re.search(re.escape(term),draft,re.I) and not re.search(re.escape(term),source,re.I):
            flags.append('unsupported_foreign_context:'+term)
    return dict(flags=flags,automatic_acceptance=False,legal_accuracy_verified=False,
                note='Foreign references actually present in the source are not automatically removed; attribution still requires review.')
