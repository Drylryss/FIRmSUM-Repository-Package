"""Independent experimental rewriting. Evidence checks are not semantic proof."""
import hashlib
from dual_summary import prepare_outputs
from abstractive_candidate import hard_checks

MODEL = 'google/flan-t5-base'

def evidence_packets(result):
    outputs = prepare_outputs(result)
    packets = {}
    for role, section in outputs['extractive']['sections'].items():
        evidence = section.get('evidence', [])
        packets[role] = dict(role=role, case_id=result.get('case_id'),
            source_sha256=outputs['source_sha256'],
            available=section['status'] != 'withheld' and bool(evidence),
            evidence=evidence, status='source_selected_not_semantically_certified',
            selection_audit=section.get('selection_audit'),
            problems=section.get('problems', []))
    return packets

def prompt(role, evidence):
    task = ('Write the legal question, not its answer.' if role == 'ISSUE' else
            'Preserve the deciding court, outcome and qualifications.' if role == 'RULING' else
            'Preserve the transaction, parties and events. Attribute allegations.')
    return ('Rewrite the following Philippine case '+role+' evidence in one short paragraph. '
            'Use only the evidence. Do not invent facts, dates, courts or amounts. '+task+
            '\nEvidence:\n'+evidence+'\nSummary:')

def screen(text, packet, used_evidence, capped=False):
    lookup = {e['sentence_id']:e['text'] for e in packet['evidence']}
    if not used_evidence or any(lookup.get(e['sentence_id']) != e['text'] for e in used_evidence):
        raise ValueError('Evidence is missing or altered')
    source = ' '.join(e['text'] for e in used_evidence)
    problems = hard_checks(text, source) if text.strip() else ['empty_generation']
    if capped: problems.append('generation_limit_reached')
    return dict(text=text, evidence=used_evidence, screening_flags=problems,
                status='rejected_by_screen' if problems else 'requires_semantic_review',
                automatic_acceptance=False, legal_accuracy_verified=False,
                source_sha256=packet['source_sha256'],
                evidence_sha256=hashlib.sha256(source.encode()).hexdigest())

class ControlledRewriter:
    def __init__(self, allow_download=False):
        import core
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        self.torch=torch
        torch.set_num_threads(4)
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL, local_files_only=not allow_download)
        self.model=AutoModelForSeq2SeqLM.from_pretrained(MODEL, local_files_only=not allow_download,
                                                       use_safetensors=True).eval()

    def rewrite(self, packet):
        if not packet['available']:
            return dict(status='withheld', drafts=[], model=MODEL, problems=packet['problems'])
        # Whole-sentence chunks: no silent truncation or context-free word splitting.
        groups=[]; current=[]
        for e in packet['evidence']:
            candidate=current+[e]
            n=len(self.tokenizer(prompt(packet['role'],' '.join(x['text'] for x in candidate)))['input_ids'])
            if n>512:
                if current: groups.append(current);current=[]
                if len(self.tokenizer(prompt(packet['role'],e['text']))['input_ids'])>512:
                    return dict(status='withheld',drafts=[],model=MODEL,problems=['A source sentence exceeds the model input limit.'])
            current.append(e)
        if current:groups.append(current)
        drafts=[]
        for group in groups:
            batch=self.tokenizer(prompt(packet['role'],' '.join(e['text'] for e in group)),return_tensors='pt',truncation=False)
            with self.torch.inference_mode():
                ids=self.model.generate(**batch,num_beams=4,do_sample=False,max_new_tokens=160)
            text=self.tokenizer.decode(ids[0],skip_special_tokens=True)
            drafts.append(screen(text,packet,group,ids.shape[-1]-1>=160))
        return dict(status='experimental_review_required',model=MODEL,drafts=drafts,
                    chunk_count=len(groups),automatically_merged=False,
                    notice='Separate source-bound drafts; not a certified final summary. Review attribution and missing cross-passage context.')
