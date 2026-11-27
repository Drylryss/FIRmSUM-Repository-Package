"""Local HTML application. Run: python inference.py"""
import io
import threading
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from typing import Literal
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from core import classifier_path
from grounding import VERSION as GROUNDING_VERSION
from delivery import PRESENTATION_VERSION
import workspace_qwen
app = FastAPI(title='FIRmSUM')
ROOT = Path(__file__).parent
lock = threading.Lock()
engine = None


@app.get('/')
def home():
    return FileResponse(ROOT / 'web' / 'index.html', headers={'Cache-Control': 'no-store'})


@app.get('/samples/{filename}')
def sample_outputs(filename: str):
    allowed = {'index.html'} | {d+'.html' for d in (
        '106063','114950','127206','174012','176697','202989','211972','212038')}
    if filename not in allowed:
        raise HTTPException(status_code=404, detail='Sample page unavailable.')
    path = ROOT / 'outputs' / 'eight_case_dual_outputs' / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail='Sample results have not been generated.')
    return FileResponse(path, headers={'Cache-Control':'no-store'})


@app.get('/api/status')
def status():
    import importlib.util
    import os
    import json
    metadata = Path(classifier_path(), 'training_metadata.json')
    settings = json.loads(metadata.read_text(encoding='utf-8')) if metadata.exists() else {}
    provisional = settings.get('provisional_labels', False)
    approval_path = ROOT/'data/annotation_approval.json'
    approval = json.loads(approval_path.read_text(encoding='utf8')) if approval_path.exists() else {}
    approved = (approval.get('status') == 'attorney_approved_user_reported'
                and approval.get('source_sha256') == settings.get('data_sha256'))
    if approved:
        provisional = False
    return {'classifier_ready': Path(classifier_path(), 'adapter_config.json').exists(),
            'classifier_provisional': provisional,
            'annotation_approval': 'attorney_approved_user_reported' if approved else 'historical_metadata',
            'classifier_weighting': settings.get('class_weighting', 'none'),
            'ml_dependencies_ready': all(importlib.util.find_spec(x) is not None for x in ['torch', 'transformers', 'peft']),
            'loaded': engine is not None,
            'grounding_version': GROUNDING_VERSION,
            'presentation_version': PRESENTATION_VERSION,
            'summary_output_version': workspace_qwen.VERSION,
            'abstractive_model': workspace_qwen.MODEL_NAME,
            'default_sheet_mode': 'hybrid',
            'sheet_modes': ['hybrid', 'automatic', 'prepared'],
            'qwen_files_ready': workspace_qwen.MODEL.is_file() and bool(workspace_qwen.runtime_file()),
            'source_attribution_version': __import__('source_attribution').VERSION,
            'verification_method': 'literal_source_match'}


@app.get('/api/glossary')
def glossary():
    return FileResponse(ROOT / 'data' / 'legal_glossary.json', media_type='application/json')


@app.get('/glossary.js')
def glossary_script():
    return FileResponse(ROOT / 'web' / 'glossary.js', media_type='application/javascript')


def execute(text, case_id, display_markers=()):
    global engine
    with lock:
        if engine is None:
            from pipeline import FIRPipeline
            engine = FIRPipeline(extraction_only=True)
        return engine.run(text, case_id, display_markers)


async def prepare_upload(file, *, sheet_mode='automatic'):
    filename = (file.filename or '').replace('\\', '/').rsplit('/', 1)[-1]
    if Path(filename).suffix.lower() != '.pdf':
        raise HTTPException(422, 'Upload a PDF file only.')
    case_id = Path(filename).stem.strip()[:200] or 'Uploaded case'
    data = await file.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, 'PDF exceeds 10 MB')
    if not data.startswith(b'%PDF-'):
        raise HTTPException(422, 'The uploaded file is not a valid PDF.')
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        pages = [p.extract_text() or '' for p in reader.pages]
        from footnote_display import pdf_markers
        footnote_markers = [marker for page in reader.pages for marker in pdf_markers(page)]
        text = '\n'.join(pages)
    except Exception as exc:
        raise HTTPException(422, 'Cannot read this PDF. Upload a readable, unencrypted PDF.') from exc
    if not text.strip():
        raise HTTPException(422, 'No readable text. Scanned PDFs require OCR before upload.')
    if len(text) > 200000:
        raise HTTPException(413, 'Decision exceeds 200,000 characters')
    from preprocessing import prepare_decision
    from extraction_quality import audit_pages
    from reviewed_source_corrections import apply_reviewed_corrections
    from reviewed_extraction import apply_profile
    if sheet_mode == 'automatic':
        profile_audit = {'applied': False, 'warnings': [], 'reason': 'Disabled in automatic mode.'}
        correction_audit = {'applied': False, 'edits': [], 'warnings': [], 'reason': 'Disabled in automatic mode.'}
    else:
        text, profile_audit = apply_profile(text, data)
        if profile_audit['applied']:
            correction_audit = {'applied': False, 'edits': [], 'warnings': [],
                                'reason': 'Corrections are recorded within the reviewed extraction profile; old offsets were not reused.'}
        else:
            text, correction_audit = apply_reviewed_corrections(text, data)
    prepared = prepare_decision(text)
    prepared['reviewed_extraction'] = profile_audit
    prepared['warnings'].extend(profile_audit['warnings'])
    prepared['reviewed_source_corrections'] = correction_audit
    prepared['warnings'].extend(correction_audit['warnings'])
    if correction_audit['applied']:
        prepared['warnings'].append(str(len(correction_audit['edits']))+' document-specific amount corrections were checked against the printed resolution; original extraction and source references are retained in the audit.')
    prepared['extraction_audit'] = audit_pages(pages, data)
    prepared['warnings'].extend(prepared['extraction_audit']['warnings'])
    prepared['case_id'] = case_id
    prepared['display_footnote_markers'] = footnote_markers
    return prepared


@app.post('/api/prepare')
async def prepare(file: UploadFile = File(...)):
    return await prepare_upload(file)


@app.post('/api/summarize')
async def summarize(file: UploadFile = File(...), sheet_mode: Literal['hybrid', 'automatic', 'prepared'] = Form('hybrid')):
    if sheet_mode in {'hybrid', 'prepared'}:
        from prepared_workspace import matching_pdf, load_case
        data = await file.read(10 * 1024 * 1024 + 1)
        await file.seek(0)
        docket = matching_pdf(data) if len(data) <= 10 * 1024 * 1024 else None
        if docket:
            return load_case(docket)
    if sheet_mode == 'hybrid':
        sheet_mode = 'automatic'
    prepared = await prepare_upload(file, sheet_mode=sheet_mode)
    if not prepared['extraction_audit']['summarization_allowed']:
        raise HTTPException(422, ' '.join(prepared['extraction_audit']['warnings']))
    try:
        result = await run_in_threadpool(execute, prepared['text'], prepared['case_id'], prepared['display_footnote_markers'])
        result['execution_mode'] = sheet_mode
        result['preprocessing'] = prepared
        result.setdefault('warnings', []).extend(prepared['warnings'])
        from delivery import prepare_delivery
        result['delivery'] = prepare_delivery(result)
        from dual_summary import prepare_outputs
        result['summary_outputs'] = prepare_outputs(result)
        await run_in_threadpool(workspace_qwen.attach, result, sheet_mode=sheet_mode)
        return result
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get('/api/prepared/{docket}')
def prepared_case(docket: str):
    from prepared_workspace import load_case
    try:
        return load_case(docket)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc



if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8000)
