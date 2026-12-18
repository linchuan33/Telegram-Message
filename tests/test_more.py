import random
import pytest
from app.core import Store, Engine
from tests.test_engine import setup,error

@pytest.mark.asyncio
async def test_realtime_slow_postpones_only_one_group(tmp_path):
    s,f,e,n=setup(tmp_path); g=s.items('target_groups')[0]; g['last']=n[0]-10; s.save('target_groups',g)
    # Ensure the recently sent group is the only selected one for this test.
    g2=s.items('target_groups')[1]; g2['enabled']=False; s.save('target_groups',g2)
    f.slow_sec=90; await e.tick(); assert not f.sent
    assert s.items('target_groups')[0]['next']==n[0]+85

@pytest.mark.asyncio
async def test_server_slow_wait(tmp_path):
    s,f,e,n=setup(tmp_path); f.error=error('SlowModeWaitError',45); await e.tick()
    assert s.items('target_groups')[0]['next']==n[0]+50; assert e.running

@pytest.mark.asyncio
async def test_missing_some_photos_and_order(tmp_path):
    s,f,e,n=setup(tmp_path); a=tmp_path/'a.jpg'; b=tmp_path/'b.jpg'; a.write_bytes(b'a'); b.write_bytes(b'b')
    p=s.items('content_packs')[0]; p['media']=[str(b),'missing.jpg',str(a)]; s.save('content_packs',p)
    await e.tick(); assert f.sent[0][1]==[str(b),str(a)]

@pytest.mark.asyncio
async def test_rolling_logs_bounded(tmp_path):
    s=Store(tmp_path)
    for i in range(5100): s.log(str(i))
    assert s.db.execute('SELECT count(*) FROM send_logs').fetchone()[0]==5000

def test_account_change_isolated(tmp_path):
    s,f,e,n=setup(tmp_path); before=s.items('content_packs'); groups=s.items('target_groups')
    s.set('session','new_account'); s2=Store(tmp_path)
    assert s2.items('content_packs')==before and s2.items('target_groups')==groups
