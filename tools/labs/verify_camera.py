from support import *
from color_seg import ColorSeg
from gazebo_msgs.srv import SpawnEntity, DeleteEntity
from rosidl_runtime_py.convert import message_to_ordereddict
import cv2
rclpy.init();n=Lab();n.ready();n.teleport();n.initpose(var=.02)
delete=n.create_client(DeleteEntity,'/delete_entity');delete.wait_for_service(timeout_sec=5)
for name in ['lab09_green_target','lab09_blue_target']:
    req=DeleteEntity.Request();req.name=name;n.future(delete.call_async(req))
client=n.create_client(SpawnEntity,'/spawn_entity');assert client.wait_for_service(timeout_sec=5)
req=SpawnEntity.Request();req.name='lab09_blue_target';req.xml="""<sdf version='1.6'><model name='lab09_blue_target'><static>true</static><pose>-0.9 -0.5 0.35 0 0 0</pose><link name='target'><visual name='green'><geometry><box><size>0.25 0.35 0.7</size></box></geometry><material><ambient>0 0 1 1</ambient><diffuse>0 0 1 1</diffuse></material></visual></link></model></sdf>"""
res=n.future(client.call_async(req));print(res,flush=True);n.wait(3)
seg=ColorSeg()
end=time.monotonic()+5
while time.monotonic()<end:rclpy.spin_once(seg,timeout_sec=.1);rclpy.spin_once(n,timeout_sec=.01)
assert seg.latest is not None and seg.centers,'No green target found'
for name,img in zip(['raw','mask','segmentation'],seg.latest):cv2.imwrite(str(EVID/f'lab09_{name}.png'),img)
(DATA/'lab09_centers.json').write_text(json.dumps(seg.centers,indent=2))
(DATA/'camera_info.json').write_text(json.dumps(message_to_ordereddict(n.info),indent=2))
# An actual detector run on Gazebo camera is recorded separately from the reference-image comparison.
import sys,torch
torch.set_num_threads(2);sys.path.insert(0,str(ROOT/'src/course_ugv'))
from course_ugv.perception import Perception
p=Perception()
orig=p.model.predict;p.model.predict=lambda *a,**k:orig(*a,device='cpu',**k)
from vision_msgs.msg import Detection2DArray
received=[];out=[]
n.create_subscription(Detection2DArray,'/detections',lambda m:received.append(message_to_ordereddict(m)),10)
n.create_subscription(Image,'/detections_image',lambda m:out.append(m),10)
from rclpy.executors import SingleThreadedExecutor
ex=SingleThreadedExecutor();ex.add_node(p);ex.add_node(n)
end=time.monotonic()+30
while time.monotonic()<end and len(received)<5:ex.spin_once(timeout_sec=.05)
ex.shutdown()
assert received and out
(DATA/'lab10_gazebo_detections.json').write_text(json.dumps(received[-1],indent=2))
from cv_bridge import CvBridge
cv2.imwrite(str(EVID/'lab10_gazebo.jpg'),CvBridge().imgmsg_to_cv2(out[-1],'bgr8'))
print('centers',seg.centers,'Gazebo detections',len(received[-1]['detections']),flush=True)
p.destroy_node();seg.destroy_node();n.destroy_node();rclpy.shutdown()
