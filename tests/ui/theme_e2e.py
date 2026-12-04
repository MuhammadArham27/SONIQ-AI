"""Actual browser check of the palette showcase. No simulated pass on navigation errors."""
import json,os,pathlib,shutil,socket,subprocess,sys,tempfile,time,httpx
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2];OUT=ROOT/'docs/test-artifacts/themes'
def run():
    OUT.mkdir(parents=True,exist_ok=True);result={'screenshots':[],'errors':[],'fps':{},'axe':'not implemented'}
    with tempfile.TemporaryDirectory() as data:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}';env=os.environ|{'SONIQ_DATA':data,'SONIQ_ADMIN_EMAIL':'','SONIQ_ADMIN_PASSWORD':''};env.pop('DATABASE_URL',None)
        server=subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for i in range(100):
                try:
                    if httpx.get(base+'/api/health',timeout=.5).is_success:break
                except httpx.HTTPError:pass
                time.sleep(.1)
            else:raise RuntimeError('Server startup failed')
            with sync_playwright() as p:
                b=p.chromium.launch(headless=True,executable_path=os.getenv('SONIQ_CHROMIUM') or shutil.which('chromium') or None,args=['--no-sandbox'])
                for w,h in [(390,844),(1440,900)]:
                    for scheme in ('light','dark'):
                        tag=f'{w}x{h}-{scheme}';ctx=b.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion='reduce');ctx.tracing.start(screenshots=True,snapshots=True);page=ctx.new_page()
                        page.on('pageerror',lambda e:result['errors'].append(str(e)));page.on('requestfailed',lambda r:result['errors'].append(f'{r.url}: {r.failure}'));page.on('console',lambda m:result['errors'].append(m.text) if m.type=='error' else None)
                        try:
                            page.goto(base+'/dev/themes',wait_until='networkidle',timeout=10000);page.locator('.theme-demo').first.wait_for(timeout=5000);assert page.locator('.theme-demo').count()==144
                            path=OUT/f'{tag}-guide.png';page.screenshot(path=str(path),full_page=True,animations='disabled');result['screenshots'].append(path.name)
                        except Exception as e:result['errors'].append(str(e));ctx.tracing.stop(path=str(OUT/f'{tag}-failure.zip'));raise
                        else:ctx.tracing.stop()
                        finally:ctx.close()
                b.close()
        except Exception as e:result['errors'].append(str(e))
        finally:server.terminate();server.wait(timeout=10)
    (OUT/'run.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return int(bool(result['errors']))
if __name__=='__main__':sys.exit(run())
