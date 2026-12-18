import asyncio
import json
import logging
from logging.handlers import RotatingFileHandler
import random
import sqlite3
import time
from pathlib import Path
from datetime import datetime

DEFAULT = dict(preset='保守', interval_min=60, interval_max=120, switch_min=45,
               switch_max=90, jitter=.2, daily_cap=0, window_start='00:00',
               window_end='00:00', prevent_sleep=True, pack_mode='顺序')

class Store:
    def __init__(self, root):
        self.root = Path(root)
        for sub in ('media', 'sessions', 'logs'):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        try: self.root.chmod(0o700); (self.root/'sessions').chmod(0o700)
        except OSError: pass
        self.db = sqlite3.connect(str(self.root / 'config.db'))
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS runtime_state(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS content_packs(id INTEGER PRIMARY KEY,name TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS target_groups(id INTEGER PRIMARY KEY,title TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS send_logs(id INTEGER PRIMARY KEY,created REAL,level TEXT,summary TEXT);
        ''')
        self.logger = logging.getLogger('rotation.' + str(self.root))
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = RotatingFileHandler(self.root/'logs'/'runtime.log', maxBytes=2_000_000, backupCount=5, encoding='utf8')
            self.logger.addHandler(handler)
    def get(self, key, default=None):
        row = self.db.execute('SELECT value FROM runtime_state WHERE key=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default
    def set(self, key, value):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO runtime_state VALUES (?,?)',(key,json.dumps(value, ensure_ascii=False)))
    def items(self, table):
        return [dict(json.loads(r['payload']), id=r['id'], title=r['title']) if table=='target_groups'
                else dict(json.loads(r['payload']), id=r['id'], name=r['name'])
                for r in self.db.execute('SELECT * FROM '+table+' ORDER BY id')]
    def save(self, table, item):
        item = dict(item)
        ident = item.pop('id', None)
        name = item.pop('title' if table=='target_groups' else 'name')
        column = 'title' if table=='target_groups' else 'name'
        with self.db:
            if ident is None:
                cur=self.db.execute(f'INSERT INTO {table}({column},payload) VALUES (?,?)',(name,json.dumps(item,ensure_ascii=False)))
                return cur.lastrowid
            self.db.execute(f'INSERT OR REPLACE INTO {table}(id,{column},payload) VALUES (?,?,?)',(ident,name,json.dumps(item,ensure_ascii=False)))
        return ident
    def log(self, message, level='INFO'):
        self.logger.info('%s %s',level,message)
        with self.db:
            self.db.execute('INSERT INTO send_logs(created,level,summary) VALUES (?,?,?)',(time.time(),level,message))
            self.db.execute('DELETE FROM send_logs WHERE id <= (SELECT COALESCE(MAX(id),0)-5000 FROM send_logs)')
    @property
    def config(self): return dict(DEFAULT, **self.get('config',{}))

def validate_config(c):
    if not 10 <= c['interval_min'] <= c['interval_max']: raise ValueError('单群间隔至少 10 分钟，最大值不能小于最小值')
    if not 15 <= c['switch_min'] <= c['switch_max']: raise ValueError('群间间隔至少 15 秒')
    if not 0 <= c['jitter'] <= .5: raise ValueError('抖动范围为 0–50%')
    for key in ('window_start','window_end'): datetime.strptime(c[key],'%H:%M')
    if c['daily_cap'] < 0: raise ValueError('每日上限不能为负数')

def caption(pack, cursor):
    words = pack.get('words') or ['']
    text=pack.get('template','').replace('{词}', words[cursor % len(words)])
    limit=1024 if pack.get('media') else 4096
    if not text.strip() and not pack.get('media'): raise ValueError('纯文字内容不能为空')
    if len(text.encode('utf-16-le'))//2 > limit: raise ValueError(f'文案超过 {limit} 字符')
    return text

class Engine:
    def __init__(self, store, transport, clock=time.time, rng=None):
        self.s,self.t,self.clock,self.rng=store,transport,clock,rng or random.Random()
        self.running=False
        self.lock=asyncio.Lock()
        self.inflight=None
    def start(self):
        validate_config(self.s.config)
        if not self.s.items('content_packs'): raise ValueError('请先添加内容包')
        if not any(g.get('enabled') and g.get('status')!='受限' for g in self.s.items('target_groups')): raise ValueError('请先勾选可发送的目标群')
        self.running=True
        self.s.log('轮播已启动')
    def pause(self): self.running=False
    def stop(self):
        self.running=False
        if self.inflight: self.inflight.cancel()
        self.s.log('已急停；已被服务器接收的消息无法撤回')
    async def tick(self):
        if not self.running or self.lock.locked(): return
        async with self.lock:
            try:
                self.inflight=asyncio.create_task(self._tick())
                await self.inflight
            except asyncio.CancelledError: pass
            except Exception as e:
                self.running=False
                self.s.log('任务暂停：'+str(e),'ERROR')
            finally: self.inflight=None
    async def _tick(self):
        now=self.clock(); c=self.s.config
        if now < self.s.get('global_next',0): return
        local=datetime.fromtimestamp(now); hm=local.strftime('%H:%M')
        a,b=c['window_start'],c['window_end']
        if a!=b and not (a<=hm<b if a<b else hm>=a or hm<b): return
        day=local.strftime('%Y-%m-%d')
        count=self.s.get('daily',{})
        if count.get('day')!=day: count={'day':day,'count':0}
        if c['daily_cap'] and count['count']>=c['daily_cap']: return
        groups=[g for g in self.s.items('target_groups') if g.get('enabled') and g.get('status')!='受限' and g.get('next',0)<=now]
        if not groups: return
        g=min(groups,key=lambda x:x.get('last',0))
        packs=[p for p in self.s.items('content_packs') if p.get('enabled',True)]
        if not packs: raise ValueError('没有启用的内容包')
        pi=self.s.get('pack_cursor',0)
        p=self.rng.choice(packs) if c['pack_mode']=='随机' else packs[pi%len(packs)]
        wi=self.s.get('word_'+str(p['id']),0); words=p.get('words') or ['']
        if p.get('mode')=='随机' and len(words)>1:
            wi=self.rng.choice([i for i in range(len(words)) if i!=self.s.get('last_word_'+str(p['id']),-1)])
        text=caption(p,wi)
        media=[f for f in p.get('media',[]) if Path(f).is_file()]
        if len(media)!=len(p.get('media',[])): self.s.log('部分图片缺失：'+p['name'],'WARNING')
        if p.get('media') and not media: raise ValueError('整组图片缺失，请检查内容包 '+p['name'])
        if len(media)>10: raise ValueError('每组最多 10 张图片')
        try:
            slow=await self.t.slow(g['id'])
            g['slow']=slow
            if g.get('last',0) and now < g['last']+slow+5:
                g['next']=g['last']+slow+5; self.s.save('target_groups',g); return
            # Reserve before network I/O. A crash/timeout may leave delivery uncertain;
            # never immediately replay that attempt after restart.
            interval=max(600,self.rng.uniform(c['interval_min'],c['interval_max'])*60*(1+self.rng.uniform(-c['jitter'],c['jitter'])),slow+5)
            g['next']=now+interval
            self.s.save('target_groups',g)
            self.s.set('global_next',now+self.rng.uniform(c['switch_min'],c['switch_max']))
            await asyncio.wait_for(self.t.send(g['id'],media,text), timeout=120)
        except Exception as e:
            name=type(e).__name__; seconds=getattr(e,'seconds',0)
            if name=='SlowModeWaitError':
                g['next']=now+seconds+5; self.s.save('target_groups',g)
                self.s.log(f"{g['title']} 慢速限制，顺延 {seconds+5} 秒",'WARNING')
            elif name=='FloodWaitError':
                events=[t for t in self.s.get('floods',[]) if now-t<3600]+[now]
                self.s.set('floods',events); self.s.set('global_next',now+seconds+self.rng.randint(10,30))
                if len(events)>=3: self.running=False
                self.s.log(f'触发 Telegram 限流，等待 {seconds} 秒；一小时三次自动暂停','WARNING')
            elif name in ('AuthKeyUnregisteredError','UserDeactivatedError','UserDeactivatedBanError','SessionRevokedError','AuthKeyDuplicatedError'):
                self.running=False; self.s.log('账号掉线或受限，进度已保留，请更换账号','ERROR')
            elif name in ('ChatWriteForbiddenError','ChatSendMediaForbiddenError','ChatSendPhotosForbiddenError','UserBannedInChannelError','ChannelPrivateError','ChatAdminRequiredError'):
                g.update(status='受限',error=name); self.s.save('target_groups',g)
                self.s.log(g['title']+' 无法发送，已自动跳过','WARNING')
            elif isinstance(e,(OSError,asyncio.TimeoutError,ConnectionError)):
                retry=min(60,self.s.get('network_retry',0)*2 or 15)
                self.s.set('network_retry',retry); self.s.set('global_next',now+retry)
                self.s.log(f'网络连接中断，{retry} 秒后恢复；不会补发','WARNING')
            else: raise
            return
        g.update(last=now,next=now+interval,status='正常',error=''); self.s.save('target_groups',g)
        self.s.set('network_retry',0)
        self.s.set('pack_cursor',pi+1); self.s.set('word_'+str(p['id']),wi+1)
        self.s.set('last_word_'+str(p['id']),wi)
        count['count']+=1; self.s.set('daily',count)
        self.s.log(g['title']+' 发送成功 · '+p['name'])
