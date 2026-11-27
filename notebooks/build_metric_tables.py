"""Build readable HTML tables from the packaged evaluation records."""
from pathlib import Path
import json
import html
import statistics

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/tables'
LABELS = ['FACT', 'ISSUE', 'RULING', 'OTHER']

def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf8'))

def table(title, headers, rows, note=''):
    return '<h2>'+html.escape(title)+'</h2><div class="scroll"><table><thead><tr>'+''.join(
        '<th>'+html.escape(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows
        )+'</tbody></table></div><p class="note">'+html.escape(note)+'</p>'

def page(title, body):
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <style>body{font:16px/1.55 'Segoe UI',sans-serif;color:#191919;max-width:1150px;margin:35px auto;padding:0 22px;background:white}h1,h2{color:#780f2d}h2{margin-top:35px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{border:1px solid #ded4d7;padding:10px;text-align:left}th{background:#f6edef}tbody tr:nth-child(even){background:#fafafa}.note{font-size:14px;color:#444}.scroll{overflow-x:auto}a{color:#780f2d}@media print{body{max-width:none;font-size:10pt}tr{break-inside:avoid}h2{break-after:avoid}thead{display:table-header-group}}</style><title>'''+html.escape(title)+'</title><h1>'+html.escape(title)+'</h1>'+body+'</html>'

def matrix_metrics(cm):
    n=sum(map(sum,cm)); result={}
    for i,label in enumerate(LABELS):
        support=sum(cm[i]); predicted=sum(r[i] for r in cm); tp=cm[i][i]
        precision=tp/predicted if predicted else 0
        recall=tp/support if support else 0
        result[label]={'precision':precision,'recall':recall,'f1-score':2*precision*recall/(precision+recall) if precision+recall else 0,'support':support}
    return result,sum(cm[i][i] for i in range(4))/n,statistics.mean(v['f1-score'] for v in result.values())

def build():
    OUT.mkdir(exist_ok=True)
    rows=read('results/section_metrics.json')
    systems=['FIRmSUM','Qwen-only','LegalPegasus','BART-CNN']
    metrics=['rougeL_f1','bleu','bertscore_f1']
    headers=['Workflow','Sections','ROUGE-L F1','BLEU','BERTScore F1']
    def summary(group):
        return [[w,len(subset)]+[f'{statistics.mean(r[m] for r in subset):.4f}' for m in metrics]
                for w in systems if (subset:=[r for r in group if r['workflow']==w])]
    body='<p>Saved eight-case comparison. FIRmSUM uses revised assisted evaluation outputs; these scores do not describe a fresh automatic v8 run. All workflows use the same reference for each case and section. Scores are on a 0–1 scale.</p>'
    body+=table('Overall comparison across eight cases',headers,summary(rows),'Arithmetic mean of 24 FIR section scores per workflow. BERTScore is archived; ROUGE-L and BLEU were reproduced exactly.')
    for role in ['FACT','ISSUE','RULING']:
        body+=table(role+' section comparison',headers,summary([r for r in rows if r['role']==role]))
    for docket in sorted({r['docket'] for r in rows}):
        body+=table('G.R. No. '+docket+' — mean across three FIR sections',headers,summary([r for r in rows if r['docket']==docket]))
    (OUT/'summary_metrics.html').write_text(page('Computational summary metrics',body),encoding='utf8')
    saved=read('models/legalbert_balanced_v2/validation_report.json')
    packet=read('results/classifier/additional_packet_historical_report.json')
    groups=[('Validation: 112 sentences',saved['classification_report'],saved['confusion_matrix'])]
    for key,title in [('overall','Additional packet: 370 retained units'),('sentence_type_only','Additional packet: 329 sentence-only units')]:
        obj=packet[key];groups.append((title,obj['classification_report'],obj['confusion_matrix_rows_provisional_columns_predicted']))
    body='<p>LegalBERT with LoRA. Existing predictions and unchanged labels; attorney approval was reported by the researcher on 27 November 2026. Historical report fields are retained separately. No new training or classifier inference was performed.</p>'
    overview=[];details=''; audit=[]
    for title,report,cm in groups:
        calculated,acc,macro=matrix_metrics(cm)
        n=sum(map(sum,cm));correct=sum(cm[i][i] for i in range(4))
        assert abs(acc-report['accuracy'])<1e-12
        assert abs(macro-report['macro avg']['f1-score'])<1e-12
        for label in LABELS:
            for key in ['precision','recall','f1-score','support']:
                assert abs(calculated[label][key]-report[label][key])<1e-12
        overview.append([title,f'{correct}/{n}',f'{acc*100:.2f}%',f'{macro:.4f}',f"{report['weighted avg']['f1-score']:.4f}"])
        details+=table(title+' — per-class performance',['Label','Precision','Recall','F1','Support'],
            [[label]+[f'{report[label][k]:.4f}' for k in ['precision','recall','f1-score']]+[int(report[label]['support'])] for label in LABELS],
            'Precision, recall and F1 use a 0–1 scale. Zero-division scores are reported as zero, matching the archived evaluation.')
        details+=table(title+' — confusion matrix',['Reference ↓ / Predicted →']+LABELS+['Total'],
            [[label]+cm[i]+[sum(cm[i])] for i,label in enumerate(LABELS)]+[['Total']+[sum(row[i] for row in cm) for i in range(4)]+[n]],
            'Rows are reference labels; columns are model predictions. Diagonal cells are correct classifications.')
        audit.append({'material':title,'n':n,'correct':correct,'accuracy':acc,'macro_f1':macro,'classification_report_recomputed':calculated,'confusion_matrix':cm})
    body+=table('LegalBERT performance overview',['Evaluation material','Correct / total','Accuracy','Four-label macro F1','Weighted F1'],overview,
        'The 329 sentence-only units are contained within the 370 retained units. They are not an additional independent sample. The 112-sentence validation partition was used for checkpoint selection.')+details
    baseline=read('results/classifier/supplementary_metrics.json')['validation']
    body+=table('Supplementary classifier baselines — 112 validation sentences',['Classifier','Correct / total','Accuracy','Four-label macro F1'],
        [[name,f"{r['correct']}/{r['n']}",f"{100*r['accuracy']:.2f}%",f"{r['macro_f1']:.4f}"] for name,r in baseline.items()],
        'Post-hoc fixed baselines. LegalBERT benefited from validation-based checkpoint selection; this is not an untouched final-test comparison.')
    (OUT/'legalbert_metrics.html').write_text(page('LegalBERT metrics and confusion matrices',body),encoding='utf8')
    (OUT/'legalbert_table_data.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
    (OUT/'index.html').write_text(page('Metric tables','<p><a href="summary_metrics.html">Four-workflow computational tables</a></p><p><a href="legalbert_metrics.html">LegalBERT metrics and confusion matrices</a></p>'),encoding='utf8')
    print('Created summary tables and LegalBERT tables; all three confusion matrices reproduce the recorded classification metrics.')

if __name__=='__main__':
    build()
