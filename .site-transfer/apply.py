import base64, hashlib, json, shutil, subprocess
from pathlib import Path
manifest = json.loads(Path('.site-transfer/manifest.json').read_text())
files = manifest['files']
stale = manifest['stale']

def checked(rel, data):
    if hashlib.sha256(data).hexdigest() != files[rel]['sha256']:
        raise SystemExit('Checksum mismatch: ' + rel)
    return data

output = {}
for rel, m in files.items():
    if m['stage'] is None:
        checked(rel, Path(rel).read_bytes())
    else:
        data = Path(m['stage']).read_bytes()
        if m['binary']:
            data = base64.b64decode(data)
        output[rel] = checked(rel, data)

if Path('CNAME').read_bytes().strip() != b'www.polarisgroup.be' or output.get('CNAME', Path('CNAME').read_bytes()).strip() != b'www.polarisgroup.be':
    raise SystemExit('Unexpected CNAME')
if files.get('.nojekyll') is None:
    raise SystemExit('Missing .nojekyll')

for rel, data in output.items():
    Path(rel).parent.mkdir(parents=True, exist_ok=True)
    Path(rel).write_bytes(data)
for rel in stale:
    if rel in files or rel == 'README.md':
        raise SystemExit('Unsafe removal: ' + rel)
    Path(rel).unlink()
shutil.rmtree('.site-transfer')
Path('.github/workflows/deploy-site-build.yml').unlink()

subprocess.check_call(['git', 'add', '-A'])
tracked = set(subprocess.check_output(['git', 'ls-files', '-z'], text=True).split('\0')) - {''}
expected = set(files) | {'README.md'}
if tracked != expected:
    raise SystemExit('Unexpected file set: ' + repr(tracked ^ expected))
for rel in files:
    checked(rel, Path(rel).read_bytes())
