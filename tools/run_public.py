import argparse,sys,importlib.util,json,platform,datetime
from submission_common import ROOT,FLAGS,COMMIT,verify

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--models',default='01,02,03,04,05,06'); ap.add_argument('--cpu',type=int); ap.add_argument('--portable',action='store_true'); ap.add_argument('--baseline',action='store_true'); a=ap.parse_args()
    ps=verify(a.portable); allowed=ps.Process().cpu_affinity(); cpu=a.cpu if a.cpu is not None else (2 if 2 in allowed else allowed[0])
    if cpu not in allowed: ap.error('CPU unavailable')
    if any(m not in ('01','02','03','04','05','06') for m in a.models.split(',')): ap.error('Use public model IDs 01-06')
    spec=importlib.util.spec_from_file_location('submission_report',ROOT/'tools'/'report_public.py'); report=importlib.util.module_from_spec(spec); spec.loader.exec_module(report)
    report.VPY=sys.executable; report.code_version=lambda: COMMIT[:12]+' (frozen solver)'
    flags='--reuse --extra sp_r2c80m5a --ls 2 --budget 650000 --deadline 260'.split() if a.baseline else FLAGS
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    before={p.name:p.stat().st_mtime_ns for p in out.glob('report_public_*.csv')}
    sys.argv=[str(ROOT/'tools'/'report_public.py'),'--cpus',str(cpu),'--models',a.models,'--timeout','300','--args='+' '.join(flags)]
    rc=report.main()
    changed=[p for p in out.glob('report_public_*.csv') if before.get(p.name)!=p.stat().st_mtime_ns]
    if len(changed)!=1: raise SystemExit('Expected exactly one new/updated report')
    p=changed[0]
    import importlib.metadata as md,hashlib
    info={'report':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'mode':'baseline' if a.baseline else 'hybrid','portable':a.portable,'models':a.models,'cpu':cpu,'flags':flags,'commit':COMMIT,'returncode':rc,'python':sys.version,'platform':platform.platform(),'packages':{d.metadata['Name']:d.version for d in md.distributions()}}
    p.with_suffix('.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    print('REPORT='+str(p)); return rc
if __name__=='__main__': sys.exit(main())
