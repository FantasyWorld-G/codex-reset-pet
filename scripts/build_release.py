"""Build a release from an explicit allowlist, excluding runtime/user data."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib
import json
from check_release import check_release

check_release()

ROOT = Path(__file__).resolve().parents[1]
version = json.loads((ROOT/'plugins/reset-reminder/.codex-plugin/plugin.json').read_text('utf-8'))['version']
from verify_bundle import verify_bundle
verify_bundle()
files = [ROOT/name for name in ('README.md','README.en.md','CHANGELOG.md','requirements.txt','install.ps1','update.ps1','start.ps1',
                               'install.cmd','codex-pet.cmd','codex-pet.ps1',
                               '.agents/plugins/marketplace.json')]
for directory in ('docs','plugins','scripts'):
    files.extend(p for p in (ROOT/directory).rglob('*') if p.is_file() and
                 '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')
                 and p.name != 'TiboReader.exe')
files = sorted(set(files))
for path in files:
    if {'tibo-browser-profile', 'tibo-webview'}.intersection(path.parts):
        raise ValueError('Browser profiles must never be bundled')
    if 'voice-amitaro' in path.parts:
        raise ValueError('Personal licensed voice packs must not be bundled automatically')
    if path.name in {'usage.json','desktop-usage.json','tibo-forecast.json','tibo-updates.json','browser-post.json','auto-redeem.json','auto-redeem-state.json','state.json','auth.json','desktop-runtime.json','desktop-settings.json'} or path.suffix in {'.log','.tmp','.lock'}:
        raise ValueError(f'Runtime data cannot be published: {path.name}')
destination = ROOT/'dist'
destination.mkdir(exist_ok=True)
archive = destination/f'codex-reset-pet-v{version}.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as output:
    for path in files:
        output.write(path,Path('codex-reset-pet')/path.relative_to(ROOT))
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
(destination/'SHA256SUMS.txt').write_text(f'{checksum}  {archive.name}\n','ascii')
print(f'Built {archive.name}: {len(files)} files, SHA256 {checksum}')
