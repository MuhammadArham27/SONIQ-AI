import os,pytest,httpx
from backend import providers
@pytest.mark.live
@pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
@pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
def test_live_provider(provider,language,query):
    if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
    try:rows=providers.search(provider,query,language,limit=2)
    except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
    assert rows, f'{provider} returned no legal preview metadata for {language}'
    count=0
    for t in rows:
        try:
            with httpx.Client(timeout=8,follow_redirects=True) as c:r=c.head(t['preview_url'])
        except (httpx.ConnectError,httpx.TimeoutException,httpx.ProxyError) as exc:pytest.skip(f'Preview network unavailable: {type(exc).__name__}')
        assert r.status_code==200 and r.headers.get('content-type','').startswith('audio/'),(provider,language,r.status_code)
        count+=1
    print(f'{provider}/{language}: tracks={len(rows)} reachable_previews={count}')
