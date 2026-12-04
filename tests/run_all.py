"""Unattended runner. Every layer attempted; nonzero exit if a required layer fails."""
import json, os, pathlib, platform, re, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1];DOCS=ROOT/'docs';PY=sys.executable

def run():
    DOCS.mkdir(exist_ok=True);results=[];os.environ.pop('DATABASE_URL',None)
    stages=[('offline',[PY,'-m','pytest','-q','--maxfail=0','-ra','--cov']),('live',[PY,'-m','pytest','-q','-m','live','-ra','-s']),('screenshots',[PY,'tests/ui/screenshot_all.py']),('catalogue_browser',[PY,'tests/ui/catalogue_e2e.py']),('mood_browser',[PY,'tests/ui/mood_e2e.py']),('theme_browser',[PY,'tests/ui/theme_e2e.py'])]
    for name,cmd in stages:
        print('Running',name,flush=True)
        try:
            p=subprocess.run(cmd,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300);output=p.stdout;code=p.returncode
        except subprocess.TimeoutExpired as exc:output=(exc.stdout or b'').decode(errors='replace')+'\nTimed out after 300 seconds';code=124
        (DOCS/f'RUN_{name.upper()}.txt').write_text(output,encoding='utf-8');results.append((name,code,output));print(output,flush=True)
    with tempfile.TemporaryDirectory() as data:
        p=subprocess.run([PY,'-c',"import json; from app import db; from collections import Counter;\nwith db() as c: print(json.dumps(dict(c.execute('SELECT language,count(*) FROM tracks GROUP BY language').fetchall())))"],cwd=ROOT,env=os.environ|{'SONIQ_DATA':data,'SONIQ_ADMIN_EMAIL':'','SONIQ_ADMIN_PASSWORD':''},text=True,capture_output=True)
        counts=p.stdout.strip() if p.returncode==0 else 'Could not enumerate clean seed: '+p.stderr
    report=['# SONIQ AI v2.5 automated test report','',f'Environment: {platform.platform()}, Python {platform.python_version()}. Each API test uses isolated temporary data.','', 'Command: `python -m tests.run_all`','', '## Layer results']
    for name,code,output in results:report.extend(['',f'### {name} — exit {code}','```text',output.strip(),'```'])
    report.extend(['','## Clean bundled catalogue (not live provider counts)', '```json',counts,'```','','See CATALOGUE_AUDIT.md for changes and open implementation gaps. Browser and real-provider verification must not be inferred from offline tests. Offline tests include foreign-key checks after each test and explicit disk cleanup assertions.'])
    report.extend(['','## v2.5 verification scope','SQLite only. New theme tables use SQLAlchemy Core and a scoped Alembic revision; legacy SQLite business logic and PostgreSQL runtime migration remain unfinished. See DATABASE.md, MOOD_THEMES.md, FEATURE_STATUS_V2.md. The separate build-time synthetic transfer and contrast reports are retained in TRANSFER_VERIFICATION.json and MOOD_CONTRAST.json; they are not new measurements from this runner. Browser FPS/screenshot data, if produced, are in test-artifacts/mood/run.json.'])
    (DOCS/'TEST_REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    return int(any(code for _,code,_ in results))
if __name__=='__main__':sys.exit(run())
