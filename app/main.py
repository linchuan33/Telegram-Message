import asyncio
import csv
import os
import shutil
import sys
import uuid
import json
from pathlib import Path
from datetime import datetime
from PySide6 import QtWidgets as W, QtCore as C, QtGui as G
from qasync import QEventLoop
from app.core import Store,Engine,caption,validate_config
from app.telegram import Telegram
from app.power import Power
from app.paths import data_directory, VERSION

class MediaList(W.QListWidget):
    def __init__(self):
        super().__init__(); self.setAcceptDrops(True); self.setDragDropMode(W.QAbstractItemView.InternalMove); self.setSelectionMode(W.QAbstractItemView.ExtendedSelection)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
        else: super().dragEnterEvent(e)
    def dragMoveEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
        else: super().dragMoveEvent(e)
    def dropEvent(self,e):
        if e.mimeData().hasUrls(): self.add_paths([u.toLocalFile() for u in e.mimeData().urls()]); e.acceptProposedAction()
        else: super().dropEvent(e)
    def add_paths(self,paths):
        paths=[p for p in paths if Path(p).suffix.lower() in ('.jpg','.jpeg','.png','.webp')]
        if self.count()+len(paths)>10: W.QMessageBox.warning(self,'图片数量','每组最多 10 张，请拆为多个内容包'); return
        for p in paths:
            if G.QImage(p).isNull(): continue
            item=W.QListWidgetItem(G.QIcon(p),Path(p).name); item.setData(C.Qt.UserRole,p); self.addItem(item)
    def paths(self): return [self.item(i).data(C.Qt.UserRole) for i in range(self.count())]

class Window(W.QMainWindow):
    def __init__(self,root):
        super().__init__(); self.setWindowTitle('Telegram 轮播助手 · MVP'); self.resize(1120,780)
        self.s=Store(root); self.t=Telegram(self.s); self.engine=Engine(self.s,self.t); self.power=Power(); self.tasks=set(); self.edit_id=None
        base=W.QWidget(); self.setCentralWidget(base); row=W.QHBoxLayout(base)
        nav=W.QListWidget(); nav.setObjectName("navigation"); nav.setFixedWidth(180); nav.addItems(['运行主控台','素材组与词库','目标群组队列','安全频控设置','账号与代理','日志与导出']); row.addWidget(nav)
        self.pages=W.QStackedWidget(); row.addWidget(self.pages); nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.dashboard(); self.contents(); self.groups(); self.settings(); self.account(); self.logs(); nav.setCurrentRow(0)
        self.setStyleSheet('QWidget{font-size:14px;color:#24364b;} QMainWindow{background:#f3f6fa;} QPushButton{padding:9px 15px;background:#e0ebfa;border:1px solid #c2d2e8;border-radius:5px;} QPushButton:hover{background:#cdddF5;} QLineEdit,QTextEdit,QListWidget,QTableWidget,QSpinBox,QComboBox{background:white;border:1px solid #d2dce8;padding:5px;} QListWidget#navigation::item{padding:14px 8px;} QListWidget#navigation::item:selected{background:#235d97;color:white;} QLabel#heading{font-size:25px;font-weight:600;color:#142943;}')
        self.timer=C.QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(1000); self.refresh()
    def page(self,title):
        widget=W.QWidget(); layout=W.QVBoxLayout(widget); label=W.QLabel(title); label.setObjectName('heading'); layout.addWidget(label); self.pages.addWidget(widget); return layout
    def button(self,layout,text,fn):
        b=W.QPushButton(text); b.clicked.connect(fn); layout.addWidget(b); return b
    def run(self,coro):
        async def wrap():
            try: await coro
            except Exception as e:
                self.s.log(type(e).__name__+': '+str(e),'ERROR'); W.QMessageBox.warning(self,'操作未完成',str(e))
        task=asyncio.create_task(wrap()); self.tasks.add(task); task.add_done_callback(self.tasks.discard)
    def dashboard(self):
        l=self.page('运行主控台'); self.status=W.QLabel(); self.status.setWordWrap(True); l.addWidget(self.status)
        r=W.QHBoxLayout(); l.addLayout(r)
        self.button(r,'▶ 启动轮播',lambda:self.run(self.start()))
        self.button(r,'Ⅱ 暂停',self.engine.pause); self.button(r,'■ 急停',self.engine.stop)
        l.addWidget(W.QLabel('电脑需保持开机、联网；请检查睡眠和合盖设置。\n首次使用：账号登录 → 添加内容包 → 同步并勾选群组 → 启动。'))
        self.recent=W.QTextEdit(); self.recent.setReadOnly(True); l.addWidget(self.recent)
    async def start(self):
        await self.t.ready(); self.engine.start()
    def contents(self):
        l=self.page('素材组与词库'); self.pack_list=W.QComboBox(); self.pack_list.currentIndexChanged.connect(self.load_pack); l.addWidget(self.pack_list)
        self.name=W.QLineEdit(); self.name.setPlaceholderText('内容包名称'); l.addWidget(self.name)
        self.media=MediaList(); self.media.setMaximumHeight(150); l.addWidget(self.media)
        r=W.QHBoxLayout(); l.addLayout(r)
        self.button(r,'批量选择 / 拖入图片',lambda:self.media.add_paths(W.QFileDialog.getOpenFileNames(self,'选择图片','','图片 (*.jpg *.jpeg *.png *.webp)')[0]))
        self.button(r,'移除选中图片',lambda:[self.media.takeItem(self.media.row(i)) for i in self.media.selectedItems()])
        self.template=W.QTextEdit(); self.template.setPlaceholderText('基础文案模板，例如：最新内容：{词}。完整文案轮播时仅填 {词}'); self.template.setMaximumHeight(85); l.addWidget(self.template)
        self.words=W.QTextEdit(); self.words.setPlaceholderText('词库 / 完整文案，每行一条'); self.words.setMaximumHeight(85); l.addWidget(self.words)
        self.mode=W.QComboBox(); self.mode.addItems(['顺序','随机']); l.addWidget(self.mode)
        self.preview=W.QLabel(); self.preview.setWordWrap(True); self.preview.setStyleSheet('background:#d8f0df;padding:15px;border-radius:10px;'); l.addWidget(self.preview)
        self.template.textChanged.connect(self.update_preview); self.words.textChanged.connect(self.update_preview); self.media.model().rowsInserted.connect(self.update_preview); self.media.model().rowsRemoved.connect(self.update_preview)
        r=W.QHBoxLayout(); l.addLayout(r); self.button(r,'保存内容包',self.save_pack); self.button(r,'新建',self.new_pack); self.button(r,'删除内容包',self.delete_pack); self.reload_packs()
    def pack_data(self): return dict(name=self.name.text().strip() or '未命名内容包',media=self.media.paths(),template=self.template.toPlainText(),words=self.words.toPlainText().splitlines(),mode=self.mode.currentText(),enabled=True)
    def update_preview(self,*args):
        try: self.preview.setText('消息预览\n'+caption(self.pack_data(),0)); self.preview.setStyleSheet('background:#d8f0df;padding:15px;')
        except ValueError as e: self.preview.setText(str(e)); self.preview.setStyleSheet('color:#b42318;background:#ffe4e4;padding:15px;')
    def reload_packs(self):
        self.pack_list.blockSignals(True); self.pack_list.clear()
        for p in self.s.items('content_packs'): self.pack_list.addItem(p['name'],p['id'])
        self.pack_list.blockSignals(False); self.load_pack()
    def load_pack(self,*args):
        ident=self.pack_list.currentData(); packs=self.s.items('content_packs'); p=next((p for p in packs if p['id']==ident),None)
        if not p: self.new_pack(); return
        self.edit_id=ident; self.name.setText(p['name']); self.media.clear(); self.media.add_paths(p['media']); self.template.setPlainText(p['template']); self.words.setPlainText('\n'.join(p['words'])); self.mode.setCurrentText(p['mode'])
    def new_pack(self):
        self.edit_id=None; self.name.clear(); self.media.clear(); self.template.clear(); self.words.clear()
    def save_pack(self):
        try:
            p=self.pack_data()
            for i in range(max(1,len(p['words']))): caption(p,i)
            folder=self.s.root/'media'/uuid.uuid4().hex; folder.mkdir()
            paths=[]
            for i,f in enumerate(p['media']):
                dest=folder/(str(i)+Path(f).suffix); shutil.copy2(f,dest); paths.append(str(dest.resolve()))
            p['media']=paths
            if self.edit_id: p['id']=self.edit_id
            self.s.save('content_packs',p); self.reload_packs()
        except Exception as e: W.QMessageBox.warning(self,'保存失败',str(e))
    def delete_pack(self):
        if self.edit_id and W.QMessageBox.question(self,'删除','确定删除当前内容包？')==W.QMessageBox.Yes:
            with self.s.db: self.s.db.execute('DELETE FROM content_packs WHERE id=?',(self.edit_id,))
            self.reload_packs()
    def groups(self):
        l=self.page('目标群组队列'); r=W.QHBoxLayout(); l.addLayout(r); self.button(r,'同步已加入群组',lambda:self.run(self.sync()))
        self.group_input=W.QLineEdit(); self.group_input.setPlaceholderText('@用户名 或公开群链接'); r.addWidget(self.group_input); self.button(r,'添加',lambda:self.run(self.add_group()))
        self.search=W.QLineEdit(); self.search.setPlaceholderText('搜索群名或 ID'); self.search.textChanged.connect(self.reload_groups); l.addWidget(self.search)
        self.table=W.QTableWidget(0,6); self.table.setHorizontalHeaderLabels(['发送','群名称 / ID','成员数','慢速秒','状态','下次允许发送']); self.table.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch); self.table.itemChanged.connect(self.group_changed); l.addWidget(self.table)
        self.button(l,'移出选中群',self.remove_group); self.reload_groups()
    async def sync(self):
        for g in await self.t.sync():
            old=next((v for v in self.s.items('target_groups') if v['id']==g['id']),{})
            self.s.save('target_groups',dict(old,**dict(g,enabled=old.get('enabled',False))))
        self.reload_groups()
    async def add_group(self):
        g=await self.t.group(self.group_input.text().strip()); old=next((v for v in self.s.items('target_groups') if v['id']==g['id']),{})
        self.s.save('target_groups',dict(old,**dict(g,enabled=old.get('enabled',False)))); self.reload_groups()
    def reload_groups(self,*args):
        self.table.blockSignals(True); self.table.setRowCount(0)
        for g in self.s.items('target_groups'):
            if self.search.text().lower() not in (g['title']+str(g['id'])).lower(): continue
            row=self.table.rowCount(); self.table.insertRow(row)
            for col,text in enumerate(['',g['title']+'\n'+str(g['id']),str(g.get('members') or '—'),str(g.get('slow',0)),g.get('status','正常'),datetime.fromtimestamp(g['next']).strftime('%m-%d %H:%M:%S') if g.get('next') else '待发送']):
                item=W.QTableWidgetItem(text); item.setFlags(C.Qt.ItemIsEnabled|C.Qt.ItemIsSelectable); item.setData(C.Qt.UserRole,g['id'])
                if col==0: item.setFlags(item.flags()|C.Qt.ItemIsUserCheckable); item.setCheckState(C.Qt.Checked if g.get('enabled') else C.Qt.Unchecked)
                self.table.setItem(row,col,item)
        self.table.blockSignals(False)
    def group_changed(self,item):
        if item.column()!=0: return
        g=next(g for g in self.s.items('target_groups') if g['id']==item.data(C.Qt.UserRole)); g['enabled']=item.checkState()==C.Qt.Checked; self.s.save('target_groups',g)
    def remove_group(self):
        row=self.table.currentRow()
        if row>=0:
            with self.s.db: self.s.db.execute('DELETE FROM target_groups WHERE id=?',(self.table.item(row,0).data(C.Qt.UserRole),))
            self.reload_groups()
    def settings(self):
        l=self.page('安全频控设置'); form=W.QFormLayout(); l.addLayout(form); self.fields={}
        self.preset=W.QComboBox(); self.preset.addItems(['保守','均衡','自定义']); form.addRow('频控档位',self.preset)
        c=self.s.config
        for key,label,maximum in [('interval_min','单群最小间隔（分钟）',10080),('interval_max','单群最大间隔（分钟）',10080),('switch_min','群间最小间隔（秒）',3600),('switch_max','群间最大间隔（秒）',3600),('daily_cap','每日上限（0 为不限）',100000),('jitter','随机抖动（%）',50)]:
            f=W.QSpinBox(); f.setRange(0,maximum); f.setValue(round(c[key]*100) if key=='jitter' else c[key]); self.fields[key]=f; form.addRow(label,f)
        for key,label in [('window_start','运行开始 HH:mm'),('window_end','运行结束 HH:mm（相同为全天）')]:
            f=W.QLineEdit(c[key]); self.fields[key]=f; form.addRow(label,f)
        self.pack_mode=W.QComboBox(); self.pack_mode.addItems(['顺序','随机']); self.pack_mode.setCurrentText(c['pack_mode']); form.addRow('内容包轮播',self.pack_mode)
        self.sleep=W.QCheckBox('运行期间阻止电脑自动休眠'); self.sleep.setChecked(c['prevent_sleep']); form.addRow(self.sleep)
        self.preset.setCurrentText(c['preset']); self.preset.currentTextChanged.connect(self.apply_preset); self.apply_preset(c['preset'],False)
        self.button(l,'保存频控设置',self.save_settings); l.addStretch()
    def apply_preset(self,mode,reset=True):
        vals={'保守':[60,120,45,90,20],'均衡':[30,60,25,50,15]}
        for key in ['interval_min','interval_max','switch_min','switch_max','jitter']: self.fields[key].setEnabled(mode=='自定义')
        if reset and mode in vals:
            for key,value in zip(['interval_min','interval_max','switch_min','switch_max','jitter'],vals[mode]): self.fields[key].setValue(value)
    def save_settings(self):
        try:
            c=self.s.config
            for k,f in self.fields.items(): c[k]=f.value() if isinstance(f,W.QSpinBox) else f.text()
            c.update(jitter=c['jitter']/100,preset=self.preset.currentText(),pack_mode=self.pack_mode.currentText(),prevent_sleep=self.sleep.isChecked()); validate_config(c); self.s.set('config',c); self.s.log('频控设置已保存')
        except Exception as e: W.QMessageBox.warning(self,'设置无效',str(e))
    def account(self):
        l=self.page('账号与代理'); link=W.QLabel('<a href="https://my.telegram.org">前往 my.telegram.org 获取 API ID / API Hash</a>'); link.setOpenExternalLinks(True); l.addWidget(link)
        form=W.QFormLayout(); l.addLayout(form); self.auth={}; cfg=self.s.get('account',{})
        for key,label in [('api_id','API ID'),('api_hash','API Hash'),('phone','手机号（含国家区号）'),('host','代理地址'),('port','代理端口'),('code','验证码'),('password','二步验证密码')]:
            f=W.QLineEdit(str(cfg.get(key,''))); self.auth[key]=f
            if key in ('api_hash','password'): f.setEchoMode(W.QLineEdit.Password)
            form.addRow(label,f)
        self.proxy=W.QComboBox(); self.proxy.addItems(['直连','HTTP','SOCKS5']); self.proxy.setCurrentText(cfg.get('proxy','直连')); form.addRow('网络模式',self.proxy)
        self.auth_status=W.QLabel('尚未连接'); l.addWidget(self.auth_status)
        self.button(l,'测试 Telegram 连通性',lambda:self.run(self.auth_action('test')))
        self.button(l,'发送验证码 / 恢复会话',lambda:self.run(self.auth_action('code')))
        self.button(l,'登录',lambda:self.run(self.auth_action('login')))
        self.button(l,'更换账号（保留任务配置）',lambda:self.run(self.switch_account()))
        l.addWidget(W.QLabel('会话仅保存在本地 data/sessions，请勿分享。验证码与二步密码不会保存。')); l.addStretch()
    async def auth_action(self,action):
        if self.engine.running or self.engine.lock.locked(): raise ValueError('请先暂停轮播并等待在途请求结束，再操作账号与代理')
        cfg={k:f.text().strip() for k,f in self.auth.items() if k not in ('code','password')}; cfg['proxy']=self.proxy.currentText()
        if not cfg['api_id'].isdigit() or not cfg['api_hash']: raise ValueError('请填写有效的 API ID 和 API Hash')
        self.s.set('account',cfg)
        if action=='login': result=await self.t.login(self.auth['code'].text(),self.auth['password'].text())
        else: result=await getattr(self.t,action)(cfg)
        self.auth_status.setText(result); self.auth['password'].clear(); self.auth['code'].clear()
    async def switch_account(self):
        self.engine.stop()
        if self.engine.inflight:
            await asyncio.gather(self.engine.inflight,return_exceptions=True)
        if self.t.client: await self.t.client.disconnect(); self.t.client=None
        self.s.set('session','account_'+uuid.uuid4().hex); self.auth_status.setText('新会话已准备，请填写新手机号并发送验证码。任务配置已保留。')
    def logs(self):
        l=self.page('日志与导出'); self.logview=W.QTextEdit(); self.logview.setReadOnly(True); l.addWidget(self.logview); self.button(l,'导出日志 CSV',self.export)
    def export(self):
        file=W.QFileDialog.getSaveFileName(self,'导出日志','运行日志.csv','CSV (*.csv)')[0]
        if file:
            with open(file,'w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f); writer.writerow(['时间','级别','内容'])
                for r in self.s.db.execute('SELECT created,level,summary FROM send_logs ORDER BY id'): writer.writerow([datetime.fromtimestamp(r[0]).isoformat(),r[1],r[2]])
    def refresh(self):
        running=self.engine.running; self.power.set(running and self.s.config['prevent_sleep'])
        now=datetime.now().timestamp(); groups=[g for g in self.s.items('target_groups') if g.get('enabled') and g.get('status')!='受限']
        wait=max(0,max(self.s.get('global_next',0),min([g.get('next',0) for g in groups] or [now]))-now)
        self.status.setText(f"{'● 运行中' if running else '○ 已暂停'}    目标群：{len(groups)}    今日已发送：{self.s.get('daily',{}).get('count',0)}\n冷却倒计时：{int(wait)} 秒（另受运行时段和每日上限约束）")
        lines=['%s  %s  %s'%(datetime.fromtimestamp(r[0]).strftime('%m-%d %H:%M:%S'),r[1],r[2]) for r in self.s.db.execute('SELECT created,level,summary FROM send_logs ORDER BY id DESC LIMIT 100')]
        text='\n'.join(lines); self.recent.setPlainText(text); self.logview.setPlainText(text)
        for row in range(self.table.rowCount()):
            ident=self.table.item(row,0).data(C.Qt.UserRole)
            g=next((g for g in self.s.items('target_groups') if g['id']==ident),None)
            if g:
                self.table.item(row,4).setText(g.get('status','正常'))
                self.table.item(row,5).setText(datetime.fromtimestamp(g['next']).strftime('%m-%d %H:%M:%S') if g.get('next') else '待发送')
        if running: self.run(self.engine.tick())
    def closeEvent(self,event):
        self.engine.stop(); self.power.set(False)
        for task in list(self.tasks): task.cancel()
        event.accept()

def main():
    app=W.QApplication(sys.argv); app.setApplicationName('Telegram 轮播助手'); app.setApplicationVersion(VERSION)
    root=data_directory(); root.mkdir(parents=True,exist_ok=True)
    lock=C.QLockFile(str(root/'application.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        W.QMessageBox.information(None,'软件已运行','Telegram 轮播助手已在运行，请切换到已打开的窗口。')
        return 1
    loop=QEventLoop(app); asyncio.set_event_loop(loop)
    window=Window(root); window.show()
    smoke='--smoke-test' in sys.argv
    if smoke:
        # Initialize real Qt widgets and SQLite inside the frozen distribution.
        # Never authenticate or send during a build smoke test.
        def verify():
            try:
                for i in range(window.pages.count()):
                    window.pages.setCurrentIndex(i); app.processEvents()
                assert window.pages.count()==6 and not window.engine.running
                (root/'smoke-test.json').write_text(json.dumps(dict(ok=True,version=VERSION,pages=6,data=str(root)),ensure_ascii=False),encoding='utf8')
            finally: window.close()
        C.QTimer.singleShot(200,verify)
    try:
        with loop:
            loop.run_forever()
            if window.tasks: loop.run_until_complete(asyncio.gather(*list(window.tasks),return_exceptions=True))
            if window.t.client: loop.run_until_complete(window.t.client.disconnect())
    finally:
        window.power.set(False)
        window.s.db.close()
        lock.unlock()
    return 0
if __name__=='__main__': sys.exit(main())
