"""Narrow source-to-claim regressions, not a semantic accuracy certificate."""
import re

def claim_source_flags(sheet):
    flags=[]
    for claim in sheet['claims']:
        source=' '.join(s['quote'] for s in claim['support']).lower()
        statement=claim['statement'].lower()
        if ('pre-trial' in source and 'reset' in source
                and re.search(r'\breset (?:the )?issue\b',statement)):
            flags.append('pretrial_rescheduling_changed_to_issue_reset')
        if (re.search(r'\b(?:petitioners?|respondents?)\s+(?:aver|argue|assert|contend)s?\s+(?:that)?\s*:',source)
                and not re.search(r'\b(?:aver|argu|assert|contend|alleg|maintain|submit|claim)\w*\b',statement)):
            flags.append('enumerated_party_argument_attribution_missing')
        if ('interest' in statement and '%' in statement
                and re.search(r'\b(?:purchaser agrees|pre-need purchase agreement|under the contract)\b',source)
                and not re.search(r'\b(?:court|judgment)\b.{0,60}\b(?:order|render)',source)
                and not re.search(r'\b(?:contract|agreement|agreed|stipulat)\w*\b',statement)):
            flags.append('contract_interest_not_identified_as_contractual')

        if (re.search(r'\bplus\s+(?:the\s+)?(?:corresponding\s+)?surcharge\b',source)
                and re.search(r'\b(?:including|inclusive of)\b.{0,80}\bsurcharge\b',statement)):
            flags.append('additional_surcharge_changed_to_included_amount')
        # A named lot type/identifier is not a count of separate lots.
        for number in re.findall(r'\b(\d+)\s*-\s*lot\b',source):
            if re.search(r'\b'+re.escape(number)+r'\s+lots\b',statement):
                flags.append('lot_identifier_changed_to_quantity')
        # Preserve narrow exclusion in 'against A, not against B, and C'.
        # Do not let a paraphrase extend that exclusion to C.
        for actor in re.findall(r'\bnot against\s+[^,.;]+,\s+and\s+([^,.;]+?)\s+in\b',source):
            if re.search(r'\bnot\s+(?:against\s+)?[^;]{0,240}\bor\s+'+re.escape(actor.strip())+r'\b',statement):
                flags.append('party_exclusion_scope_changed')
        if (re.search(r'\b(?:prayed|praying)\b',source)
                and (re.search(r'\b(?:the\s+)?court\s+(?:ordered|awarded|granted)\b',statement)
                     or re.match(r'^\s*(?:ordered|awarded|granted)\b',statement))
                and not re.search(r'\b(?:the\s+)?court\s+(?:ordered|awarded|granted)\b',source)):
            flags.append('pleading_request_changed_to_court_order')
        if ('judgment on the pleadings' in source and 'dismiss' not in source
                and re.search(r'\bdismiss\w*\s+(?:the\s+)?(?:case|complaint|action)\b',statement)):
            flags.append('judgment_on_pleadings_changed_to_dismissal')
        if (re.sub(r'[^a-z]','',source)=='soordered'
                and re.search(r'\b(?:finalized|finality|final and executory)\b',statement)):
            flags.append('so_ordered_expanded_into_finality')
        elif re.sub(r'[^a-z]','',source)=='soordered' and 'so ordered' not in statement:
            flags.append('boilerplate_expanded_into_substantive_claim')
        if (re.search(r'\bcannot (?:cite|invoke|rely on)\b', source)
                and re.search(r'\b(?:fail\w*|failure) to (?:cite|invoke|rely on)\b', statement)):
            flags.append('legal_unavailability_changed_to_failure_to_cite')
        if 'monthly' in source and re.search(r'\d', statement) and not re.search(r'\b(?:monthly|per month|a month|each month)\b', statement):
            flags.append('monthly_payment_unit_omitted')
    return list(dict.fromkeys(flags))
