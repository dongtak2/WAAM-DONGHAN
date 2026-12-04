import argparse,csv,json,hashlib,sys,zipfile,math
from submission_common import ROOT,COMMIT,verify

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--report',required=True); ap.add_argument('--include-validator',action='store_true',help='Only with redistribution permission'); a=ap.parse_args(); verify()
    from pathlib import Path
    p=Path(a.report).resolve(); out=ROOT/'results'
    if p.parent!=out or not p.name.startswith('report_public_'): ap.error('Use new report from tools/run_public.py')
    info=json.loads(p.with_suffix('.json').read_text(encoding='utf-8'))
    if info['mode']!='hybrid' or info['portable'] or info['commit']!=COMMIT or info['returncode']!=0 or info['sha256']!=hashlib.sha256(p.read_bytes()).hexdigest(): ap.error('Not a successful strict hybrid reproduction report')
    targets={'01':913.410,'02':1386.926,'03':1288.043,'04':27295.320,'05':75706.803,'06':5315.275}
    with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)!=6 or set(r['model'] for r in rows)!=set(targets): ap.error('Expected six public models')
    for r in rows:
        if r['status']!='PASS' or int(r['collisions'])!=0 or not 0<float(r['gen_s'])<=300 or not .98<=float(r['iou'])<=1 or not 0<float(r['makespan_s'])<=targets[r['model']]+.002: ap.error('Reproduction target not met: '+r['model'])
    archive=ROOT.parent/(ROOT.name+'.zip'); manifest=json.loads((ROOT/'docs'/'SHA256.json').read_text(encoding='utf-8'))
    files=list(manifest)+['docs/SHA256.json']
    if a.include_validator:
        files += ['WAAM_Validator/'+x for x in json.loads((ROOT/'docs'/'VALIDATOR_SHA256.json').read_text(encoding='utf-8'))]
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for rel in files: z.write(ROOT/rel,ROOT.name+'/'+rel)
        z.write(p,ROOT.name+'/results/submission_recheck.csv'); z.write(p.with_suffix('.json'),ROOT.name+'/results/submission_recheck.json')
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None: raise RuntimeError('ZIP integrity check failed')
    print('SUBMISSION_ZIP='+str(archive))
if __name__=='__main__': main()
