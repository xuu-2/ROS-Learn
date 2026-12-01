"""Export source + portable evidence, excluding runtime, weights, and .git."""
from pathlib import Path
import zipfile,subprocess,hashlib,json,shutil
r=Path('/home/kiki/ai-unmanned-systems-course').resolve()
temp=r/'submission/cleanup_tmp.py'
if temp.is_file():temp.unlink()
paths=sorted(set(p for p in subprocess.check_output(['git','ls-files','-co','--exclude-standard','-z'],cwd=r).decode().split('\0') if p))
paths=[p for p in paths if (r/p).is_file() and not p.startswith('.git/') and not p.endswith('.pt')]
manifest=[dict(path=p,bytes=(r/p).stat().st_size,sha256=hashlib.sha256((r/p).read_bytes()).hexdigest()) for p in paths if p!='submission/file_manifest.json']
(r/'submission/file_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
if 'submission/file_manifest.json' not in paths:paths.append('submission/file_manifest.json')
dst=Path('/mnt/c/Users/Monkey/Documents/ChatGPT/ros 2')
assert dst.is_dir()
for rel in paths:
    target=dst/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(r/rel,target)
archive=dst.parent/'ros2-labs01-10-2026-12-01.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in paths:z.write(r/p,'ai-unmanned-systems-course/'+p)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert not any('/.venv/' in p or p.endswith('.pt') or '/.git/' in p for p in z.namelist())
    assert 'ai-unmanned-systems-course/README.md' in z.namelist()
print(json.dumps({'files':len(paths),'archive':str(archive),'zip_bytes':archive.stat().st_size,'copied_to':str(dst)},ensure_ascii=False,indent=2))
