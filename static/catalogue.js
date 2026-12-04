'use strict';
// Native modal dialogs provide keyboard trapping; restore the trigger's focus on close.
const managedPages=['My uploads','Provider search'];for(const p of managedPages)pages.push(p);
const priorEnterCatalogue=enter;enter=async function(){await priorEnterCatalogue();if(user.role==='admin')$('nav').insertAdjacentHTML('beforeend','<button data-page="Moderation">Moderation</button><button data-page="Trash">Trash</button>');};
function catDialog(title,body){const origin=document.activeElement,d=document.createElement('dialog');d.className='cat-dialog rounded-2xl';d.setAttribute('aria-labelledby','cat-dialog-title');d.innerHTML=`<h2 id="cat-dialog-title">${esc(title)}</h2>${body}<p role="alert" class="cat-error"></p><button type="button" data-close>Cancel / close</button>`;document.body.append(d);d.querySelector('[data-close]').onclick=()=>d.close();d.addEventListener('close',()=>{d.remove();origin?.focus()},{once:true});d.showModal();return d;}
const languages=['K-pop','Hindi','Telugu','English','Arabic','Other','Instrumental','Tamil'];
async function savedLibraryTracks() {
    const saved = new Set((await api('/me/library')).map(track => track.id));
    return library.filter(track => !track.source || track.source === 'local' || track.liked || saved.has(track.id));
}
$('content').addEventListener('click', safe(async event => {
    const button = event.target.closest('[data-remove-youtube]');
    if (!button) return;
    await api('/me/library/' + button.dataset.removeYoutube, 'DELETE');
    await refresh();
    await render('Library');
}));
function youtubePlayer(track) {
    if (localStorage.getItem('soniq-youtube-consent') !== 'accepted') {
        const dialog = catDialog('YouTube playback', `<p>Playing a video connects your browser to YouTube. The player may use cookies or similar technology and show ads. By continuing, you agree to the <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer">YouTube Terms of Service</a> and can review the <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Google Privacy Policy</a>.</p><button type="button" data-accept>Agree and play</button>`);
        dialog.querySelector('[data-accept]').onclick = () => {
            localStorage.setItem('soniq-youtube-consent', 'accepted');
            dialog.addEventListener('close', () => youtubePlayer(track), {once:true});
            dialog.close();
        };
        return;
    }
    const id = track.provider_id;
    if (typeof id !== 'string' || !/^[A-Za-z0-9_-]{11}$/.test(id)) throw Error('This YouTube video is unavailable.');
    const dialog = catDialog(track.title, `<div data-video></div><p><a href="https://www.youtube.com/watch?v=${id}" target="_blank" rel="noopener noreferrer">Open on YouTube</a></p>`);
    const frame = document.createElement('iframe');
    frame.title = 'YouTube player for ' + track.title;
    frame.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1';
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    frame.allowFullscreen = true;
    frame.style.cssText = 'display:block;width:min(720px,75vw);height:clamp(200px,42vw,405px);border:0';
    dialog.querySelector('[data-video]').append(frame);
    dialog.addEventListener('close', () => frame.remove(), {once:true});
}

function playProviderResult(track) {
    audio.pause();
    if (track.source === 'youtube') {
        youtubePlayer(track);
        return;
    }
    const mode = track.source === 'jamendo' ? 'Licensed stream' : 'Preview';
    const dialog = catDialog(track.title, `<p>${mode}</p><audio controls></audio>`);
    const player = dialog.querySelector('audio');
    player.src = track.preview_url;
    player.play().catch(() => {});
    dialog.addEventListener('close', () => player.pause(), {once:true});
}

async function renderProviderSearch() {
    const [config, available] = await Promise.all([
        api('/providers/options'),
        api('/catalogue/languages'),
    ]);
    if (page !== 'Provider search') return;
    const saved = user.prefs.languages || (user.prefs.language ? [user.prefs.language] : []);
    const choices = [...new Set([...saved, ...available])];
    show(`<section class="panel">
        <h2>Search music providers</h2>
        <form id="provider-form" class="filters">
            <label>Provider<select name="provider" aria-label="Provider">
                ${config.youtube ? '<option value="youtube">YouTube (full videos)</option>' : ''}
                <option value="itunes">iTunes (previews)</option>
                <option value="deezer">Deezer (previews)</option>
                <option value="jamendo">Jamendo (licensed streams)</option>
            </select></label>
            <label>Language<select name="language" aria-label="Language">
                <option value="">Any language</option>
                ${choices.map(lang => `<option value="${esc(lang)}">${esc(lang)}</option>`).join('')}
            </select></label>
            <label>Song or artist<input name="q" required maxlength="120"></label>
            <button class="primary">Search</button>
        </form>
        ${config.youtube ? `<details><summary>YouTube privacy and terms</summary>
            <p>SONIQ uses YouTube API Services. A YouTube search sends the song or artist and language to Google. Saved results store a video reference and temporary title and channel information. Playing a video connects your browser to YouTube, whose player may use cookies or similar technology and show ads. SONIQ does not access your YouTube account. Removing a track or deleting your SONIQ account affects SONIQ only.</p>
            <p>By using this provider you agree to the <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer">YouTube Terms of Service</a>. See the <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Google Privacy Policy</a>.</p>
        </details>
        <label><input id="youtube-consent" type="checkbox"> I agree to the YouTube provider terms and privacy notice.</label>` : '<p class="muted">YouTube full playback is available when the server has a YouTube API key.</p>'}
        <div id="provider-results" aria-live="polite"></div>
    </section>
    ${saved.length ? `<section class="panel"><h2>Your listening languages</h2>${saved.map((lang, index) => {
        const tracks = library.filter(track => (track.source === 'local' || track.source === 'youtube') && track.language?.toLowerCase() === lang.toLowerCase()).slice(0, 4);
        return `<section><h3>${esc(lang)}</h3>
            ${tracks.length ? cards(tracks) : '<p class="muted">No matching songs in the catalogue yet.</p>'}
            <button type="button" data-browse-language="${index}">Browse ${esc(lang)} online</button>
        </section>`;
    }).join('')}</section>` : ''}`);

    const form = $('provider-form');
    const results = $('provider-results');
    let requestId = 0;
    const consent = $('youtube-consent');
    if (consent) consent.checked = localStorage.getItem('soniq-youtube-consent') === 'accepted';
    if (consent) consent.onchange = () => localStorage.setItem('soniq-youtube-consent', consent.checked ? 'accepted' : '');
    if (config.youtube && !consent.checked) form.elements.provider.value = 'itunes';
    form.onsubmit = async event => {
        event.preventDefault();
        const request = ++requestId;
        const params = new URLSearchParams(new FormData(form));
        if (params.get('provider') === 'youtube' && !consent?.checked) {
            results.textContent = 'Review and accept the YouTube privacy notice to search.';
            consent?.focus();
            return;
        }
        if (!params.get('language')) params.delete('language');
        results.textContent = 'Searching…';
        try {
            const tracks = await api('/providers/search?' + params);
            if (request !== requestId || !results.isConnected) return;
            results.innerHTML = tracks.map((track, index) => {
                const mode = track.source === 'youtube' ? 'Play video' : track.source === 'jamendo' ? 'Play stream' : 'Play preview';
                return `<article class="cat-row"><div>
                    <b>${esc(track.title)}</b><small>${esc(track.artist)} · ${esc(track.source)}</small>
                    <a href="${esc(track.source_url)}" target="_blank" rel="noopener noreferrer">Open source</a>
                </div><div class="actions">
                    <button type="button" data-provider-play="${index}">${mode}</button>
                    <button type="button" data-provider-add="${index}">Add to my library</button>
                </div></article>`;
            }).join('') || 'No matching tracks.';
            results.querySelectorAll('[data-provider-play]').forEach(button => {
                button.onclick = safe(() => playProviderResult(tracks[Number(button.dataset.providerPlay)]));
            });
            results.querySelectorAll('[data-provider-add]').forEach(button => {
                button.onclick = safe(async () => {
                    const track = tracks[Number(button.dataset.providerAdd)];
                    button.disabled = true;
                    try {
                        await api('/tracks/from-provider', 'POST', {provider:track.source, provider_id:track.provider_id});
                        button.textContent = 'Added to library';
                        button.setAttribute('aria-label', 'Added to library');
                        await refresh();
                    } catch (error) {
                        button.disabled = false;
                        throw error;
                    }
                });
            });
        } catch (error) {
            if (request === requestId && results.isConnected) results.textContent = error.message;
        }
    };
    $('content').querySelectorAll('[data-browse-language]').forEach(button => {
        button.onclick = () => {
            const language = saved[Number(button.dataset.browseLanguage)];
            form.elements.language.value = language;
            form.elements.language.dispatchEvent(new Event('change', {bubbles:true}));
            form.elements.q.value = form.elements.provider.value === 'youtube' ? 'songs' : language + ' songs';
            form.requestSubmit();
            results.scrollIntoView({block:'nearest'});
        };
    });
}

function metaForm(t={}){return ['title','artist','album','genre','mood'].map(k=>`<label>${k}<input name="${k}" required maxlength="${k==='mood'?30:100}" value="${esc(t[k]||({album:'Personal library',genre:'Other',mood:'relaxed'}[k]||''))}"></label>`).join('')+`<label>Language<select name="language">${languages.map(l=>`<option ${l===(t.language||'Other')?'selected':''}>${l}</option>`).join('')}</select></label><label>BPM (optional)<input name="bpm" type="number" min="30" max="250" step="any" value="${esc(t.bpm??'')}"></label><label>Lyrics you have permission to supply<textarea name="lyrics" maxlength="5000">${esc(t.lyrics||'')}</textarea></label>`;}
function uploadModal(){const d=catDialog('Add song',`<p>Only audio you own or are authorized to use. Private until approved by an administrator.</p><form id="cat-upload" class="cat-form"><label id="cat-drop">Drop an audio file here or choose one<input name="file" type="file" required accept=".wav,.mp3,.ogg,.flac,.m4a"></label>${metaForm()}<label>Optional cover<input name="cover" type="file" accept=".jpg,.jpeg,.png,.webp"></label><label><input type="checkbox" name="rights" value="yes" required> I own this audio or have permission to use it.</label><progress max="100" value="0" aria-label="Upload progress"></progress><p role="status" id="cat-progress"></p><button class="primary">Upload privately</button></form>`);const f=d.querySelector('form'),drop=d.querySelector('#cat-drop');drop.ondragover=e=>e.preventDefault();drop.ondrop=e=>{e.preventDefault();if(e.dataTransfer.files.length===1)f.elements.file.files=e.dataTransfer.files};let xhr;d.addEventListener('close',()=>{if(xhr&&xhr.readyState!==4)xhr.abort()});f.onsubmit=e=>{e.preventDefault();const data=new FormData(f);for(const k of ['bpm','cover'])if(!data.get(k)||data.get(k)?.size===0)data.delete(k);const submit=f.querySelector('button');submit.disabled=true;xhr=new XMLHttpRequest();xhr.open('POST','/api/tracks');xhr.setRequestHeader('X-Soniq-Request','1');xhr.upload.onprogress=e=>{if(e.lengthComputable){const n=Math.round(e.loaded/e.total*100);f.querySelector('progress').value=n;$('cat-progress').textContent=n+'% sent — validating audio'}};xhr.onload=safe(async()=>{let j=JSON.parse(xhr.responseText);if(xhr.status>=400){d.querySelector('.cat-error').textContent=j.error?.message||JSON.stringify(j.detail);submit.disabled=false;return}d.close();await refresh();await render('My uploads');toast(j.duplicate?'Already in your uploads':'Song uploaded')});xhr.onerror=()=>{d.querySelector('.cat-error').textContent='Network error';submit.disabled=false};xhr.send(data);};}
async function editModal(t){const d=catDialog('Edit song',`<form class="cat-form">${metaForm(t)}<button class="primary">Save metadata</button></form>`);d.querySelector('form').onsubmit=async e=>{e.preventDefault();try{const p=Object.fromEntries(new FormData(e.target));if(!p.bpm)delete p.bpm;else p.bpm=Number(p.bpm);await api('/tracks/'+t.id,'PATCH',p);d.close();await refresh();await render(page);toast('Metadata saved')}catch(err){d.querySelector('.cat-error').textContent=err.message}};}
async function refreshDeleted(){const prev=current?.id;await refresh();queue=queue.filter(id=>library.some(t=>t.id===id));if(prev&&!library.some(t=>t.id===prev)){audio.pause();audio.removeAttribute('src');audio.load();current=null;listen=0;$('nowtitle').textContent='Track removed';$('nowartist').textContent='Choose another track';toast('Track removed from catalogue');if(queue.length)await play(queue[0]);}drawQueue();}
async function deleteModal(t){const n=await api('/tracks/'+t.id+'/impact');const d=catDialog('Permanently delete song?',`<p>${esc(t.title)} — used in ${n.playlists} playlist(s), ${n.rooms} room(s), ${n.likes} like(s). The file and cover will be removed. This is not the same as removing a playlist link.</p><button class="danger" data-confirm>Delete permanently</button>`);d.querySelector('[data-confirm]').onclick=async()=>{try{await api('/tracks/'+t.id,'DELETE');d.close();await refreshDeleted();await render(page);toast('Song deleted permanently')}catch(e){d.querySelector('.cat-error').textContent=e.message}};}
function reasonModal(title,action){const d=catDialog(title,'<form class="cat-form"><label>Reason<textarea required minlength="3" maxlength="500" name="reason"></textarea></label><button class="primary">Confirm</button></form>');d.querySelector('form').onsubmit=async e=>{e.preventDefault();try{await action({reason:new FormData(e.target).get('reason')});d.close();await refreshDeleted();await render(page);toast('Catalogue updated')}catch(err){d.querySelector('.cat-error').textContent=err.message}};}
const catRender=render;render=async function(p){if(!['My uploads','Provider search','Moderation','Trash'].includes(p)){await catRender(p);if(p==='Import music'){const b=document.createElement('button');b.textContent='Open Add song';b.className='primary';b.onclick=uploadModal;$('content').prepend(b)}return}page=p;$('heading').textContent=p;show('<div class="skeleton" aria-busy="true"></div>');try{
if(p==='My uploads'){const ts=await api('/me/uploads');show(`<section class="hero"><div><div class="eyebrow">YOUR OWN MUSIC</div><h2>My uploads</h2><p>Manage authorized audio and public submissions.</p><button class="primary" id="cat-add">Add song</button></div></section><section class="panel">${ts.map(t=>`<article class="cat-row">${t.has_cover?`<img src="/api/tracks/${t.id}/cover" alt="" width="56" height="56">`:''}<div><b>${esc(t.title)}</b><small>${esc(t.artist)} · ${esc(t.language)} · ${esc(t.visibility)} ${t.bpm_estimated?' · estimated BPM':''}</small><small>${esc(t.moderation_reason)}</small></div><div class="actions"><button data-action="play" data-id="${t.id}">Play</button>${t.visibility!=='public'?`<button data-edit="${t.id}">Edit</button><button data-submit="${t.id}" ${t.visibility==='pending'?'disabled':''}>Submit public</button>` : ''}<button class="danger" data-delete-track="${t.id}">Delete song</button></div></article>`).join('')||'<p>No uploads yet.</p>'}</section>`);on('cat-add',uploadModal);for(const b of document.querySelectorAll('[data-edit]'))b.onclick=safe(()=>editModal(ts.find(t=>t.id===Number(b.dataset.edit))));for(const b of document.querySelectorAll('[data-delete-track]'))b.onclick=safe(()=>deleteModal(ts.find(t=>t.id===Number(b.dataset.deleteTrack))));for(const b of document.querySelectorAll('[data-submit]'))b.onclick=safe(async()=>{await api('/tracks/'+b.dataset.submit+'/submit-public','POST');await render(p);toast('Submitted for moderation')});}
if(p==='Provider search'){await renderProviderSearch();}
if(p==='Moderation'){const m=await api('/admin/moderation'),ts=(await api('/admin')).tracks;show(`<section class="panel"><h2>Pending submissions</h2>${m.pending.map(t=>`<div class="cat-row"><b>${esc(t.title)}</b><button data-approve="${t.id}">Approve</button><button data-reject="${t.id}">Reject</button></div>`).join('')||'No pending submissions'}<h2>Track reports</h2>${m.reports.map(t=>`<div class="cat-row">#${t.tid} · ${esc(t.reason)} · ${esc(t.status)}<button data-resolve="${t.id}" ${t.status==='resolved'?'disabled':''}>Resolve</button></div>`).join('')||'No reports'}<h2>Public catalogue</h2>${ts.map(t=>`<div class="cat-row"><label><input type="checkbox" data-bulk="${t.id}"> ${esc(t.title)}</label><button data-take="${t.id}">Takedown</button></div>`).join('')}<button id="bulk-take">Takedown selected</button></section>`);for(const [key,action] of [['approve','approve'],['reject','reject'],['take','takedown']])document.querySelectorAll('[data-'+key+']').forEach(b=>b.onclick=()=>reasonModal(action,x=>api('/admin/tracks/'+b.dataset[key]+'/'+action,'POST',x)));document.querySelectorAll('[data-resolve]').forEach(b=>b.onclick=()=>reasonModal('Resolve report',x=>api('/admin/reports/'+b.dataset.resolve,'PATCH',x)));on('bulk-take',()=>{const ids=[...document.querySelectorAll('[data-bulk]:checked')].map(b=>Number(b.dataset.bulk));if(ids.length)reasonModal(`Withdraw ${ids.length} tracks`,x=>api('/admin/tracks/bulk-takedown','POST',{...x,ids}));});}
if(p==='Trash'){const ts=await api('/admin/trash');show(`<section class="panel"><h2>Catalogue trash</h2><p>Restoring a track does not restore previously removed playlist or history links.</p>${ts.map(t=>`<div class="cat-row"><div><b>${esc(t.title)}</b><small>${esc(t.reason)}</small></div><button data-restore="${t.id}">Restore</button><button class="danger" data-purge="${t.id}">Purge permanently</button></div>`).join('')||'Trash is empty'}</section>`);for(const [k,method] of [['restore','POST'],['purge','DELETE']])document.querySelectorAll('[data-'+k+']').forEach(b=>b.onclick=()=>reasonModal(k,x=>api('/admin/tracks/'+b.dataset[k]+'/'+k,method,x)));}
enhance();}catch(e){show(`<div role="alert" class="panel">${esc(e.message)} <button id="cat-retry">Retry</button></div>`);on('cat-retry',()=>render(p))}};
// Remove stale queue entries and use the provider's own preview URL, not a proxy.
const originalCatPlay=play;play=async function(id,guest=false){let t=library.find(t=>t.id===Number(id));if(t?.source==='youtube'){await flush();audio.pause();youtubePlayer(t);return}if(t?.source&&t.source!=='local'){await flush();current=t;audio.src=t.preview_url;$('nowtitle').textContent=t.title;$('nowartist').textContent=t.artist+' · '+(t.source==='jamendo'?'Licensed stream':'Preview only');await audio.play();await record('play');if(!guest)await syncHost();return}await originalCatPlay(id,guest)};
const previousError=audio.onerror;audio.onerror=async()=>{try{await refreshDeleted()}catch{}if(current)previousError?.()};
setInterval(()=>{if(user&&current)refreshDeleted().catch(()=>{})},10000);

let landingTracks=[];function landingLanguage(lang){const colors={'K-pop':'#bc53d8','Hindi':'#d97724','Telugu':'#128c83','English':'#496be3','Arabic':'#26985c'};$('auth').style.setProperty('--landing-accent',colors[lang]);const ts=landingTracks.filter(t=>t.language===lang).slice(0,8);$('landing-tracks').innerHTML=ts.map(t=>`<article class="cat-row">${t.artwork_url?`<img src="${esc(t.artwork_url)}" loading="lazy" alt="" width="56" height="56">`:''}<div><b>${esc(t.title)}</b><small>${esc(t.artist)} · ${esc(t.licence)}</small><a href="${esc(t.source_url)}" target="_blank" rel="noopener noreferrer">Provider source</a></div></article>`).join('')||'<p>No cached provider tracks in this language yet. Sign in to search providers or use the original local demos.</p>';}document.querySelectorAll('[data-lang]').forEach(b=>b.onclick=()=>landingLanguage(b.dataset.lang));fetch('/api/landing').then(r=>r.json()).then(ts=>{landingTracks=ts;landingLanguage('K-pop')}).catch(()=>{$('landing-tracks').textContent='Catalogue unavailable'});document.addEventListener('visibilitychange',()=>$('auth').classList.toggle('motion-paused',document.hidden));
