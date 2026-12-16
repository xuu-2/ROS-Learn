"""Download pinned public Qwen weights; verify the LFS SHA256 and keep weights out of Git."""
from pathlib import Path
import argparse,json,urllib.request,subprocess,hashlib,time,sys
ap=argparse.ArgumentParser();ap.add_argument('--model-dir',required=True);a=ap.parse_args();out=Path(a.model_dir);out.mkdir(parents=True,exist_ok=True)
repo='Qwen/Qwen2.5-0.5B-Instruct';rev='7ae557604adf67be50417f59c2c2f167def9a775'
names=['config.json','generation_config.json','merges.txt','tokenizer.json','tokenizer_config.json','vocab.json','LICENSE','model.safetensors']
tree=json.load(urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/tree/{rev}',timeout=30))
metadata={v['path']:v for v in tree};manifest=[]
for name in names:
    p=out/name;expected=metadata[name]['size'];url=f'https://huggingface.co/{repo}/resolve/{rev}/{name}?download=true'
    if not p.exists() or p.stat().st_size!=expected:
        print('Downloading',name,expected,flush=True)
        subprocess.run(['curl.exe' if sys.platform=='win32' else 'curl']+(['--proxy',urllib.request.getproxies().get('https') or urllib.request.getproxies().get('http')] if sys.platform=='win32' and (urllib.request.getproxies().get('https') or urllib.request.getproxies().get('http')) else [])+['-L','--fail','--retry','3','--retry-all-errors','--connect-timeout','20','--max-time','1800',url,'-o',str(p)],check=True)
    sha=hashlib.sha256(p.read_bytes()).hexdigest();lfs=metadata[name].get('lfs',{});target=lfs.get('oid') or lfs.get('sha256')
    if target and sha!=target:raise RuntimeError('SHA256 mismatch: '+name)
    manifest.append({'file':name,'size':p.stat().st_size,'sha256':sha,'expected_lfs_sha256':target,'source':url})
(out/'download_manifest.json').write_text(json.dumps({'repo':repo,'revision':rev,'files':manifest},indent=2))
print('Verified model ready',flush=True)
