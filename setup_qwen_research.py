"""Download a pinned standalone runtime and model; no existing env changes."""
import hashlib,json,zipfile
from pathlib import Path
import requests
BASE=Path('.cache/qwen_research')
REV='a06e946bb6b655725eafa393f4a9745d460374c9'
NAME='Qwen3-4B-Instruct-2507-Q4_K_M.gguf'

def download(url,path):
    if path.exists():return
    if path.suffix=='.gguf':
        import re
        part=path.with_suffix('.gguf.part')
        offset=part.stat().st_size if part.exists() else 0
        total=None
        with part.open('ab') as f:
            while total is None or offset<total:
                end=offset+16*1024*1024-1
                # Distinct query avoids intermediaries reusing a smaller cached range.
                with requests.get(url+f'?range_start={offset}',headers={'Range':f'bytes={offset}-{end}'},timeout=90) as r:
                    r.raise_for_status()
                    match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',r.headers.get('Content-Range',''))
                    assert r.status_code==206 and match and int(match[1])==offset
                    total=int(match[3]);data=r.content
                    assert len(data)==int(match[2])-offset+1
                    f.write(data);f.flush();offset+=len(data)
                    print('Downloaded MB',offset//1048576,'of',total//1048576,flush=True)
        part.replace(path)
        return
    with requests.get(url,stream=True,timeout=90) as r:
        r.raise_for_status()
        with path.with_suffix(path.suffix+'.part').open('wb') as f:
            for chunk in r.iter_content(1024*1024):f.write(chunk)
    path.with_suffix(path.suffix+'.part').replace(path)

if __name__=='__main__':
    BASE.mkdir(parents=True,exist_ok=True)
    asset='https://github.com/ggml-org/llama.cpp/releases/download/b12063/llama-b12063-bin-win-cpu-x64.zip'
    download(asset,BASE/'runtime.zip')
    with zipfile.ZipFile(BASE/'runtime.zip') as z:
        root=(BASE/'runtime').resolve()
        assert all((root/name).resolve().is_relative_to(root) for name in z.namelist())
        z.extractall(root)
    print('Runtime downloaded',flush=True)
    url=f'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/{REV}/{NAME}'
    download(url,BASE/NAME)
    digest=hashlib.file_digest((BASE/NAME).open('rb'),'sha256').hexdigest()
    assert digest=='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597', 'Published model hash mismatch'
    (BASE/'manifest.json').write_text(json.dumps(dict(runtime_url=asset,model_url=url,revision=REV,model_sha256=digest,
        model='Qwen/Qwen3-4B-Instruct-2507',quantization='Unsloth Q4_K_M',deployed=False),indent=2))
    print('Model ready',digest,flush=True)
