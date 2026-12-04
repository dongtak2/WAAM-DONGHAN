"""Submission adapter: original scenario/output CLI, frozen BAHS flags. No solver edits."""
import argparse,csv,json,os,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from submission_common import ROOT,FLAGS,verify

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--scenario',required=True,type=Path); ap.add_argument('--output',required=True,type=Path); ap.add_argument('--cpu',type=int); ap.add_argument('--portable',action='store_true'); ap.add_argument('--no-check',action='store_true'); ap.add_argument('--no-grade',action='store_true'); a=ap.parse_args()
    ps=verify(a.portable); job=a.scenario.resolve(); out=a.output.resolve(); me=ps.Process(); allowed=me.cpu_affinity(); cpu=a.cpu if a.cpu is not None else (2 if 2 in allowed else allowed[0])
    if cpu not in allowed: ap.error('CPU unavailable')
    if not all((job/f).is_file() for f in ('target.stl','config.yaml')): ap.error('scenario requires target.stl and config.yaml')
    if out.exists() or out.is_relative_to(job): ap.error('Use a new output directory outside scenario')
    out.parent.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    try:
        me.cpu_affinity([cpu]); r=subprocess.run([sys.executable,str(ROOT/'src'/'solve.py'),str(job),str(out),*FLAGS],cwd=ROOT/'src',env=dict(os.environ,PYTHON_CPU_COUNT='1'),timeout=300)
    except subprocess.TimeoutExpired:
        print('TIMEOUT: do not submit partial files',file=sys.stderr); return 124
    finally: me.cpu_affinity(allowed)
    elapsed=time.perf_counter()-start; print(f'Generation time: {elapsed:.3f}s')
    if r.returncode or elapsed>300: return r.returncode or 124
    with (out/'trajectory.csv').open(encoding='utf-8-sig',newline='') as f:
        if next(csv.reader(f),[])!=['robot_id','time_s','x_mm','y_mm','z_mm','mode']: raise SystemExit('Invalid trajectory header')
    if not a.no_check:
        rc=subprocess.run([sys.executable,'-m','waam_validator.cli','check',str(out)],cwd=ROOT/'WAAM_Validator').returncode
        if rc: return rc
    if not a.no_grade:
        r=subprocess.run([sys.executable,'-m','waam_validator.cli','run',str(out),'--output',str(out.parent/(out.name+'_grade')),'--json'],cwd=ROOT/'WAAM_Validator',capture_output=True,text=True,encoding='utf-8',errors='replace')
        print(r.stdout or r.stderr)
        try: ok=json.loads(r.stdout)['status']=='PASS'
        except (ValueError,KeyError): ok=False
        if not ok: return 3
    return 0
if __name__=='__main__': sys.exit(main())
