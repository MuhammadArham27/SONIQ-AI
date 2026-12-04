'use strict';const $=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));async function api(path,method='GET',data){const opt={method,headers:{'X-Soniq-Request':'1'}};if(data instanceof FormData)opt.body=data;else if(data!==undefined){opt.headers['Content-Type']='application/json';opt.body=JSON.stringify(data)}const r=await fetch('/api'+path,opt),j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:j.detail?.error?.message||j.detail?.[0]?.msg||'Request failed');return j}const safe=f=>async(...a)=>{try{await f(...a)}catch(e){$('status').textContent=e.message}};let role;function button(text,fn,root){const b=document.createElement('button');b.textContent=text;b.onclick=safe(fn);root.append(b);return b}function row(text){const el=document.createElement('div');el.className='admin-row';const label=document.createElement('strong');label.textContent=text;el.append(label);$('view').append(el);return el}async function reason(title,fn){const d=document.createElement('dialog');d.innerHTML='<form><h2></h2><label>Reason<input required minlength="3" maxlength="500"></label><button class="primary">Confirm</button><button type="button" class="cancel">Cancel</button></form>';d.querySelector('h2').textContent=title;document.body.append(d);d.querySelector('.cancel').onclick=()=>d.close();d.querySelector('form').onsubmit=async e=>{e.preventDefault();const input=d.querySelector('input');try{await fn(input.value);d.close()}catch(err){$('status').textContent=err.message;d.close()}};d.addEventListener('close',()=>d.remove(),{once:true});d.showModal()}async function addSong() {
    const categories = await api('/admin/catalogue/categories');
    if ($('heading').textContent !== 'Add songs') return;
    $('view').innerHTML = `<form id="publish">
        <label>Authorized WAV<input type="file" accept=".wav" name="file" required></label>
        <label>Title<input name="title" required maxlength="100"></label>
        <div id="publish-categories"></div>
        <label>BPM (optional)<input name="bpm" type="number" min="30" max="250" step="any"></label>
        <label><input type="checkbox" name="rights" value="yes" required>I have redistribution rights</label>
        <button class="primary">Publish</button>
    </form>`;
    const defaults = {album:'Local releases', language:'Instrumental', genre:'Other', mood:'relaxed', activity:'relax'};
    for (const [key, names] of Object.entries(categories)) {
        const name = key[0].toUpperCase() + key.slice(1);
        const section = document.createElement('div');
        const label = document.createElement('label');
        label.textContent = name;
        const select = document.createElement('select');
        select.name = key;
        select.id = 'publish-' + key;
        label.htmlFor = select.id;
        select.required = true;
        select.add(new Option('Select ' + key, ''));
        for (const value of names) select.add(new Option(value, value));
        select.value = defaults[key] || '';
        const create = document.createElement('button');
        create.type = 'button';
        create.textContent = 'Create ' + key;
        create.onclick = () => createCategory(key, create, select);
        section.append(label, select, create);
        $('publish-categories').append(section);
    }
    const form = $('publish');
    form.onsubmit = safe(async event => {
        event.preventDefault();
        const submit = form.querySelector('button.primary');
        if (submit.disabled) return;
        submit.disabled = true;
        try {
            const data = new FormData(form);
            if (!data.get('bpm')) data.delete('bpm');
            await api('/studio/admin/publish', 'POST', data);
            await render('Catalogue');
        } finally {
            submit.disabled = false;
        }
    });
}
function createCategory(key, trigger, select) {
    const dialog = document.createElement('dialog');
    dialog.innerHTML = `<form><label><span></span><input required></label>
        <p role="alert"></p><button class="primary">Create and select</button>
        <button type="button" class="cancel">Cancel</button></form>`;
    const input = dialog.querySelector('input');
    const submit = dialog.querySelector('.primary');
    dialog.querySelector('span').textContent = 'New ' + key;
    input.maxLength = {artist:100, album:100, language:50, genre:50, mood:30, activity:30}[key];
    dialog.querySelector('.cancel').onclick = () => dialog.close();
    dialog.querySelector('form').onsubmit = async event => {
        event.preventDefault();
        if (submit.disabled) return;
        submit.disabled = true;
        try {
            const {name} = await api('/admin/catalogue/categories/' + key, 'POST', {name:input.value});
            if (![...select.options].some(option => option.value === name)) select.add(new Option(name, name));
            select.value = name;
            dialog.close();
        } catch (error) {
            dialog.querySelector('[role="alert"]').textContent = error.message;
        } finally {
            submit.disabled = false;
        }
    };
    dialog.addEventListener('close', () => {dialog.remove();trigger.focus()}, {once:true});
    document.body.append(dialog);
    dialog.showModal();
}
async function render(p){$('heading').textContent=p;$('view').replaceChildren();$('status').textContent='Loading…';if(p==='Dashboard'){const d=await api('/admin');$('view').innerHTML='<div class="admin-grid">'+Object.entries(d.counts).map(([k,v])=>`<article><p>${esc(k)}</p><h2>${esc(v)}</h2></article>`).join('')+'</div>'}else if(p==='Catalogue'){const data=await api('/admin');for(const t of data.tracks){const el=row(`${t.title} · ${t.artist}`);button('Listen',async()=>{const x=await api('/tracks/'+t.id);$('player').src=x.source==='local'?'/api/audio/'+t.id:x.preview_url;$('tracklabel').textContent=t.title;await $('player').play()},el);button('Edit',()=>reason('New title',async v=>{await api('/studio/admin/track/'+t.id,'PATCH',{title:v});await render(p)}),el);button('Takedown',()=>reason('Takedown reason',async v=>{await api('/admin/tracks/'+t.id+'/takedown','POST',{reason:v});$('player').pause();await render(p)}),el)}}else if(p==='Add songs'){await addSong()}else if(p==='Trash'){for(const t of await api('/admin/trash')){const el=row(t.title||t.id);button('Restore',()=>reason('Restore reason',async v=>{await api('/admin/tracks/'+t.id+'/restore','POST',{reason:v});await render(p)}),el);button('Purge',()=>reason('Permanent purge reason',async v=>{await api('/admin/tracks/'+t.id+'/purge','DELETE',{reason:v});await render(p)}),el)}}else if(p==='Social reports'){for(const t of await api('/admin/social-reports')){const el=row(`${t.reason} · ${t.status}`);button('Resolve',async()=>{await api('/admin/social-reports/'+t.id+'/resolve','POST');await render(p)},el)}}else if(p==='Artist applications'){for(const t of await api('/admin/artist-applications')){const el=row(`${t.name} · ${t.status} · ${t.description}`);if(t.status==='pending')button('Approve',async()=>{await api('/admin/artist-applications/'+t.uid+'/approve','POST');await render(p)},el)}}else if(p==='Sign-in audit'){for(const t of await api('/portal/admin/signins'))row(`${new Date(t.ts*1000).toLocaleString()} · ${t.success?'Success':'Denied'} · user ${t.uid??'unknown'}`)}else if(p==='Users'){for(const u of (await api('/admin')).users){const el=row(`${u.name} · ${u.role}`);for(const role of ['user','moderator','artist','admin'])button(role,()=>reason('Confirm role change',async()=>{await api('/studio/admin/user/'+u.id,'PATCH',{role});await render(p)}),el)}}if(!$('view').children.length)$('view').textContent='No items.';$('status').textContent='Ready'}$('theme').onclick=()=>document.body.classList.toggle('light');$('logout').onclick=safe(async()=>{await api('/logout','POST');location.assign('/admin/login')});safe(async()=>{role=(await api('/portal/admin/session')).role;const pages=role==='admin'?['Dashboard','Catalogue','Add songs','Trash','Users','Social reports','Artist applications','Sign-in audit']:['Social reports'];for(const p of pages)button(p,()=>render(p),$('menu'));await render(pages[0])})();
