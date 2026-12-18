import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from app.main import Window

def test_six_pages_and_content_save(tmp_path):
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path); w.timer.stop(); assert w.pages.count()==6
    w.name.setText('测试素材'); w.template.setPlainText('消息 {词}'); w.words.setPlainText('第一条\n第二条'); w.save_pack()
    assert len(w.s.items('content_packs'))==1
    w.reload_packs(); assert w.template.toPlainText()=='消息 {词}'
    w.save_settings(); w.refresh(); assert not w.engine.running
    w.show(); app.processEvents()
    for i in range(6):
        w.pages.setCurrentIndex(i); app.processEvents()
        assert w.pages.currentWidget().isVisible()
    w.close()
