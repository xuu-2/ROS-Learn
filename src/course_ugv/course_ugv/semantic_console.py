"""Small ROS/Qt command console: model output, live YOLO image and emergency cancel."""
import os,sys,json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String,Empty
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
# OpenCV's bundled Qt plugin path conflicts with WSL's system PyQt.
os.environ.pop('QT_QPA_PLATFORM_PLUGIN_PATH',None)
from PyQt5 import QtWidgets,QtCore,QtGui
class Console(QtWidgets.QWidget):
 def __init__(self,node):
  super().__init__();self.node=node;self.bridge=CvBridge();self.setWindowTitle('题目二 · 视觉语义导航');self.resize(920,760)
  self.pub=node.create_publisher(String,'/semantic/command',10);self.cancel=node.create_publisher(Empty,'/semantic/cancel',10)
  layout=QtWidgets.QVBoxLayout(self);title=QtWidgets.QLabel('输入中文指令 → 本地 Qwen → Nav2 → YOLO 视觉确认停车');layout.addWidget(title)
  self.image=QtWidgets.QLabel('等待实际相机图像');self.image.setMinimumSize(640,480);self.image.setAlignment(QtCore.Qt.AlignCenter);layout.addWidget(self.image)
  self.text=QtWidgets.QLineEdit('请前往那个饮料瓶。');self.text.setMaxLength(200);layout.addWidget(self.text)
  row=QtWidgets.QHBoxLayout();layout.addLayout(row)
  for label,cmd in [('瓶子','请前往那个饮料瓶。'),('椅子','请开到座椅前面。'),('人员','请到工作人员身边。')]:
   b=QtWidgets.QPushButton(label);b.clicked.connect(lambda _,c=cmd:self.text.setText(c));row.addWidget(b)
  go=QtWidgets.QPushButton('执行指令');go.clicked.connect(self.send);row.addWidget(go)
  stop=QtWidgets.QPushButton('停止 / 取消');stop.setStyleSheet('background:#b83232;color:white;padding:8px');stop.clicked.connect(lambda:self.cancel.publish(Empty()));row.addWidget(stop)
  self.status=QtWidgets.QLabel('等待模型状态');layout.addWidget(self.status);self.log=QtWidgets.QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumBlockCount(150);layout.addWidget(self.log)
  node.create_subscription(Image,'/semantic/detection_image',self.frame,10)
  node.create_subscription(String,'/semantic/events',lambda m:self.ros_event(m),10)
  node.create_subscription(String,'/semantic/model_status',lambda m:self.status.setText('本地模型：'+('已就绪' if json.loads(m.data)['ready'] else m.data)),10)
  self.timer=QtCore.QTimer();self.timer.timeout.connect(lambda:rclpy.spin_once(node,timeout_sec=0));self.timer.start(20)
 def send(self):
  text=self.text.text().strip()
  if text:self.pub.publish(String(data=text))
 def ros_event(self,m):
  d=json.loads(m.data);self.log.appendPlainText(json.dumps(d,ensure_ascii=False))
 def frame(self,m):
  a=self.bridge.imgmsg_to_cv2(m,'rgb8');h,w=a.shape[:2];q=QtGui.QImage(a.data,w,h,a.strides[0],QtGui.QImage.Format_RGB888).copy()
  self.image.setPixmap(QtGui.QPixmap.fromImage(q).scaled(self.image.size(),QtCore.Qt.KeepAspectRatio))
def main():
 rclpy.init();node=Node('semantic_console');app=QtWidgets.QApplication(sys.argv)
 font='/mnt/c/Windows/Fonts/msyh.ttc'
 if os.path.exists(font):
  fid=QtGui.QFontDatabase.addApplicationFont(font);app.setFont(QtGui.QFont(QtGui.QFontDatabase.applicationFontFamilies(fid)[0],10))
 win=Console(node);win.show();app.exec_();node.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()
