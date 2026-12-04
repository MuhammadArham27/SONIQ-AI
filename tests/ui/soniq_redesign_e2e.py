"""Unattended redesign browser matrix. Uses temporary data, never the personal library."""
import json, os, pathlib, socket, subprocess, sys, tempfile, time, uuid
import httpx
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]; OUT=ROOT/'docs/test-artifacts/redesign'; OUT.mkdir(parents=True,exist_ok=True)
SIZES=[(360,800),(390,844),(768,1024),(1024,768),(1440,900),(1920,1080)]
H={'X-Soniq-Request':'1'}; PW='DesignTest12345'; checks=[]; issues=[]; shots=[]

def check(tag, label, truth):
    checks.append({'case':tag,'check':label,'passed':bool(truth)})
    if not truth:issues.append(f'{tag}: {label}')

def wait_state(page,name):
    page.wait_for_function('(name)=>document.querySelector("#content")?.dataset.sqPage===name',arg=name,timeout=30000)
    page.wait_for_timeout(180)

def scan(page,tag,axe):
    page.wait_for_timeout(150)
    result=page.evaluate('''()=>{const shown=e=>!!e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';const shell=document.querySelector('#shell:not([hidden])'),top=document.querySelector('.sq-topbar');return {overflow:document.documentElement.scrollWidth>innerWidth+1, native:[...document.querySelectorAll('select,audio[controls]')].filter(shown).length,topWrap:top&&shown(top)?getComputedStyle(top).flexWrap!=='nowrap':false,panels:shell?[...shell.querySelectorAll(':scope>aside,:scope>main,:scope>#sq-right')].filter(shown).filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.id||n.tagName):[]}}''')
    check(tag,'document horizontal overflow absent',not result['overflow']);check(tag,'no visible native select or audio controls',result['native']==0);check(tag,'topbar single row',not result['topWrap']);check(tag,'panel horizontal overflow absent',not result['panels'])
    if axe and axe.is_file():
        if not page.evaluate('typeof axe!=="undefined"'):page.add_script_tag(path=str(axe))
        a=page.evaluate('''async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return r.violations.filter(v=>['serious','critical'].includes(v.impact)).map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)}))}''');check(tag,'no serious or critical axe findings',not a)
        if a:issues.append(f'{tag}: axe {a}')
    path=OUT/(tag.replace(' ','-').replace('/','_').replace('&','and')+'.png');page.screenshot(path=str(path),animations='disabled');shots.append(path.name)

def main():
    axe=ROOT/'node_modules/axe-core/axe.min.js'
    if not axe.is_file():issues.append('axe-core missing: accessibility layer not executed (npm ci required)')
    with tempfile.TemporaryDirectory(prefix='soniq-redesign-') as data:
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        base=f'http://127.0.0.1:{port}';env={k:v for k,v in os.environ.items() if not k.startswith('SONIQ_') and k!='DATABASE_URL'};env.update(SONIQ_DATA=data,SONIQ_ADMIN_EMAIL='design-admin@example.test',SONIQ_ADMIN_PASSWORD=PW,SONIQ_OLLAMA_MODEL='')
        server=subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port),'--log-level','warning'],cwd=ROOT,env=env)
        try:
            for _ in range(150):
                try:
                    if httpx.get(base+'/api/health',timeout=.5).status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.2)
            else:raise RuntimeError('Server did not start')
            with sync_playwright() as p:
                opts={'headless':True};override=os.getenv('SONIQ_TEST_CHROMIUM')
                if override:opts['executable_path']=override
                else:opts['channel']='chromium'
                browser=p.chromium.launch(**opts)
                for w,h in SIZES:
                    for scheme in ['dark','light']:
                        tag=f'{w}x{h}-{scheme}';print('Testing',tag,flush=True);ctx=browser.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion='reduce');page=ctx.new_page();page.on('pageerror',lambda e,t=tag:issues.append(f'{t}: JS {e}'))
                        try:
                            page.goto(base+'/');page.wait_for_selector('.sq-preview-banner');scan(page,tag+'-preview',axe)
                            page.goto(base+'/app#login');page.wait_for_selector('#sq-auth-title');check(tag,'login one primary form button',page.locator('#authform button.primary:visible').count()==1);scan(page,tag+'-login',axe)
                            page.goto(base+'/app#signup');page.wait_for_selector('#sq-auth-next');email=tag+'-'+uuid.uuid4().hex[:8]+'@example.test';page.locator('#email').fill(email);page.locator('#sq-auth-next').click();page.locator('#password').fill(PW);page.locator('#passwordconfirm').fill(PW);page.locator('.sq-step-back').click();check(tag,'signup back preserves email',page.locator('#email').input_value()==email);page.locator('#sq-auth-next').click();check(tag,'signup preserves password',page.locator('#password').input_value()==PW);page.locator('#sq-auth-next').click();page.locator('#name').fill('Design Tester');page.locator('#sq-auth-next').click();scan(page,tag+'-signup-step4',axe);page.locator('#register').click();page.locator('#shell').wait_for(state='visible',timeout=30000);page.wait_for_function('document.querySelectorAll("#nav button").length===5');wait_state(page,'Discover')
                            response=ctx.request.put(base+'/api/me/theme-settings',headers=H,data={'theme':'glacier-aurora','scheme':scheme,'reduce_motion':True});check(tag,'appearance setting accepted',response.ok);page.reload();page.wait_for_function('document.querySelectorAll("#nav button").length===5');wait_state(page,'Discover');check(tag,'five primary user destinations',page.locator('#nav button').count()==5);scan(page,tag+'-home',axe)
                            def primary(view):
                                if w<768:
                                    dest='Settings' if view in ['Settings','Analytics'] else view
                                    page.locator(f'#sq-mobile-nav [data-sq-mobile="{dest}"]').click()
                                    if view=='Analytics':page.locator('#sq-avatar-menu summary').click();page.locator('#sq-avatar-menu').get_by_role('button',name='Your stats',exact=True).click()
                                else:
                                    if view=='Settings':page.locator('#sq-avatar-menu summary').click();page.locator('#sq-avatar-menu').get_by_role('button',name='Settings',exact=True).click()
                                    else:page.locator(f'#nav [data-page="{view}"]').click()
                                wait_state(page,view)
                            groups={'Search':['Search','Provider search','Music recognition','AI playlist'],'Library':['Library','Favourites','History','Playlists','Artists','My uploads','Import music'],'Friends':['Friends','Shared with you','Listening rooms'],'Analytics':['Analytics','Recap & insights'],'Settings':['Settings','Appearance','Mood themes','Privacy & customization','Audio preferences','Feedback','Artist application']}
                            for group,views in groups.items():
                                primary(group)
                                for view in views:
                                    if view!=group:page.locator(f'.sq-tabs[data-sq-group] [data-sq-view="{view}"]').click();wait_state(page,view)
                                    scan(page,tag+'-'+view,axe)
                            page.locator('#now').click();wait_state(page,'Now playing');scan(page,tag+'-now-playing',axe);page.locator('#content').get_by_role('button',name='Lyrics',exact=True).click();wait_state(page,'Lyrics');scan(page,tag+'-lyrics',axe)
                            if w==1440 and scheme=='dark':page.evaluate('document.documentElement.dir="rtl"');scan(page,tag+'-rtl',axe);page.evaluate('document.documentElement.dir="ltr"')
                            # Check real artist role with existing API contract, separate admin cookie jar.
                            who=ctx.request.get(base+'/api/me').json();ctx.request.post(base+'/api/artist/apply',headers=H,data={'name':'Design Artist','description':'Original music for layout test'})
                            admin=browser.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion='reduce');ap=admin.new_page();ap.on('pageerror',lambda e,t=tag:issues.append(f'{t}: admin JS {e}'))
                            try:
                                ap.goto(base+'/admin/login');ap.wait_for_selector('.sq-brand');scan(ap,tag+'-admin-login',axe);ap.locator('input[name=email]').fill('design-admin@example.test');ap.locator('input[name=password]').fill(PW);ap.locator('button.primary').click();ap.wait_for_url('**/admin');ap.wait_for_function('document.querySelectorAll("#menu [data-sq-admin]").length===6');check(tag,'six administrator primary destinations',ap.locator('#menu [data-sq-admin]').count()==6)
                                for group,tabs in {'Dashboard':[],'Catalogue':['Add songs','Trash'],'Social reports':['Artist applications'],'Users':['Sign-in audit'],'Insights':[],'System':[]}.items():
                                    ap.locator(f'#menu [data-sq-admin="{group}"]').click();ap.wait_for_function('document.querySelector("#status").textContent!=="Loading…"');scan(ap,tag+'-admin-'+group,axe)
                                    for tab in tabs:ap.locator('.sq-tabs').get_by_role('button',name=tab,exact=True).click();ap.wait_for_function('document.querySelector("#status").textContent!=="Loading…"');scan(ap,tag+'-admin-'+tab,axe)
                                r=admin.request.post(base+f'/api/admin/artist-applications/{who["id"]}/approve',headers=H);check(tag,'artist role approval',r.ok)
                            finally:admin.close()
                            ctx.request.post(base+'/api/login',headers=H,data={'email':email,'password':PW});page.goto(base+'/artist');page.wait_for_selector('[data-artist-page]');check(tag,'four artist primary destinations',page.locator('[data-artist-page]').count()==4)
                            for view in ['Home','Music','Audience','Profile']:page.locator(f'[data-artist-page="{view}"]').click();scan(page,tag+'-artist-'+view,axe)
                        except Exception as e:issues.append(f'{tag}: {type(e).__name__}: {e}');print(issues[-1],flush=True)
                        finally:ctx.close()
                browser.close()
        except Exception as e:issues.append(f'Runner: {type(e).__name__}: {e}')
        finally:
            server.terminate()
            try:server.wait(timeout=15)
            except subprocess.TimeoutExpired:server.kill();server.wait()
    result={'checks':len(checks),'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'screenshots':shots,'issues':issues,'checks_detail':checks};(OUT/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k not in ['checks_detail','screenshots']}),flush=True);return int(bool(issues) or not checks)
if __name__=='__main__':sys.exit(main())
