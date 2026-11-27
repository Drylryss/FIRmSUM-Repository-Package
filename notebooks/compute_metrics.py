"""Recompute overlap metrics and plot the archived four-workflow comparison."""
from pathlib import Path
import json
import hashlib
import statistics
import argparse

ROOT = Path(__file__).resolve().parents[1]

def run(recompute_bertscore=False):
    from rouge_score import rouge_scorer
    import sacrebleu
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows = json.loads((ROOT/'results/section_metrics.json').read_text(encoding='utf8'))
    assert len(rows) == 96
    assert len({(r['docket'], r['role'], r['workflow']) for r in rows}) == 96
    for r in rows:
        for field in ('prediction', 'reference'):
            assert hashlib.sha256(r[field].encode()).hexdigest() == r[field+'_sha256']
    for d in {r['docket'] for r in rows}:
        for role in ('FACT', 'ISSUE', 'RULING'):
            assert len({r['reference'] for r in rows if r['docket']==d and r['role']==role}) == 1
    scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)
    deltas = {'rougeL_f1': [], 'bleu': []}
    for r in rows:
        values = {'rougeL_f1': scorer.score(r['reference'], r['prediction'])['rougeL'].fmeasure,
                  'bleu': sacrebleu.sentence_bleu(r['prediction'], [r['reference']]).score/100}
        for key, value in values.items():
            deltas[key].append(abs(value-r[key]))
            r[key] = value
    print('Maximum difference from archived scores:', {k:max(v) for k,v in deltas.items()})
    assert all(max(v)<1e-8 for v in deltas.values()), 'Investigate metric settings before reporting.'
    if recompute_bertscore:
        from huggingface_hub import snapshot_download
        from bert_score import BERTScorer
        model = snapshot_download('FacebookAI/roberta-large', revision='722cf37b1afa9454edce342e7895e588b6ff1d59')
        bert = BERTScorer(model_type=model, num_layers=17, lang='en', device='cpu', batch_size=1,
                          idf=False, rescale_with_baseline=False)
        for r in rows:
            _, _, f = bert.score([r['prediction']], [r['reference']])
            r['bertscore_f1'] = float(f[0])
    print('BERTScore:', 'recomputed' if recompute_bertscore else 'archived values; not recomputed')
    systems = ['FIRmSUM', 'Qwen-only', 'LegalPegasus', 'BART-CNN']
    metrics = ['rougeL_f1', 'bleu', 'bertscore_f1']
    overall = [dict(workflow=w, sections=24, **{m:statistics.mean(r[m] for r in rows if r['workflow']==w)
               for m in metrics}) for w in systems]
    per_case = [dict(docket=d, workflow=w, **{m:statistics.mean(r[m] for r in rows
                 if r['workflow']==w and r['docket']==d) for m in metrics})
                for d in sorted({r['docket'] for r in rows}) for w in systems]
    out = ROOT/'results/reproduced'
    out.mkdir(exist_ok=True)
    for name, data in [('overall.json',overall),('per_case.json',per_case)]:
        (out/name).write_text(json.dumps(data,indent=2),encoding='utf8')
    for key, title in zip(metrics, ['ROUGE-L F1','BLEU','BERTScore F1']):
        fig, ax = plt.subplots(figsize=(8,4.8))
        bars = ax.bar(systems,[r[key] for r in overall],color=['#780f2d','#ad657b','#555555','#ababab'])
        ax.bar_label(bars,fmt='%.4f',padding=4)
        ax.set_ylim(0,1); ax.set_ylabel('Mean '+title); ax.set_title(title+' across eight cases')
        ax.spines[['top','right']].set_visible(False)
        fig.tight_layout(); fig.savefig(out/(key+'.png'),dpi=250); plt.close(fig)
    print(json.dumps(overall,indent=2))
    return overall

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--recompute-bertscore', action='store_true')
    run(parser.parse_args().recompute_bertscore)
