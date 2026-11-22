"""Separate extractive delivery from unverified abstraction; never relabel fallback."""
import hashlib
from footnote_display import display_sentences

ROLES=('FACT','ISSUE','RULING')
def prepare_outputs(result):
    delivery=result.get('delivery',{})
    rows=result.get('sentences',[])
    lookup={r['id']:r['text'] for r in rows}
    actual=hashlib.sha256(' '.join(r['text'] for r in rows).encode('utf8')).hexdigest()
    integrity=bool(rows) and len(lookup)==len(rows) and actual==delivery.get('source_sha256')==result.get('verification',{}).get('source_sha256')
    markers=result.get('preprocessing',{}).get('display_footnote_markers',[])
    display=display_sentences(rows,markers)
    extracts={};abstracts={}
    for role in ROLES:
        section=delivery.get('sections',{}).get(role,{})
        evidence=section.get('evidence',[])
        problems=[]
        if not integrity:problems.append('Source integrity could not be confirmed.')
        if section.get('status')=='withheld' or not section:problems.extend(section.get('problems') or ['Source section was withheld.'])
        if section.get('status')=='source_supported_synthesis':problems.append('This Issue was synthesized; no extractive Issue paragraph has passed the source-selection checks.')
        if not evidence:problems.append('No selected source evidence is available.')
        if any(lookup.get(e.get('sentence_id'))!=e.get('text') for e in evidence):problems.append('Evidence differs from the source.')
        extracts[role]=dict(status='withheld' if problems else 'source_excerpts',
            display_text='' if problems else ' '.join(display[e['sentence_id']] for e in evidence),
            evidence=[] if problems else evidence,problems=problems,
            selection_audit=section.get('selection_audit'),legal_accuracy_verified=False,
            notice='Selected original wording, with display-only cleanup. Context and completeness require review.')
        check=result.get('verification',{}).get('blocks',{}).get(role,{})
        protected=result.get('generation_audit',{}).get(role,{}).get('policy')=='protected_source_ruling'
        reasons=['No claim-level verified abstractive paragraph is available.']
        if protected:reasons=['Ruling rewriting is currently disabled to protect the court outcome.']
        elif check.get('generation_accepted'):reasons=['The generation matches source wording; this is extractive, not verified abstraction.']
        elif not result.get('generated_blocks',{}).get(role):reasons=['No model-generated abstractive paragraph is available for this result.']
        # No semantic acceptance mechanism has been validated. Neither lexical
        # screens nor AI-authored source profiles authorize automatic abstraction.
        abstracts[role]=dict(status='withheld',display_text='',evidence=[],problems=reasons,
            extractive_alternative_available=not problems,legal_accuracy_verified=False,
            verification_reasons=check.get('reasons',[]),automatic_acceptance=False)
    from extractive_context_release import apply, VERSION
    output = dict(version=VERSION,case_id=result.get('case_id'),source_sha256=actual,
        extractive=dict(kind='extractive',producer='LegalBERT classification plus source-selection and review rules; not LegalPegasus rewriting',notice='Source-selected draft; not expert-validated.',sections=extracts),
        abstractive=dict(kind='abstractive',producer='Separate rewriting branch; LegalPegasus baseline. Alternative models are research-only until evaluated.',notice='Only verified rewrites belong here. Unverified generation is available separately in model diagnostics.',sections=abstracts),
        warnings=delivery.get('warnings',[]),legal_accuracy_verified=False)
    if result.get('execution_mode') == 'automatic':
        # Reuse explicit source questions recovered for automatic generation.
        # This is verbatim evidence selection, not a change to LegalBERT labels.
        if integrity and extracts['ISSUE']['status'] == 'withheld':
            from automatic_issue_evidence import recover_issue_evidence
            recovered = recover_issue_evidence(rows, {'role':'ISSUE','evidence':[],
                'available':False,'problems':extracts['ISSUE']['problems']}, allow_petition_grounds=False)
            evidence = recovered['evidence']
            if evidence and all(lookup.get(e['sentence_id']) == e['text'] for e in evidence):
                extracts['ISSUE'].update(status='source_excerpts',
                    display_text=' '.join(display[e['sentence_id']] for e in evidence),
                    evidence=evidence,problems=[],selection_audit=recovered.get('issue_recovery'))
        output['case_specific_selection_enabled'] = False
        return output
    return apply(result, output, display, integrity)
