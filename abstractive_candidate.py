"""Research-only semantic support screening; never imported by the live app.

NLI scores are uncalibrated model outputs, not legal truth probabilities.
Sentence-level claims can contain multiple propositions. Unknown claims fall
back to evidence; complete dispositions and explicit questions stay verbatim.
"""
import re
from collections import Counter
from difflib import SequenceMatcher

ENTAILMENT = .97
REVERSE_ENTAILMENT = .95
CONTRADICTION_MAX = .02


def clean(text):
    return re.sub(r'\s+', ' ', re.sub(r'\[\d+\]', '', text.replace('<n>', ' '))).strip()


def numbers(text):
    # Conservative: written-out numerals cannot silently substitute digits.
    return set(re.findall(r'\d+(?:[,.]\d+)*(?:%)?', clean(text)))


def names(text):
    return set(re.findall(r'\b[A-Z]{2,}\b', text)) - {'THE', 'WHEREFORE', 'SO', 'ORDERED'}


def hard_checks(claim, premise):
    problems=[]
    if numbers(claim)-numbers(premise): problems.append('new_or_changed_numeric_token')
    if names(claim)-names(premise): problems.append('new_acronym_or_outcome_token')
    for marker in ('United States', 'U.S.', 'California', 'New York', 'Supreme Court', 'Court of Appeals', 'Regional Trial Court'):
        if marker.lower() in claim.lower() and marker.lower() not in premise.lower():
            problems.append('new_court_or_location:'+marker)
    source_outcomes=set(re.findall(r'\b(?:granted|denied|dismissed|affirmed|reversed)\b',premise.lower()))
    # A party denying receipt of notice is a factual position, not a court order.
    outcome_text = re.sub(r'\bdenied (?:ever )?receiving (?:any |the )?notice\b','',claim.lower())
    claim_outcomes=set(re.findall(r'\b(?:granted|denied|dismissed|affirmed|reversed)\b',outcome_text))
    if claim_outcomes-source_outcomes: problems.append('unsupported_outcome')
    # Prevent easy claim-to-finding upgrades. NLI must still handle less explicit
    # attribution and actor/object swaps; the challenge set measures that risk.
    if (re.search(r'\b(?:claims?|alleges?|argues?|contends?|asserts?)\b',premise,re.I)
            and not re.search(r'\b(?:claims?|alleges?|argues?|contends?|asserts?)\b',claim,re.I)):
        problems.append('allegation_attribution_removed')
    if not re.search(r'[.!?]["\u201d\u2019)]*$',claim.strip()): problems.append('unfinished_sentence')
    # A changed proper-name spelling is a review trigger, not a spelling fix.
    source_words=set(re.findall(r"[A-Za-z]+",premise.lower()))
    # A question opener is grammatical, not an introduced entity. Leave the
    # remainder intact so a new party, court or place in the question still flags.
    name_text = re.sub(r'(?:^|(?<=[.!?]))(\s*)(?:What|Whether|Did|Does|Could|Can|Was|Were|Should)(?=\s(?:[^.!?]|\.(?=\d))*\?)',
                       r'\1',claim)
    name_text = re.sub(r'(?:^|(?<=[.!?]))(\s*)After(?=\s+(?:a|an|the)\s)',r'\1',name_text)
    name_text = re.sub(r'(?:^|(?<=[.!?]))(\s*)According(?=\s+to\s)',r'\1',name_text)
    # Yes/No answer leads are not party names. Their polarity is checked
    # separately against the exact Issue and source-linked quotations.
    name_text = re.sub(r'(?:^|(?<=[.!?]))(\s*)(?:Yes|No)(?=,\s)',r'\1',name_text)
    capitals=set(re.findall(r'\b[A-Z][a-z]{2,}\b',name_text))
    generic=set('The This That These Those It In On At A An Court Petitioners Respondents Defendant Plaintiff'.split())
    if any(w.lower() not in source_words for w in capitals-generic):
        problems.append('new_capitalized_token_requires_review')
    return problems


def replacement_checks(claim, source):
    problems=[]
    if numbers(source)-numbers(claim): problems.append('source_numeric_detail_omitted')
    a=re.findall(r"\w+",clean(source).lower());b=re.findall(r"\w+",clean(claim).lower())
    matcher=SequenceMatcher(None,a,b)
    # Near-copies with a content-word deletion can be broken generations.
    # Conservative review trigger only; not a general grammaticality detector.
    if matcher.ratio()>=.9:
        removable=set('a an the of to into'.split())
        if any(tag=='delete' and any(w not in removable for w in a[i:j])
               for tag,i,j,_,_ in matcher.get_opcodes()):
            problems.append('near_copy_content_deletion_requires_review')
    return problems


class Verifier:
    def __init__(self, path):
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        self.torch=torch
        torch.set_num_threads(4)
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
        self.model=AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True,use_safetensors=True).eval()
        self.cache={}

    def score(self, premise, claim):
        key=(premise,claim)
        if key in self.cache: return self.cache[key]
        batch=self.tokenizer(premise,claim,return_tensors='pt',truncation=False)
        if batch['input_ids'].shape[1]>512:
            value={'abstain':'pair_exceeds_context_limit','tokens':batch['input_ids'].shape[1]}
        else:
            with self.torch.inference_mode():
                scores=self.model(**batch).logits.softmax(-1)[0].tolist()
            # Explicit mapping from the pinned model's published card.
            value=dict(zip(('contradiction','entailment','neutral'),scores))
        self.cache[key]=value
        return value


def words(text):
    return set(re.findall(r'[a-z]{3,}',text.lower()))-set('the and for that this with from court'.split())


def screen_claim(claim, evidence, verifier):
    windows=[]
    for i,e in enumerate(evidence):
        windows.append([e])
        if i+1<len(evidence) and evidence[i+1]['sentence_id']==e['sentence_id']+1:
            windows.append([e,evidence[i+1]])
    query=words(claim)
    windows.sort(key=lambda group:len(query & words(' '.join(e['text'] for e in group)))/max(1,len(query)),reverse=True)
    attempts=[]
    for group in windows[:4]:
        premise=clean(' '.join(e['text'] for e in group))
        problems=hard_checks(claim,premise)
        forward=verifier.score(premise,claim) if not problems else {}
        supported=(not problems and forward.get('entailment',0)>=ENTAILMENT
                   and forward.get('contradiction',1)<=CONTRADICTION_MAX)
        reverse=verifier.score(claim,premise) if supported else {}
        per_sentence=[verifier.score(claim,clean(e['text'])) for e in group] if supported else []
        replacement_problems=replacement_checks(claim,premise)
        equivalent=(supported and not replacement_problems and reverse.get('entailment',0)>=REVERSE_ENTAILMENT
                    and reverse.get('contradiction',1)<=CONTRADICTION_MAX
                    and all(s.get('entailment',0)>=REVERSE_ENTAILMENT and s.get('contradiction',1)<=CONTRADICTION_MAX for s in per_sentence))
        attempt={'source_sentence_ids':[e['sentence_id'] for e in group], 'source_text':premise,
                 'hard_failures':problems,'nli':forward,'reverse_nli':reverse,
                 'source_sentence_coverage_scores':per_sentence,'replacement_failures':replacement_problems,
                 'provisionally_supported':supported,'eligible_replacement':equivalent}
        attempts.append(attempt)
    eligible=[a for a in attempts if a['eligible_replacement']]
    best=max(eligible or attempts,key=lambda a:a['nli'].get('entailment',0),default=None)
    return {'claim':claim,'attempts':attempts,'best':best,
            'eligible_replacement':bool(eligible),'legal_accuracy_verified':False}


def evaluate_section(raw, section, role, disposition_ids, verifier, capped=False):
    from core import sentences
    evidence=section['evidence']
    claims=[clean(s) for s in sentences(raw.replace('<n>',' ')) if clean(s)]
    audit=[screen_claim(c,evidence,verifier) for c in claims]
    replacements={}; consumed=set()
    for a in audit:
        if capped or role=='ISSUE' or not a['eligible_replacement']: continue
        ids=a['best']['source_sentence_ids']
        # Preserve the complete order and avoid overlapping replacements.
        if set(ids)&(set(disposition_ids)|consumed): continue
        if len(a['claim'].split())>=len(a['best']['source_text'].split()): continue
        replacements[ids[0]]=a['claim'];consumed.update(ids)
    output=[]
    for e in evidence:
        sid=e['sentence_id']
        if sid in replacements: output.append(replacements[sid])
        elif sid not in consumed: output.append(e['text'])
    return {'role':role,'raw_generation':raw,'claims':audit,'replacement_count':len(replacements),
            'candidate_text':' '.join(output) if replacements else section['display_text'],
            'candidate_kind':'hybrid_paraphrase_and_source' if replacements else 'source_fallback',
            'replaced_source_ids':sorted(consumed),'complete_disposition_protected':True,
            'output_cap_reached':capped,'legal_accuracy_verified':False,'review_required':True}
