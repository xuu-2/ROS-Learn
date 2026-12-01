#!/usr/bin/env python3
"""Shared ROS measurements. Truth is /gazebo/model_states, never AMCL/odom."""
import math,time,json,csv
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data, QoSProfile, DurabilityPolicy
from rclpy.action import ActionClient
from geometry_msgs.msg import Twist, PoseWithCovarianceStamped, PoseStamped
from gazebo_msgs.msg import ModelStates
from gazebo_msgs.srv import SetEntityState
from nav_msgs.msg import Odometry, Path as NavPath
from nav2_msgs.msg import ParticleCloud
from nav2_msgs.action import NavigateToPose
from sensor_msgs.msg import Image,CameraInfo
from rcl_interfaces.srv import SetParameters
from rclpy.parameter import Parameter
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'submission/data'
EVID=ROOT/'submission/evidence'
def yaw(q): return math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
def xyz(p): return (p.position.x,p.position.y,yaw(p.orientation))
def angle(x): return math.atan2(math.sin(x),math.cos(x))
def writecsv(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
class Lab(Node):
    def __init__(self):
        super().__init__('lab_measurements',parameter_overrides=[Parameter('use_sim_time',value=True)])
        self.truth=self.odom=self.amcl=self.particles=self.image=self.info=None
        self.trail=[];self.plans=[]
        self.create_subscription(ModelStates,'/gazebo/model_states',self.truth_cb,qos_profile_sensor_data)
        self.create_subscription(Odometry,'/odom',lambda m:setattr(self,'odom',m),qos_profile_sensor_data)
        self.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',lambda m:setattr(self,'amcl',m),QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(ParticleCloud,'/particle_cloud',lambda m:setattr(self,'particles',m),qos_profile_sensor_data)
        self.create_subscription(Image,'/camera/image_raw',lambda m:setattr(self,'image',m),qos_profile_sensor_data)
        self.create_subscription(CameraInfo,'/camera/camera_info',lambda m:setattr(self,'info',m),qos_profile_sensor_data)
        self.create_subscription(NavPath,'/plan',lambda m:self.plans.append([(p.pose.position.x,p.pose.position.y) for p in m.poses]),10)
        self.cmd=self.create_publisher(Twist,'/cmd_vel',10)
        self.initial=self.create_publisher(PoseWithCovarianceStamped,'/initialpose',10)
        self.act=ActionClient(self,NavigateToPose,'navigate_to_pose')
    def truth_cb(self,m):
        if 'waffle_pi' in m.name:
            self.truth=m.pose[m.name.index('waffle_pi')]
            self.trail.append((self.now(),*xyz(self.truth)))
    def now(self):return self.get_clock().now().nanoseconds/1e9
    def wait(self,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:rclpy.spin_once(self,timeout_sec=0.05)
    def future(self,f,timeout=15):
        end=time.monotonic()+timeout
        while not f.done() and time.monotonic()<end:rclpy.spin_once(self,timeout_sec=0.05)
        if not f.done():raise TimeoutError('ROS future')
        return f.result()
    def ready(self):
        end=time.monotonic()+40
        while (self.truth is None or self.odom is None) and time.monotonic()<end:self.wait(.1)
        if self.truth is None:raise RuntimeError('Missing Gazebo truth')
        self.wait(3)
    def initpose(self,x=-2.,y=-.5,a=0.,var=.03):
        m=PoseWithCovarianceStamped();m.header.frame_id='map';m.header.stamp=self.get_clock().now().to_msg()
        m.pose.pose.position.x=float(x);m.pose.pose.position.y=float(y)
        m.pose.pose.orientation.z=math.sin(a/2);m.pose.pose.orientation.w=math.cos(a/2)
        m.pose.covariance[0]=m.pose.covariance[7]=float(var);m.pose.covariance[35]=float(var)
        self.initial.publish(m);self.wait(.6);self.initial.publish(m);self.wait(.6)
    def move(self,v=0.,w=0.,duration=1.):
        t=self.now(); wall=time.monotonic()
        msg=Twist();msg.linear.x=float(v);msg.angular.z=float(w)
        while self.now()-t<duration and time.monotonic()-wall<duration*8+10:
            self.cmd.publish(msg);self.wait(.04)
        self.cmd.publish(Twist());self.wait(.2)
    def teleport(self,x=-2.,y=-.5,a=0.):
        c=self.create_client(SetEntityState,'/gazebo/set_entity_state')
        if not c.wait_for_service(timeout_sec=5):raise RuntimeError('No state service')
        m=SetEntityState.Request();m.state.name='waffle_pi';m.state.reference_frame='world'
        m.state.pose.position.x=float(x);m.state.pose.position.y=float(y);m.state.pose.position.z=.01
        m.state.pose.orientation.z=math.sin(a/2);m.state.pose.orientation.w=math.cos(a/2)
        self.cmd.publish(Twist());r=self.future(c.call_async(m));self.wait(1)
        if not r.success:raise RuntimeError('Teleport failed')
    def params(self,node,values):
        c=self.create_client(SetParameters,node+'/set_parameters')
        if not c.wait_for_service(timeout_sec=5):raise RuntimeError('No params '+node)
        req=SetParameters.Request();req.parameters=[Parameter(k,value=v).to_parameter_msg() for k,v in values.items()]
        results=self.future(c.call_async(req)).results
        if not all(r.successful for r in results):raise RuntimeError(str(results))
    def sample(self,name):
        self.wait(.3)
        if self.amcl is None:raise RuntimeError('Missing AMCL estimate')
        t=xyz(self.truth);a=xyz(self.amcl.pose.pose)
        return dict(point=name,sim_s=self.now(),true_x=t[0],true_y=t[1],true_yaw=t[2],amcl_x=a[0],amcl_y=a[1],amcl_yaw=a[2],position_error_m=math.hypot(t[0]-a[0],t[1]-a[1]),yaw_error_deg=abs(math.degrees(angle(t[2]-a[2]))))
    def cloud(self,name):
        if self.particles:
            p=[dict(x=v.pose.position.x,y=v.pose.position.y,yaw=yaw(v.pose.orientation),weight=v.weight) for v in self.particles.particles]
            (DATA/(name+'.json')).write_text(json.dumps(p))
    def goal(self,x,y,a=0.,timeout=100.):
        if not self.act.wait_for_server(timeout_sec=40):raise RuntimeError('Nav2 action unavailable')
        g=NavigateToPose.Goal();g.pose.header.frame_id='map';g.pose.header.stamp=self.get_clock().now().to_msg()
        g.pose.pose.position.x=float(x);g.pose.pose.position.y=float(y)
        g.pose.pose.orientation.z=math.sin(a/2);g.pose.pose.orientation.w=math.cos(a/2)
        t0=self.now();start=len(self.trail); feedback=[]
        handle=self.future(self.act.send_goal_async(g,feedback_callback=lambda m:feedback.append({'remaining':m.feedback.distance_remaining,'sim_s':self.now()})),20)
        if not handle.accepted:return dict(x=x,y=y,reached=False,status='rejected',time_s=0,path_m=0),feedback
        f=handle.get_result_async();wall=time.monotonic()
        while not f.done() and self.now()-t0<timeout and time.monotonic()-wall<timeout*5:
            self.wait(.1)
        if not f.done():
            self.future(handle.cancel_goal_async());self.wait(2)
        status=f.result().status if f.done() else 0
        trail=self.trail[start:];length=sum(math.hypot(b[1]-a[1],b[2]-a[2]) for a,b in zip(trail,trail[1:]))
        row=dict(x=x,y=y,reached=status==4,status=status,time_s=self.now()-t0,path_m=length)
        print(json.dumps(row),flush=True)
        return row,feedback
