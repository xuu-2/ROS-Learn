"""Rendering/detector sanity check by simulator resets; this is not a navigation success test."""
from support import *
from vision_msgs.msg import Detection2DArray
from cv_bridge import CvBridge
import cv2
P=ROOT/'submission/project2';rclpy.init();n=Lab();n.ready();dets=[None];annot=[None]
n.create_subscription(Detection2DArray,'/semantic/detections',lambda m:dets.__setitem__(0,m),10)
n.create_subscription(Image,'/semantic/detection_image',lambda m:annot.__setitem__(0,m),10)
stations=json.loads((P/'data/scene_manifest.json').read_text())['stations'];rows=[]
for cls,s in stations.items():
    n.teleport(*s['approach']);n.initpose(*s['approach']);n.image=None;n.wait(3.)
    end=time.monotonic()+15
    while n.image is None and time.monotonic()<end:n.wait(.1)
    if n.image is None:raise RuntimeError('No actual camera frames')
    bridge=CvBridge()
    cv2.imwrite(str(P/f'evidence/render_{cls}_raw.jpg'),bridge.imgmsg_to_cv2(n.image,'bgr8'))
    if annot[0]:cv2.imwrite(str(P/f'evidence/render_{cls}_yolo.jpg'),bridge.imgmsg_to_cv2(annot[0],'bgr8'))
    found=[{'class':d.results[0].hypothesis.class_id,'confidence':d.results[0].hypothesis.score,'cx':d.bbox.center.position.x,'cy':d.bbox.center.position.y,'area':d.bbox.size_x*d.bbox.size_y} for d in dets[0].detections if d.results] if dets[0] else []
    rows.append({'station':cls,'approach':s['approach'],'actual_yolo':found});print(rows[-1],flush=True)
(P/'data/render_checks.json').write_text(json.dumps(rows,indent=2));n.teleport();n.initpose();n.destroy_node();rclpy.shutdown()
