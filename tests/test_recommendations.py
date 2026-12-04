import pytest
@pytest.mark.parametrize('params,field,value',[({'mood':'happy'},'mood','happy'),({'activity':'gym'},'activity','gym'),({'genre':'Jazz'},'genre','Jazz'),({'language':'Instrumental'},'language','Instrumental'),({'weather':'rainy'},'mood','relaxed'),({'occasion':'festival'},'activity','party')])
def test_context(user_client,params,field,value):
    a=user_client;ts=a.get('/api/recommend',params=params).json();assert ts[0][field]==value;assert ts[0]['reason'];assert ts==a.get('/api/recommend',params=params).json()

def test_adaptive_and_collaboration(user_client,second_user):
    a,b=user_client,second_user;before=a.get('/api/recommend').json();a.post('/api/likes/2');b.post('/api/likes/2');b.post('/api/likes/8');after=a.get('/api/recommend').json();assert after!=before;assert any(t['id']==8 and 'similar taste' in t['reason'] for t in after)
    for _ in range(3):a.post('/api/events',json={'tid':1,'kind':'dislike'})
    assert 1 not in [t['id'] for t in a.get('/api/recommend').json()]
    assert not a.get('/api/studio/settings').json().get('smartqueue',False);assert a.put('/api/studio/settings',json={'smartqueue':True}).json()['smartqueue'] is True
