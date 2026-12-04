"""Unattended account-access smoke checks against the real local HTTP server."""
import json, os, socket, subprocess, sys, tempfile, time, uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/test-artifacts/account-access'
PW = 'SoniqTest123456'
H = {'X-Soniq-Request': '1'}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='soniq-auth-test-') as data:
        env = {k:v for k,v in os.environ.items() if not k.startswith('SONIQ_') and k != 'DATABASE_URL'}
        env.update(SONIQ_DATA=data, SONIQ_ADMIN_EMAIL='account-admin@example.test', SONIQ_ADMIN_PASSWORD=PW, SONIQ_OLLAMA_MODEL='')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        server = subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port),'--log-level','warning'], cwd=ROOT, env=env)
        try:
            for _ in range(150):
                if server.poll() is not None: raise RuntimeError('Test server exited')
                try:
                    if httpx.get(base+'/api/health', timeout=.5).status_code==200: break
                except httpx.HTTPError: pass
                time.sleep(.2)
            else: raise RuntimeError('Server did not start')
            with sync_playwright() as p:
                launch = {'headless': True}
                if os.getenv('SONIQ_TEST_CHROMIUM'): launch['executable_path']=os.environ['SONIQ_TEST_CHROMIUM']
                else: launch['channel']='chromium'
                browser = p.chromium.launch(**launch)
                for w,h in [(390,844),(1440,900)]:
                    for scheme in ['dark','light']:
                        tag=f'{w}x{h}-{scheme}'
                        print('Testing',tag,flush=True)
                        ctx=browser.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion='reduce')
                        page=ctx.new_page(); page.set_default_timeout(30000)
                        checks=[]
                        def check(name,truth):
                            assert truth,name
                            checks.append(name)
                            print(tag,name,'PASS',flush=True)
                        def screenshot(name):
                            page.screenshot(path=str(OUT/f'{tag}-{name}.png'),animations='disabled')
                        try:
                            page.goto(base+'/')
                            page.locator('#auth[data-sq-auth=preview]').wait_for()
                            for label in ['User login','Create account','Admin login']:
                                check('Visible '+label,page.get_by_role('link',name=label,exact=True).is_visible())
                            screenshot('preview')
                            page.get_by_role('link',name='User login',exact=True).click()
                            page.locator('#auth[data-sq-auth=login]').wait_for()
                            password=page.locator('#password');password.fill(PW)
                            page.locator('#passwordvisibility').click()
                            check('Show password',password.get_attribute('type')=='text')
                            page.locator('#passwordvisibility').click()
                            check('Hide password',password.get_attribute('type')=='password')
                            screenshot('user-login')
                            page.get_by_role('link',name='Create account',exact=True).click()
                            page.locator('#auth[data-sq-auth=signup]').wait_for()
                            email=f'{tag}-{uuid.uuid4().hex[:6]}@example.test'
                            page.locator('#email').fill(email);page.locator('#sq-auth-next').click()
                            page.locator('#password').fill(PW);page.locator('#passwordconfirm').fill(PW)
                            page.locator('#sq-confirm-eye').click()
                            check('Confirmation eye shows password',page.locator('#passwordconfirm').get_attribute('type')=='text')
                            page.locator('#sq-confirm-eye').click()
                            check('Confirmation eye hides password',page.locator('#passwordconfirm').get_attribute('type')=='password')
                            page.locator('.sq-step-back').click();check('Signup back retains email',page.locator('#email').input_value()==email)
                            page.locator('#sq-auth-next').click();check('Signup retains password',page.locator('#password').input_value()==PW)
                            screenshot('signup-password')
                            page.locator('#sq-auth-next').click();page.locator('#name').fill('Test Listener');page.locator('#sq-auth-next').click();page.locator('#register').click()
                            page.locator('#shell').wait_for(state='visible');page.wait_for_function('document.querySelectorAll("#nav button").length===5')
                            check('Signup and grouped listener shell',ctx.request.get(base+'/api/me').json()['role']=='user')
                            check('Listener cannot access admin',ctx.request.get(base+'/admin').status==403)
                            screenshot('listener-home')
                            ctx.request.post(base+'/api/logout',headers=H)
                            page.goto(base+'/app#login');page.locator('#auth[data-sq-auth=login]').wait_for();page.locator('#email').fill(email);page.locator('#password').fill('WrongPassword123456');page.locator('#authform button[type=submit]').click()
                            page.wait_for_function('document.querySelector("#autherror").textContent.length>0');check('Wrong password rejected','Incorrect' in page.locator('#autherror').inner_text())
                            page.locator('#password').fill(PW);page.locator('#authform button[type=submit]').click();page.locator('#shell').wait_for(state='visible');page.wait_for_function('document.querySelectorAll("#nav button").length===5');check('Returning listener login',ctx.request.get(base+'/api/me').ok)
                            page.reload();page.wait_for_function('document.querySelectorAll("#nav .sq-nav-text").length===5');check('Listener navigation after reload',page.locator('#shell').is_visible())
                            ctx.close()
                            ctx=browser.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion='reduce');page=ctx.new_page();page.set_default_timeout(30000)
                            page.goto(base+'/');page.get_by_role('link',name='Admin login',exact=True).click();page.wait_for_url('**/admin/login')
                            page.locator('input[name=email]').fill('account-admin@example.test');password=page.locator('input[name=password]');password.fill(PW)
                            page.locator('#sq-admin-passwordvisibility').click();check('Administrator show password',password.get_attribute('type')=='text')
                            page.locator('#sq-admin-passwordvisibility').click();check('Administrator hide password',password.get_attribute('type')=='password')
                            check('Eye did not submit login',page.url.endswith('/admin/login'))
                            screenshot('admin-login');page.get_by_role('button',name='Log in as administrator').click();page.wait_for_url('**/admin');page.wait_for_function('document.querySelectorAll("#menu [data-sq-admin]").length===6')
                            check('Administrator session',ctx.request.get(base+'/api/portal/admin/session').ok)
                            page.locator('#sq-admin-overview .sq-health-strip').wait_for();check('Overview includes actual database health',page.locator('#sq-admin-overview .sq-health-strip').is_visible());screenshot('admin-overview')
                            results.append({'configuration':tag,'status':'PASS','checks':checks})
                        except Exception as error:
                            results.append({'configuration':tag,'status':'FAIL','checks':checks,'error':str(error)})
                            print(tag,'FAIL',error,flush=True)
                            try:screenshot('failure')
                            except Exception:pass
                        finally:ctx.close()
                browser.close()
        finally:
            server.terminate()
            try:server.wait(timeout=15)
            except subprocess.TimeoutExpired:server.kill();server.wait()
    report={'results':results,'passed':sum(r['status']=='PASS' for r in results),'expected':4}
    (OUT/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2));return int(report['passed']!=4)

if __name__=='__main__':sys.exit(main())
