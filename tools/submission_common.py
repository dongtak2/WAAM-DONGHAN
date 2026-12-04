from pathlib import Path
import importlib.metadata as md
import hashlib,json,os,re,sys
ROOT=Path(__file__).resolve().parents[1]
FLAGS="--reuse --ls 0 --hybrid --hybrid-reserve --budget 650000 --deadline 260".split()
META=json.loads((ROOT/'docs'/'environment.json').read_text(encoding='utf-8'))
COMMIT=(ROOT/'docs'/'SOURCE_COMMIT.txt').read_text(encoding='utf-8').strip()
def key(s): return re.sub(r'[-_.]+','-',s).lower()
def verify(portable=False):
    import waam_validator,psutil
    v=ROOT/'WAAM_Validator'
    if not Path(waam_validator.__file__).resolve().is_relative_to(v.resolve()):
        raise SystemExit('Validator import must point to this local WAAM_Validator tree')
    if md.version('waam-validator')!='1.0.2': raise SystemExit('Validator must be 1.0.2')
    if not portable:
        expected=v/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        if os.path.normcase(os.path.abspath(sys.executable))!=os.path.normcase(os.path.abspath(expected)):
            raise SystemExit('Use the local submission venv')
        if list(sys.version_info[:3])!=META['python']: raise SystemExit('Python version mismatch')
        installed={key(d.metadata['Name']):d.version for d in md.distributions()}
        wanted={k:x['version'] for k,x in META['packages'].items()}
        diffs=[f'{k}: {installed.get(k)} != {x}' for k,x in wanted.items() if installed.get(k)!=x]
        if diffs: raise SystemExit('Dependency mismatch: '+'; '.join(diffs))
    else:
        print('PORTABLE ENVIRONMENT: not a same-environment reproduction; record actual versions.')
    for rel,expected in json.loads((ROOT/'docs'/'SHA256.json').read_text(encoding='utf-8')).items():
        p=ROOT/rel
        if not p.is_file(): raise SystemExit('Missing file: '+rel)
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
        if h.hexdigest()!=expected: raise SystemExit('File changed: '+rel)
    # Validator source and public inputs: normalize text line endings only for portable checkout.
    for rel,expected in json.loads((ROOT/'docs'/'VALIDATOR_SHA256.json').read_text(encoding='utf-8')).items():
        p=v/rel
        if not p.is_file(): raise SystemExit('Missing Validator file: '+rel)
        b=p.read_bytes()
        if p.suffix.lower() in {'.py','.yaml','.yml','.toml','.txt','.lock','.md','.json','.cfg','.ini'}: b=b.replace(b'\r\n',b'\n')
        if hashlib.sha256(b).hexdigest()!=expected: raise SystemExit('Validator file changed: '+rel)
    b=psutil.sensors_battery()
    if b is not None and not b.power_plugged: raise SystemExit('Connect AC power before testing')
    return psutil
