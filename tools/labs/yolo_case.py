#!/usr/bin/env python3
"""Runs the actual course Perception node over an explicitly labelled reference ROS image."""
from support import ROOT,DATA,EVID
import sys,time,json,os
sys.path.insert(0,str(ROOT/'src/course_ugv'))
import torch
torch.set_num_threads(2)
import rclpy,cv2
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray
from cv_bridge import CvBridge
from course_ugv.perception import Perception
model=sys.argv[1];conf=float(sys.argv[2]);tag=model.replace('.pt','')+'_'+str(conf)
rclpy.init(args=['--ros-args','-p','model:='+str(ROOT/model),'-p','image_topic:=/lab10/reference_image','-p',f'conf:={conf}'])
p=Perception()
# Fix the inference device for a fair CPU comparison.
original_predict=p.model.predict
p.model.predict=lambda *a,**k:original_predict(*a,device='cpu',**k)
d=Node('reference_image_source');bridge=CvBridge();frame=cv2.imread(str(DATA/'bus.jpg'))
pub=d.create_publisher(Image,'/lab10/reference_image',qos_profile_sensor_data)
times=[];messages=[];last=[None]
def publish():
    msg=bridge.cv2_to_imgmsg(frame,'bgr8');msg.header.frame_id='reference_camera';msg.header.stamp=d.get_clock().now().to_msg();pub.publish(msg)
def detections(m):
    times.append(time.perf_counter())
    messages.append([{'class':v.results[0].hypothesis.class_id,'score':v.results[0].hypothesis.score,'cx':v.bbox.center.position.x,'cy':v.bbox.center.position.y,'width':v.bbox.size_x,'height':v.bbox.size_y} for v in m.detections])
d.create_timer(.1,publish);d.create_subscription(Detection2DArray,'/detections',detections,10)
d.create_subscription(Image,'/detections_image',lambda m:last.__setitem__(0,m),10)
ex=SingleThreadedExecutor();ex.add_node(p);ex.add_node(d)
end=time.perf_counter()+30
while (len(times)<12 or time.perf_counter()-times[0]<6) and time.perf_counter()<end:ex.spin_once(timeout_sec=.1)
if len(times)<3 or last[0] is None:raise RuntimeError('No real ROS inference outputs')
cv2.imwrite(str(EVID/f'lab10_{tag}.jpg'),bridge.imgmsg_to_cv2(last[0],'bgr8'))
hz=(len(times[2:])-1)/(times[-1]-times[2])
(DATA/f'lab10_{tag}.json').write_text(json.dumps({'model':model,'conf':conf,'input_topic':'/lab10/reference_image','source':'Ultralytics package assets/bus.jpg','device':'cpu','threads':2,'output_hz':hz,'frames':len(times),'detections':messages[-1],'all_counts':[len(m) for m in messages]},indent=2))
print(tag,'frames',len(times),'hz',hz,'detections',messages[-1],flush=True)
ex.shutdown();p.destroy_node();d.destroy_node();rclpy.shutdown()
