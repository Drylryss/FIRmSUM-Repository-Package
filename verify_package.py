"""Check the release checksums and optionally import/smoke-test its resources."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    manifest=json.loads((ROOT/'package_manifest.json').read_text(encoding='utf8'))
    failures=[]
    for row in manifest['files']:
        p=ROOT/row['path']
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:failures.append(row['path'])
    if failures:raise SystemExit('Missing/changed files: '+str(failures))
    print('Verified',len(manifest['files']),'release files.')
    if args.smoke:
        import inference
        from prepared_workspace import CASES,load_case,matching_pdf,RELEASE
        for docket in CASES:
            result=load_case(docket)
            assert matching_pdf((RELEASE/'full_cases'/f'{docket}.pdf').read_bytes())==docket
            assert all(result['summary_outputs']['abstractive']['sections'][role]['display_text'] for role in ('FACT','ISSUE','RULING'))
        print('Application imports and all eight recognized outputs passed. Neural generation was not run.')

if __name__=='__main__':main()
