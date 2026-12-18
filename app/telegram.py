import asyncio
import time
from telethon import TelegramClient, functions, types, utils

class Telegram:
    def __init__(self, store): self.s=store; self.client=None; self.phone=None
    async def connect(self, cfg):
        if self.client: await self.client.disconnect()
        proxy=None
        if cfg['proxy']!='直连':
            proxy={'proxy_type':'http' if cfg['proxy']=='HTTP' else 'socks5','addr':cfg['host'],'port':int(cfg['port']),'rdns':True}
        self.client=TelegramClient(str(self.s.root/'sessions'/self.s.get('session','account')),int(cfg['api_id']),cfg['api_hash'],proxy=proxy,flood_sleep_threshold=0,request_retries=0,connection_retries=2,timeout=15)
        await asyncio.wait_for(self.client.connect(),30)
    async def code(self,cfg):
        await self.connect(cfg); self.phone=cfg['phone']
        if await self.client.is_user_authorized(): return '已登录'
        await self.client.send_code_request(self.phone); return '验证码已发送，请查看 Telegram 或短信'
    async def login(self,code,password):
        from telethon.errors import SessionPasswordNeededError
        try: await self.client.sign_in(self.phone,code)
        except SessionPasswordNeededError:
            if not password: return '需要二步验证密码，请填写后再次登录'
            await self.client.sign_in(password=password)
        return '登录成功'
    async def ready(self):
        if not self.client or not await self.client.is_user_authorized(): raise ValueError('请先在账号页面登录')
    async def slow(self,chat):
        await self.ready(); entity=await self.client.get_entity(chat)
        if isinstance(entity,types.Channel):
            full=await self.client(functions.channels.GetFullChannelRequest(entity))
            return getattr(full.full_chat,'slowmode_seconds',0) or 0
        return 0
    async def send(self,chat,media,text):
        await self.ready()
        if media:
            await self.client.send_file(chat,media if len(media)>1 else media[0],caption=text,parse_mode=None,force_document=False)
        else: await self.client.send_message(chat,text,parse_mode=None)
    async def sync(self):
        await self.ready(); result=[]
        async for d in self.client.iter_dialogs():
            if d.is_group: result.append(await self.group(d.entity))
        return result
    async def group(self,entity):
        await self.ready()
        if isinstance(entity,str):
            if '/+' in entity or 'joinchat/' in entity: raise ValueError('只支持已加入群的公开链接或用户名；不会自动加群')
            entity=await self.client.get_entity(entity)
        if not isinstance(entity,(types.Chat,types.Channel)) or (isinstance(entity,types.Channel) and not entity.megagroup): raise ValueError('目标必须是已加入的群聊')
        if getattr(entity,'left',False): raise ValueError('当前账号尚未加入该群')
        ident=utils.get_peer_id(entity)
        permission=await self.client.get_permissions(entity,'me')
        writable=not getattr(permission,'is_banned',False) and getattr(permission,'send_messages',True)
        return dict(id=ident,title=entity.title,members=getattr(entity,'participants_count',None),slow=await self.slow(ident),status='正常' if writable else '受限',enabled=False)
    async def test(self,cfg):
        start=time.monotonic(); await self.connect(cfg)
        await self.client(functions.help.GetConfigRequest())
        return f'Telegram 连通 · {int((time.monotonic()-start)*1000)} ms'
