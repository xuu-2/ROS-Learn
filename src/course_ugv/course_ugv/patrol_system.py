"""Nonblocking FSM. Await actual Nav2 results; cancel, report, pause, retry same waypoint."""
import json,math,time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile,DurabilityPolicy
from nav2_msgs.action import NavigateToPose
from lifecycle_msgs.srv import GetState
from geometry_msgs.msg import PoseWithCovarianceStamped
from vision_msgs.msg import Detection2DArray
from std_msgs.msg import String
from .detector_tracker import unpack
class PatrolFSM(Node):
    def __init__(self,name='patrol_system',autotick=True):
        super().__init__(name)
        defaults={'waypoints':[-2.,.55,0.,-.55,.55,0.,-.55,-.55,0.,-2.,-.5,0.],
                  'loops':1,'react_seconds':3.,'target_classes':['person'],'use_tracking':True,
                  'detection_max_age':1.,'detection_timeout':3.,'report_cooldown':15.,
                  'waypoint_timeout':90.,'return_home':True,'home':[-2.,-.5,0.]}
        for k,v in defaults.items():self.declare_parameter(k,v)
        self.cfg={k:self.get_parameter(k).value for k in defaults}
        raw=self.cfg['waypoints']
        if len(raw)%3 or not raw:raise ValueError('waypoints must contain x,y,yaw triples')
        self.wps=[raw[i:i+3] for i in range(0,len(raw),3)]*self.cfg['loops']
        self.idx=0;self.state='IDLE';self.pending=None;self.active_event=None;self.pose=None
        self.goal_handle=None;self.sending=False;self.ticket=0;self.result=None;self.goal_started=0.
        self.cooldown_until=0.;self.pause_until=0.;self.last_detection=None;self.degraded=None
        self.cancel_reason=None;self.reports=0;self.home_done=False
        self.action=ActionClient(self,NavigateToPose,'/navigate_to_pose')
        self.nav_ready=False;self.lifecycle_states={};self.lifecycle_busy=set()
        self.lifecycle_clients={name:self.create_client(GetState,'/'+name+'/get_state') for name in ['bt_navigator','controller_server','planner_server']}
        self.create_timer(1.,self.poll_lifecycle)
        self.report_pub=self.create_publisher(String,'/report',10)
        self.event_pub=self.create_publisher(String,'/patrol/events',10)
        self.create_subscription(String,'/tracks',self.on_tracks,10)
        self.create_subscription(Detection2DArray,'/detections',self.on_raw,10)
        self.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',lambda m:setattr(self,'pose',m),QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        if autotick:self.timer=self.create_timer(.1,self.tick)
    def poll_lifecycle(self):
        for name,client in self.lifecycle_clients.items():
            if name not in self.lifecycle_busy and client.service_is_ready():
                self.lifecycle_busy.add(name)
                def done(f,name=name):
                    self.lifecycle_busy.discard(name)
                    try:self.lifecycle_states[name]=f.result().current_state.id
                    except Exception:self.lifecycle_states[name]=0
                    self.nav_ready=all(self.lifecycle_states.get(k)==3 for k in self.lifecycle_clients)
                client.call_async(GetState.Request()).add_done_callback(done)
    def now(self):return self.get_clock().now().nanoseconds/1e9
    def event(self,event,**kw):
        data={'stamp':self.now(),'event':event,'state':self.state,'waypoint':self.idx,**kw}
        self.event_pub.publish(String(data=json.dumps(data)));self.get_logger().info(json.dumps(data))
    def on_raw(self,msg):
        if self.cfg['use_tracking']:return
        stamp=msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9
        self.accept(stamp,[{'id':None,'confirmed':True,**d} for d in unpack(msg)])
    def on_tracks(self,msg):
        if not self.cfg['use_tracking']:return
        try:
            data=json.loads(msg.data);self.accept(data['stamp'],data['tracks'])
        except (ValueError,KeyError,TypeError):self.event('malformed_detection')
    def accept(self,stamp,tracks):
        age=self.now()-stamp
        if age>self.cfg['detection_max_age'] or age<-.2:
            self.event('stale_detection_rejected',age=age);return
        self.last_detection=self.now()
        hits=[t for t in tracks if t['confirmed'] and t['class'] in self.cfg['target_classes']]
        if hits and self.pending is None and self.now()>=self.cooldown_until and self.state not in ['DONE','REACT','CANCELING','RETURN']:
            self.pending={'detection_stamp':stamp,'tracks':hits}
    def anomaly(self):return self.nav_ready and self.pose is not None and self.pending is not None and self.state not in ['REACT','CANCELING','RETURN','DONE']
    def send(self,point,returning=False):
        if not self.nav_ready or self.sending or self.goal_handle is not None or not self.action.server_is_ready() or self.pose is None:return
        self.ticket+=1;ticket=self.ticket;self.sending=True
        g=NavigateToPose.Goal();g.pose.header.frame_id='map';g.pose.header.stamp=self.get_clock().now().to_msg()
        g.pose.pose.position.x=float(point[0]);g.pose.pose.position.y=float(point[1])
        g.pose.pose.orientation.z=math.sin(point[2]/2);g.pose.pose.orientation.w=math.cos(point[2]/2)
        self.state='RETURN' if returning else 'PATROL';self.goal_started=self.now();self.event('goal_sent',target=point)
        self.action.send_goal_async(g).add_done_callback(lambda f:self.accept_goal(f,ticket))
    def accept_goal(self,f,ticket):
        h=f.result();self.sending=False
        if ticket!=self.ticket:
            if h.accepted:h.cancel_goal_async()
            return
        if not h.accepted:self.event('goal_rejected');self.idx+=1;self.state='IDLE';return
        self.goal_handle=h;h.get_result_async().add_done_callback(lambda f:self.complete(f,ticket))
        if self.cancel_reason:h.cancel_goal_async()
    def complete(self,f,ticket):
        if ticket!=self.ticket:return
        result=f.result();self.goal_handle=None
        self.event('goal_result',status=result.status,elapsed=self.now()-self.goal_started)
        if self.cancel_reason=='anomaly':
            self.cancel_reason=None;self.publish_report();self.pause_until=self.now()+self.cfg['react_seconds'];self.state='REACT';self.event('reaction_started');return
        if self.cancel_reason=='timeout':
            self.cancel_reason=None;self.idx+=1;self.state='IDLE';return
        if self.state=='RETURN':
            self.home_done=result.status==4;self.state='DONE';self.event('mission_done',reports=self.reports,home_reached=self.home_done);return
        self.idx+=1;self.state='IDLE'
    def start_reaction(self):
        if not self.anomaly():return
        self.active_event=self.pending;self.pending=None;self.cancel_reason='anomaly';self.state='CANCELING';self.event('cancel_for_anomaly')
        if self.goal_handle:self.goal_handle.cancel_goal_async()
        elif not self.sending:
            self.cancel_reason=None;self.publish_report();self.pause_until=self.now()+self.cfg['react_seconds'];self.state='REACT';self.event('reaction_started')
    def publish_report(self):
        if self.pose is None:self.event('report_blocked_no_pose');return
        p=self.pose.pose.pose;payload={'stamp':self.now(),'detection_stamp':self.active_event['detection_stamp'],
            'classes':[t['class'] for t in self.active_event['tracks']],'track_ids':[t['id'] for t in self.active_event['tracks']],
            'robot_x':p.position.x,'robot_y':p.position.y,'robot_yaw':2*math.atan2(p.orientation.z,p.orientation.w),
            'waypoint_index':self.idx,'mode':self.get_name()}
        self.report_pub.publish(String(data=json.dumps(payload)));self.reports+=1;self.cooldown_until=self.now()+self.cfg['report_cooldown'];self.event('report_published',payload=payload)
    def housekeeping(self):
        offline=self.last_detection is None or self.now()-self.last_detection>self.cfg['detection_timeout']
        if offline!=self.degraded:
            self.degraded=offline;self.event('perception_offline_patrol_only' if offline else 'perception_restored')
        if self.pending and self.now()-self.pending['detection_stamp']>self.cfg['detection_max_age']:self.pending=None
        if self.state in ['PATROL','RETURN'] and self.now()-self.goal_started>self.cfg['waypoint_timeout']:
            self.cancel_reason='timeout';self.state='CANCELING';self.event('goal_timeout')
            if self.goal_handle:self.goal_handle.cancel_goal_async()
        if self.state=='REACT' and self.now()>=self.pause_until:self.state='IDLE';self.event('reaction_finished')
    def patrol(self):
        if self.state!='IDLE':return
        if self.idx<len(self.wps):self.send(self.wps[self.idx])
        elif self.cfg['return_home'] and not self.home_done:self.send(self.cfg['home'],returning=True)
        else:self.state='DONE';self.event('mission_done',reports=self.reports)
    def tick(self):
        self.housekeeping()
        if self.anomaly():self.start_reaction()
        self.patrol()
def main(args=None):
    rclpy.init(args=args);n=PatrolFSM()
    try:rclpy.spin(n)
    except KeyboardInterrupt:
        if n.goal_handle:n.goal_handle.cancel_goal_async()
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
