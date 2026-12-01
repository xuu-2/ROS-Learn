#!/usr/bin/env python3
"""Lab09: real ROS camera stream -> HSV segmentation -> image + target centers."""
import cv2,numpy as np,rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge
class ColorSeg(Node):
    def __init__(self):
        super().__init__('color_seg');self.bridge=CvBridge();self.latest=None;self.centers=[]
        self.pub=self.create_publisher(Image,'/seg_image',10)
        self.points=self.create_publisher(PointStamped,'/seg_center_pixels',10)
        self.sub=self.create_subscription(Image,'/camera/image_raw',self.cb,qos_profile_sensor_data)
    def cb(self,msg):
        frame=self.bridge.imgmsg_to_cv2(msg,'bgr8');mask=cv2.inRange(cv2.cvtColor(frame,cv2.COLOR_BGR2HSV),np.array([100,80,60]),np.array([130,255,255]))
        mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((5,5),np.uint8));out=frame.copy();self.centers=[]
        for c in cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
            if cv2.contourArea(c)<200:continue
            x,y,w,h=cv2.boundingRect(c);u,v=x+w/2,y+h/2;self.centers.append([u,v,w,h])
            cv2.rectangle(out,(x,y),(x+w,y+h),(0,0,255),2)
            p=PointStamped();p.header=msg.header;p.point.x=u;p.point.y=v;self.points.publish(p)
        m=self.bridge.cv2_to_imgmsg(out,'bgr8');m.header=msg.header;self.pub.publish(m);self.latest=(frame,mask,out)
def main():
    rclpy.init();n=ColorSeg()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    n.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()
