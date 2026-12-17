"""Class-aware one-to-one nearest-centre tracker; confirms consecutive detections."""
import json,math
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from vision_msgs.msg import Detection2DArray
class TrackerCore:
    def __init__(self,radius=80.,max_lost=10,min_hits=3,immediate_area_px=0.):
        self.radius=radius;self.max_lost=max_lost;self.min_hits=min_hits;self.immediate_area_px=immediate_area_px;self.tracks={};self.next_id=0
    def update(self,detections):
        pairs=[]
        for i,d in enumerate(detections):
            for tid,t in self.tracks.items():
                dist=math.hypot(d['cx']-t['cx'],d['cy']-t['cy'])
                if d['class']==t['class'] and dist<self.radius:pairs.append((dist,tid,i))
        used_t=set();used_d=set();matches=[]
        for _,tid,i in sorted(pairs):
            if tid not in used_t and i not in used_d:
                used_t.add(tid);used_d.add(i);matches.append((tid,i))
        for i,d in enumerate(detections):
            if i not in used_d:
                tid=self.next_id;self.next_id+=1;self.tracks[tid]={'hits':0,'lost':0};matches.append((tid,i));used_t.add(tid)
        for tid in list(self.tracks):
            if tid not in used_t:
                self.tracks[tid]['lost']+=1;self.tracks[tid]['hits']=0
                if self.tracks[tid]['lost']>self.max_lost:del self.tracks[tid]
        output=[]
        for tid,i in matches:
            t=self.tracks[tid];t.update(detections[i]);t['hits']+=1;t['lost']=0
            output.append({'id':tid,**t,'confirmed':(t['hits']>=self.min_hits or (self.immediate_area_px>0 and t['width']*t['height']>=self.immediate_area_px))})
        return output
def unpack(msg):
    return [dict(cx=d.bbox.center.position.x,cy=d.bbox.center.position.y,
                 width=d.bbox.size_x,height=d.bbox.size_y,
                 **{'class':d.results[0].hypothesis.class_id,'score':d.results[0].hypothesis.score})
            for d in msg.detections if d.results]
class MiniTracker(Node):
    def __init__(self):
        super().__init__('mini_tracker')
        for k,v in {'radius_px':80.,'max_lost':10,'min_hits':3,'immediate_area_px':0.}.items():self.declare_parameter(k,v)
        self.core=TrackerCore(self.get_parameter('radius_px').value,self.get_parameter('max_lost').value,self.get_parameter('min_hits').value,self.get_parameter('immediate_area_px').value)
        self.pub=self.create_publisher(String,'/tracks',10)
        self.sub=self.create_subscription(Detection2DArray,'/detections',self.cb,10)
    def cb(self,msg):
        stamp=msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9
        payload={'stamp':stamp,'frame_id':msg.header.frame_id,'tracks':self.core.update(unpack(msg))}
        self.pub.publish(String(data=json.dumps(payload)))
def main(args=None):
    rclpy.init(args=args);n=MiniTracker()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
