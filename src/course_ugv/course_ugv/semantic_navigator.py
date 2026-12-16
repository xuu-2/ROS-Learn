"""Grounded command -> Nav2 approach -> fresh YOLO visual alignment -> verified stop/report."""
import json,math,time,uuid
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data,QoSProfile,DurabilityPolicy
from geometry_msgs.msg import Twist,PoseWithCovarianceStamped
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String,Empty
from nav2_msgs.action import NavigateToPose
from lifecycle_msgs.srv import GetState
from vision_msgs.msg import Detection2DArray
class SemanticNavigator(Node):
    def __init__(self):
        super().__init__('semantic_navigator')
        for k,v in {'stations_json':'{}','understanding_timeout':60.,'navigation_timeout':90.,'visual_timeout':25.,'detection_max_age':1.,'stop_area_ratio':.12,'stop_distance':.85,'align_tolerance':.10,'servo_speed':.06,'angular_gain':.7}.items():self.declare_parameter(k,v)
        self.cfg={k:self.get_parameter(k).value for k in ['understanding_timeout','navigation_timeout','visual_timeout','detection_max_age','stop_area_ratio','stop_distance','align_tolerance','servo_speed','angular_gain']}
        self.stations=json.loads(self.get_parameter('stations_json').value)
        self.state='IDLE';self.request_id=None;self.intent=None;self.goal_handle=None;self.sending=False;self.pose=None;self.scan=None;self.dets=None;self.stable=0;self.last_counted=None
        self.last_event_stamp=0.;self.command_wall=0.;self.phase_wall=time.monotonic();self.command_text='';self.nav_ready=False;self.life={};self.busy=set()
        self.vel=self.create_publisher(Twist,'/cmd_vel',10);self.req=self.create_publisher(String,'/semantic/request',10)
        self.events=self.create_publisher(String,'/semantic/events',10);self.reports=self.create_publisher(String,'/semantic/report',10)
        self.action=ActionClient(self,NavigateToPose,'/navigate_to_pose')
        self.lifecycle_clients={name:self.create_client(GetState,'/'+name+'/get_state') for name in ['bt_navigator','planner_server','controller_server']}
        self.create_subscription(String,'/semantic/command',self.command,10);self.create_subscription(Empty,'/semantic/cancel',lambda m:self.finish(False,'user_cancelled'),10)
        self.create_subscription(String,'/semantic/intent',self.parsed,10)
        self.create_subscription(Detection2DArray,'/semantic/detections',lambda m:setattr(self,'dets',m),10)
        self.create_subscription(LaserScan,'/scan',lambda m:setattr(self,'scan',m),qos_profile_sensor_data)
        self.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',lambda m:setattr(self,'pose',m),QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_timer(.1,self.tick);self.create_timer(1.,self.poll)
    def now(self):return self.get_clock().now().nanoseconds/1e9
    def stamp(self,msg):return msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9
    def emit(self,event,**kwargs):
        data={'stamp':self.now(),'request_id':self.request_id,'state':self.state,'event':event,**kwargs}
        self.events.publish(String(data=json.dumps(data,ensure_ascii=False)));self.get_logger().info(json.dumps(data,ensure_ascii=False))
    def poll(self):
        for name,c in self.lifecycle_clients.items():
            if name in self.busy or not c.service_is_ready():continue
            self.busy.add(name)
            def done(f,name=name):
                self.busy.discard(name)
                try:self.life[name]=f.result().current_state.id
                except Exception:self.life[name]=0
                self.nav_ready=all(self.life.get(n)==3 for n in self.lifecycle_clients)
            c.call_async(GetState.Request()).add_done_callback(done)
    def command(self,msg):
        if msg.data.strip() in ['停止','stop','取消']:
            self.finish(False,'user_cancelled');return
        if self.state not in ['IDLE','SUCCEEDED','FAILED']:
            self.emit('command_rejected_busy',text=msg.data);return
        self.request_id=uuid.uuid4().hex;self.command_text=msg.data;self.command_wall=self.phase_wall=time.monotonic();self.intent=None;self.stable=0
        visible=[]
        if self.dets is not None and self.now()-self.stamp(self.dets)<1:
            visible=sorted({d.results[0].hypothesis.class_id for d in self.dets.detections if d.results})
        self.state='UNDERSTANDING';self.emit('command_received',instruction=msg.data,visible_objects=visible)
        self.req.publish(String(data=json.dumps({'request_id':self.request_id,'instruction':msg.data,'visible_objects':visible},ensure_ascii=False)))
    def parsed(self,msg):
        try:data=json.loads(msg.data)
        except ValueError:return
        if data.get('request_id')!=self.request_id or self.state!='UNDERSTANDING':
            self.emit('late_or_unmatched_intent_ignored');return
        self.intent=data;cls=data.get('target_class');self.emit('language_resolved',intent=data)
        if cls not in self.stations:self.finish(False,'unsupported_or_ambiguous_intent');return
        self.state='WAIT_NAV';self.phase_wall=time.monotonic()
    def send(self):
        target=self.stations[self.intent['target_class']]['approach'];g=NavigateToPose.Goal()
        g.pose.header.frame_id='map';g.pose.header.stamp=self.get_clock().now().to_msg();g.pose.pose.position.x=float(target[0]);g.pose.pose.position.y=float(target[1])
        g.pose.pose.orientation.z=math.sin(target[2]/2);g.pose.pose.orientation.w=math.cos(target[2]/2)
        self.state='NAVIGATING';self.phase_wall=time.monotonic();self.sending=True;rid=self.request_id;self.emit('nav_goal_sent',target=target)
        self.action.send_goal_async(g).add_done_callback(lambda f:self.goal_accepted(f,rid))
    def goal_accepted(self,f,rid):
        h=f.result();self.sending=False
        if rid!=self.request_id or self.state!='NAVIGATING':
            if h.accepted:h.cancel_goal_async()
            return
        if not h.accepted:self.finish(False,'nav_goal_rejected');return
        self.goal_handle=h;h.get_result_async().add_done_callback(lambda f:self.nav_done(f,rid))
    def nav_done(self,f,rid):
        if rid!=self.request_id or self.state!='NAVIGATING':return
        self.goal_handle=None;status=f.result().status;self.emit('nav_goal_result',status=status)
        if status!=4:self.finish(False,'nav_failed');return
        self.state='VISUAL_ALIGN';self.phase_wall=time.monotonic();self.stable=0;self.vel.publish(Twist());self.emit('visual_confirmation_started')
    def finish(self,ok,reason):
        if self.goal_handle:self.goal_handle.cancel_goal_async();self.goal_handle=None
        self.vel.publish(Twist());self.state='SUCCEEDED' if ok else 'FAILED'
        payload={'request_id':self.request_id,'stamp':self.now(),'instruction':self.command_text,'target_class':self.intent.get('target_class') if self.intent else None,'success':ok,'reason':reason,'end_to_end_wall_s':time.monotonic()-self.command_wall if self.command_wall else 0.,'source':'local Qwen + actual Gazebo camera YOLO','coordinate_kind':'robot AMCL position'}
        if self.pose:
            p=self.pose.pose.pose;payload.update(robot_x=p.position.x,robot_y=p.position.y)
        self.reports.publish(String(data=json.dumps(payload,ensure_ascii=False)));self.emit('task_finished',report=payload)
    def tick(self):
        elapsed=time.monotonic()-self.phase_wall
        if self.state=='UNDERSTANDING' and elapsed>self.cfg['understanding_timeout']:self.finish(False,'language_timeout')
        elif self.state=='WAIT_NAV':
            if self.nav_ready and self.pose is not None and self.action.server_is_ready():self.send()
            elif elapsed>30:self.finish(False,'navigation_not_ready')
        elif self.state=='NAVIGATING' and elapsed>self.cfg['navigation_timeout']:self.finish(False,'navigation_timeout')
        elif self.state=='VISUAL_ALIGN':
            if elapsed>self.cfg['visual_timeout']:self.finish(False,'target_not_visually_confirmed');return
            if self.scan is None or self.now()-self.stamp(self.scan)>1.:
                self.vel.publish(Twist());return
            if self.dets is None or self.now()-self.stamp(self.dets)>self.cfg['detection_max_age']:
                self.vel.publish(Twist());self.stable=0;return
            cls=self.intent['target_class'];matches=[d for d in self.dets.detections if d.results and d.results[0].hypothesis.class_id==cls]
            if not matches:
                # Acquire the target using the semantic-map bearing and a bounded yaw sweep.
                # Translation remains zero until the requested class is actually detected.
                cmd=Twist()
                if self.pose:
                    p=self.pose.pose.pose;q=p.orientation
                    yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
                    target=self.stations[cls]['landmark']
                    desired=math.atan2(target[1]-p.position.y,target[0]-p.position.x)
                    err=math.atan2(math.sin(desired-yaw),math.cos(desired-yaw))
                    cmd.angular.z=max(-.3,min(.3,.8*err)) if abs(err)>.12 else .12*math.sin(elapsed*.7)
                self.vel.publish(cmd);self.stable=0;return
            d=max(matches,key=lambda d:d.bbox.size_x*d.bbox.size_y);e=(d.bbox.center.position.x-320.)/320.;area=d.bbox.size_x*d.bbox.size_y/(640*480)
            ranges=[r for i,r in enumerate(self.scan.ranges) if math.isfinite(r) and abs(self.scan.angle_min+i*self.scan.angle_increment)<.18]
            front=min(ranges) if ranges else float('inf')
            aligned=abs(e)<self.cfg['align_tolerance'];close=area>=self.cfg['stop_area_ratio'] or front<=self.cfg['stop_distance']
            stamp=self.stamp(self.dets)
            if stamp!=self.last_counted:
                self.stable=self.stable+1 if aligned and close else 0;self.last_counted=stamp
            if self.stable>=3:self.finish(True,'yolo_confirmed_aligned_and_near');return
            cmd=Twist();cmd.angular.z=max(-.35,min(.35,-self.cfg['angular_gain']*e))
            if aligned and not close and front>self.cfg['stop_distance']:cmd.linear.x=self.cfg['servo_speed']
            self.vel.publish(cmd)
            if self.now()-self.last_event_stamp>1.:
                self.emit('visual_servo',target=cls,error=e,area_ratio=area,front_range=front,linear=cmd.linear.x,angular=cmd.angular.z);self.last_event_stamp=self.now()
def main(args=None):
    rclpy.init(args=args);n=SemanticNavigator()
    try:rclpy.spin(n)
    except KeyboardInterrupt:n.finish(False,'shutdown')
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
