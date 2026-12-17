"""Detect real blue Gazebo target from the robot camera; no injected detection messages."""
import cv2,numpy as np,rclpy,time
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray,Detection2D,ObjectHypothesisWithPose
from std_msgs.msg import String
class ColorPerception(Node):
    def __init__(self):
        super().__init__('color_perception');self.bridge=CvBridge()
        self.pub=self.create_publisher(Detection2DArray,'/detections',10)
        self.img=self.create_publisher(Image,'/detections_image',10)
        self.timing=self.create_publisher(String,'/perception/timing',10)
        self.create_subscription(Image,'/camera/image_raw',self.cb,qos_profile_sensor_data)
        self.last=0.
    def cb(self,msg):
        now=time.monotonic()
        if now-self.last<.2:return
        self.last=now;t=time.perf_counter();f=self.bridge.imgmsg_to_cv2(msg,'bgr8')
        mask=cv2.inRange(cv2.cvtColor(f,cv2.COLOR_BGR2HSV),np.array([100,80,60]),np.array([130,255,255]))
        mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
        arr=Detection2DArray();arr.header=msg.header
        for contour in cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
            if cv2.contourArea(contour)<200:continue
            x,y,w,h=cv2.boundingRect(contour);d=Detection2D();d.header=msg.header
            d.bbox.center.position.x=x+w/2;d.bbox.center.position.y=y+h/2;d.bbox.size_x=float(w);d.bbox.size_y=float(h)
            hyp=ObjectHypothesisWithPose();hyp.hypothesis.class_id='blue_target';hyp.hypothesis.score=1.;d.results=[hyp];arr.detections.append(d)
            cv2.rectangle(f,(x,y),(x+w,y+h),(0,255,0),2)
        self.pub.publish(arr);im=self.bridge.cv2_to_imgmsg(f,'bgr8');im.header=msg.header;self.img.publish(im)
        self.timing.publish(String(data=str((time.perf_counter()-t)*1000)))
def main(args=None):
    rclpy.init(args=args);n=ColorPerception()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
