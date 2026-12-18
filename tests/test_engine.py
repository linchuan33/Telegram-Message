import asyncio
import random
import pytest
from app.core import Store,Engine,caption,validate_config,DEFAULT

class Fake:
    def __init__(self): self.sent=[]; self.error=None; self.slow_sec=0; self.active=0; self.peak=0
    async def slow(self,chat): return self.slow_sec
    async def send(self,chat,media,text):
        self.active+=1; self.peak=max(self.peak,self.active)
        try:
            await asyncio.sleep(0)
            if self.error: raise self.error
            self.sent.append((chat,media,text))
        finally: self.active-=1

def setup(tmp_path):
    s=Store(tmp_path); s.save('content_packs',dict(name='测试',media=[],template='最新：{词}',words=['甲','乙'],mode='顺序'))
    for i in [1,2]: s.save('target_groups',dict(id=i,title=str(i),enabled=True,status='正常'))
    f=Fake(); now=[1800000000.]; e=Engine(s,f,clock=lambda:now[0],rng=random.Random(1)); e.start(); return s,f,e,now

def error(name,seconds=0): return type(name,(Exception,),{'seconds':seconds})()

@pytest.mark.asyncio
async def test_serial_rotation_restart(tmp_path):
    s,f,e,n=setup(tmp_path)
    await asyncio.gather(e.tick(),e.tick(),e.tick()); assert len(f.sent)==1 and f.peak==1
    assert f.sent[0][2]=='最新：甲'
    await e.tick(); assert len(f.sent)==1
    n[0]+=100; await e.tick(); assert f.sent[1][2]=='最新：乙'
    restored=Store(tmp_path); fresh=Engine(restored,f,clock=lambda:n[0]); fresh.start(); await fresh.tick(); assert len(f.sent)==2

@pytest.mark.asyncio
async def test_slow_mode(tmp_path):
    s,f,e,n=setup(tmp_path); f.slow_sec=20000
    await e.tick(); g=s.items('target_groups')[0]; assert g['next']>=n[0]+20005

@pytest.mark.asyncio
async def test_flood_pause(tmp_path):
    s,f,e,n=setup(tmp_path); f.error=error('FloodWaitError',30)
    for _ in range(3):
        await e.tick(); assert s.get('global_next')>=n[0]+40
        n[0]+=100
        for g in s.items('target_groups'): g['next']=0; s.save('target_groups',g)
    assert not e.running

@pytest.mark.asyncio
@pytest.mark.parametrize('name',['ChatWriteForbiddenError','ChatSendMediaForbiddenError','ChannelPrivateError'])
async def test_restricted_skipped(tmp_path,name):
    s,f,e,n=setup(tmp_path); f.error=error(name); await e.tick()
    assert s.items('target_groups')[0]['status']=='受限'; assert e.running
    f.error=None; n[0]+=100; await e.tick(); assert f.sent[0][0]==2

@pytest.mark.asyncio
@pytest.mark.parametrize('name',['AuthKeyUnregisteredError','UserDeactivatedError'])
async def test_auth_stops_keeps_config(tmp_path,name):
    s,f,e,n=setup(tmp_path); f.error=error(name); await e.tick()
    assert not e.running; assert len(s.items('content_packs'))==1

@pytest.mark.asyncio
async def test_network_backoff(tmp_path):
    s,f,e,n=setup(tmp_path); f.error=OSError()
    for delay in [15,30,60]:
        # Force next attempt on a group while preserving global retry history.
        for g in s.items('target_groups'): g['next']=0; s.save('target_groups',g)
        await e.tick(); assert s.get('global_next')==n[0]+delay; n[0]+=delay
    assert e.running

@pytest.mark.asyncio
async def test_daily_limit(tmp_path):
    s,f,e,n=setup(tmp_path); s.set('config',dict(DEFAULT,daily_cap=1)); await e.tick(); n[0]+=100; await e.tick(); assert len(f.sent)==1

@pytest.mark.asyncio
async def test_window(tmp_path):
    from datetime import datetime
    s,f,e,n=setup(tmp_path); n[0]=datetime(2026,12,18,12).timestamp()
    s.set('config',dict(DEFAULT,window_start='23:00',window_end='08:00')); await e.tick(); assert not f.sent
    n[0]=datetime(2026,12,18,23,30).timestamp(); await e.tick(); assert f.sent

def test_caption_limits():
    with pytest.raises(ValueError): caption(dict(template='😀'*513,media=['a']),0)
    assert caption(dict(template='{词}',words=['正常'],media=[]),0)=='正常'
    with pytest.raises(ValueError): caption(dict(template='x'*4097),0)
    with pytest.raises(ValueError): validate_config(dict(DEFAULT,interval_min=9))

@pytest.mark.asyncio
async def test_missing_media_pauses(tmp_path):
    s,f,e,n=setup(tmp_path); p=s.items('content_packs')[0]; p['media']=['missing.jpg']; s.save('content_packs',p)
    await e.tick(); assert not e.running and not f.sent

@pytest.mark.asyncio
async def test_random_no_repeat(tmp_path):
    s,f,e,n=setup(tmp_path); p=s.items('content_packs')[0]; p['mode']='随机'; s.save('content_packs',p)
    for _ in range(30):
        await e.tick(); n[0]+=10000
    texts=[v[2] for v in f.sent]; assert all(a!=b for a,b in zip(texts,texts[1:]))

@pytest.mark.asyncio
async def test_24h_virtual(tmp_path):
    s,f,e,n=setup(tmp_path)
    for _ in range(24*60): await e.tick(); n[0]+=60
    assert 10<len(f.sent)<60; assert f.peak==1

@pytest.mark.asyncio
async def test_stop_cancels(tmp_path):
    s,f,e,n=setup(tmp_path)
    async def blocked(*args): await asyncio.sleep(100)
    f.send=blocked
    task=asyncio.create_task(e.tick()); await asyncio.sleep(.01); e.stop(); await task; assert not e.running
