"""YOLO on the actual robot camera; publishes original source timestamps and measured latency."""
import time,json,cv2,torch,rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray,Detection2D,ObjectHypothesisWithPose
from cv_bridge import CvBridge
from std_msgs.msg import String
class SemanticDetector(Node):
    def __init__(self):
        super().__init__('semantic_detector')
        self.declare_parameter('weights','yolov8n.pt');self.declare_parameter('conf',.3);self.declare_parameter('max_rate_hz',4.)
        from ultralytics import YOLO
        torch.set_num_threads(2);self.model=YOLO(self.get_parameter('weights').value);self.bridge=CvBridge();self.last=0.
        self.pub=self.create_publisher(Detection2DArray,'/semantic/detections',10)
        self.img=self.create_publisher(Image,'/semantic/detection_image',10)
        self.timing=self.create_publisher(String,'/semantic/detector_metrics',10)
        self.create_subscription(Image,'/camera/image_raw',self.cb,qos_profile_sensor_data)
    def cb(self,msg):
        if time.monotonic()-self.last<1/self.get_parameter('max_rate_hz').value:return
        self.last=time.monotonic();t=time.perf_counter();frame=self.bridge.imgmsg_to_cv2(msg,'bgr8')
        result=self.model.predict(frame,conf=self.get_parameter('conf').value,device='cpu',imgsz=640,verbose=False)[0]
        arr=Detection2DArray();arr.header=msg.header
        for box in result.boxes:
            cls=self.model.names[int(box.cls[0])]
            if cls not in ['bottle','chair','person']:continue
            x1,y1,x2,y2=map(float,box.xyxy[0]);d=Detection2D();d.header=msg.header;d.bbox.center.position.x=(x1+x2)/2;d.bbox.center.position.y=(y1+y2)/2;d.bbox.size_x=x2-x1;d.bbox.size_y=y2-y1
            h=ObjectHypothesisWithPose();h.hypothesis.class_id=cls;h.hypothesis.score=float(box.conf[0]);d.results=[h];arr.detections.append(d)
        self.pub.publish(arr);out=self.bridge.cv2_to_imgmsg(result.plot(),'bgr8');out.header=msg.header;self.img.publish(out)
        self.timing.publish(String(data=json.dumps({'processing_ms':1000*(time.perf_counter()-t),'source_stamp':msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9})))
def main(args=None):
    rclpy.init(args=args);n=SemanticDetector()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
