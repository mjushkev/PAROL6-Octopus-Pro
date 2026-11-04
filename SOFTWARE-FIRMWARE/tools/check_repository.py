"""Standard-library checks for current documentation and portable source context."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]


def main():
    errors = []
    docs = [ROOT / 'README.md', ROOT / 'AGENTS.md', ROOT / 'CONTRIBUTING.md',
            ROOT / 'SOFTWARE-FIRMWARE/README.md', *sorted((ROOT / 'docs').glob('*.md')),
            ROOT / 'examples/README.md']
    for path in docs:
        for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            if re.match(r'(https?://|mailto:|#)', link):
                continue
            target = (path.parent / unquote(link.split('#')[0].strip('<>'))).resolve()
            if not target.exists():
                errors.append(f'{path.relative_to(ROOT)}: missing {link}')
    profile = ROOT / 'SOFTWARE-FIRMWARE/config/robot.mattj.calibrated.json'
    bundled = ROOT / 'SOFTWARE-FIRMWARE/windows/parol6_api_octopus/parol6/profiles/robot.mattj.calibrated.json'
    if profile.read_bytes() != bundled.read_bytes():
        errors.append('Owner profile copies differ')
    for path in (profile, bundled):
        indexed = subprocess.check_output(['git', 'show', ':' + path.relative_to(ROOT).as_posix()], cwd=ROOT)
        if indexed != path.read_bytes():
            errors.append('Calibration bytes differ in Git index: ' + path.relative_to(ROOT).as_posix())
    state = json.loads((ROOT / 'SOFTWARE-FIRMWARE/RELEASE_MANIFEST.json').read_text())
    if hashlib.sha256(profile.read_bytes()).hexdigest() != state['owner_profile_sha256']:
        errors.append('Profile hash differs from release manifest')
    version = state['current_source']
    for name in ('platformio.ini', 'verify_commander.py', 'make_firmware_bin.py'):
        if version not in (ROOT / 'SOFTWARE-FIRMWARE/firmware/octopus_h723_commander' / name).read_text():
            errors.append(f'{name}: release version mismatch')
    # Index checks work in CI and in a staged cleanup, including ignored files
    # that were accidentally tracked before ignore rules were introduced.
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    forbidden = ('/.pio/', '/__pycache__/', '/.venv/', '/node_modules/',
                 '/.runtime/', '/.pytest_cache/', '/TMCStepper-master/docs/')
    for path in filter(None, tracked):
        if any(part in '/' + path for part in forbidden) or path.endswith(('.pyc', '.bin', '.elf', '.nbc', '.nbi')):
            errors.append('Generated artifact tracked: ' + path)
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Repository consistency passed: {len(docs)} entry documents, profile copies, release versions and source-only index.')


if __name__ == '__main__':
    main()
