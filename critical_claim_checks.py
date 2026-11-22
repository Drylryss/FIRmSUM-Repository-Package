"""Conservative mismatch signals; passing never establishes factual accuracy."""
import re

MONEY=re.compile(r'(?:₱|\bPHP\s*|\bP)\s*(\d[\d,]*(?:\.\d+)?)',re.I)
REFERENCES=re.compile(r'\b(?:Article|Section|Republic Act(?:\s+No\.)?|Rule)\s+\d+(?:\([a-z0-9]+\))*',re.I)
RATES=re.compile(r'\b(\d+(?:\.\d+)?)\s*(?:%|percent)\s*(?:each\s+)?(?:per\s+(annum|month|year)|\s*(annually|monthly))',re.I)

MONTHS={name.lower():i for i,name in enumerate(('January','February','March','April','May','June','July','August','September','October','November','December'),1)}
MONTH_PATTERN='(?:'+'|'.join(MONTHS)+')'

def calendar_dates(text):
    """Normalize explicit full dates only; do not guess ambiguous numeric dates."""
    found=set()
    for m in re.finditer(r'\b('+MONTH_PATTERN+r')\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s+(\d{4})\b',text,re.I):
        found.add((int(m[3]),MONTHS[m[1].lower()],int(m[2])))
    for m in re.finditer(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+('+MONTH_PATTERN+r')\s*,?\s+(\d{4})\b',text,re.I):
        found.add((int(m[3]),MONTHS[m[2].lower()],int(m[1])))
    for m in re.finditer(r'\b(\d{4})-(\d{2})-(\d{2})\b',text):
        found.add(tuple(int(v) for v in m.groups()))
    return found

def inspect_claims(source,draft):
    flags=[]
    for year,month,day in sorted(calendar_dates(draft)-calendar_dates(source)):
        flags.append(f'unsupported_calendar_date:{year:04d}-{month:02d}-{day:02d}')
    amounts=lambda t:{m[1].replace(',','') for m in MONEY.finditer(t)}
    for value in sorted(amounts(draft)-amounts(source)):flags.append('unsupported_monetary_value:'+value)
    refs=lambda t:{re.sub(r'\s+',' ',m.group()).lower() for m in REFERENCES.finditer(t)}
    for value in sorted(refs(draft)-refs(source)):flags.append('unsupported_legal_reference:'+value)
    def rates(text):
        return {(float(m[1]),'monthly' if (m[2] or m[3]).lower() in ('month','monthly') else 'annual') for m in RATES.finditer(text)}
    for rate,period in sorted(rates(draft)-rates(source)):
        flags.append('unsupported_rate_and_period:'+str(rate)+':'+period)
    return dict(flags=flags,automatic_acceptance=False,legal_accuracy_verified=False,
        limitation='Lexical mismatch signals only; matching values do not establish correct parties, attribution or relationships.')
