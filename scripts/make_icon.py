"""Draw the application icon using Qt; no external assets needed."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor, QPolygonF
from PySide6.QtCore import QPointF, Qt
app=QApplication.instance() or QApplication([])
image=QImage(256,256,QImage.Format_ARGB32); image.fill(Qt.transparent)
p=QPainter(image); p.setRenderHint(QPainter.Antialiasing)
p.setPen(Qt.NoPen); p.setBrush(QColor('#235d97')); p.drawRoundedRect(8,8,240,240,52,52)
p.setBrush(QColor('white')); p.drawPolygon(QPolygonF([QPointF(48,115),QPointF(211,53),QPointF(177,205),QPointF(122,158),QPointF(95,183),QPointF(98,139)]))
p.setBrush(QColor('#b7d6ed')); p.drawPolygon(QPolygonF([QPointF(98,139),QPointF(186,80),QPointF(122,158),QPointF(95,183)])); p.end()
path=Path(__file__).resolve().parent.parent/'packaging'/'app.ico'
if not image.save(str(path),'ICO'): raise RuntimeError('Cannot encode application icon')
print(path)
