"""Download pinned external inference dependencies into the project cache."""
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')

if __name__=='__main__':
    from huggingface_hub import snapshot_download
    snapshot_download('nlpaueb/legal-bert-base-uncased',revision='15b570cbf88259610b082a167dacc190124f60f6')
    subprocess.run([sys.executable,str(ROOT/'setup_qwen_research.py')],cwd=ROOT,check=True)
    print('Pinned inference models are available. No retraining is required.')
