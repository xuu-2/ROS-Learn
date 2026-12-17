"""Actual ROS packet-age/class fault injection + independent AMCL relocation trial."""
from support import *
import sys,subprocess,os,signal
from std_msgs.msg import String
from vision_msgs.msg import Detection2DArray,Detection2D,ObjectHypothesisWithPose
from action_msgs.srv import CancelGoal
F=ROOT/'submission/final';D=F/'data';L=F/'logs'
rclpy.init();n=Lab();n.ready();events=[];reports=[]
n.create_subscription(String,'/patrol/events',lambda m:events.append(json.loads(m.data)),10)
n.create_subscription(String,'/report',lambda m:reports.append(json.loads(m.data)),10)
pub=n.create_publisher(Detection2DArray,'/detections',10)
log=open(L/'packet_fault_decision.log','w')
p=subprocess.Popen([sys.executable,'-m','course_ugv.patrol_system','--ros-args','--params-file',str(ROOT/'src/course_ugv/config/inspection.yaml'),'-p','use_tracking:=false'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
def send(cls,age):
    m=Detection2DArray();stamp=n.now()-age;m.header.stamp.sec=int(stamp);m.header.stamp.nanosec=int((stamp-int(stamp))*1e9);m.header.frame_id='explicit_fault_injection'
    d=Detection2D();d.header=m.header;d.bbox.center.position.x=320.;d.bbox.center.position.y=240.;d.bbox.size_x=100.;d.bbox.size_y=100.
    h=ObjectHypothesisWithPose();h.hypothesis.class_id=cls;h.hypothesis.score=.9;d.results=[h];m.detections=[d];pub.publish(m);n.wait(.5)
try:
    n.wait(3)
    for _ in range(3):send('blue_target',10.)
    stale_reports=len(reports);stale_rejected=sum(e['event']=='stale_detection_rejected' for e in events)
    for _ in range(3):send('cat',0.)
    ignored_reports=len(reports)
    for _ in range(3):send('blue_target',0.)
    n.wait(3);fresh_reports=len(reports)
finally:
    os.killpg(p.pid,signal.SIGINT);p.wait(timeout=10);log.close()
    c=n.create_client(CancelGoal,'/navigate_to_pose/_action/cancel_goal')
    if c.wait_for_service(timeout_sec=5):n.future(c.call_async(CancelGoal.Request()))
    n.wait(1)
(D/'packet_faults.json').write_text(json.dumps({'source':'explicit ROS detection injection, not camera evaluation','stale_messages_rejected':stale_rejected,'reports_after_stale':stale_reports,'reports_after_ignored_class':ignored_reports,'reports_after_fresh_target':fresh_reports,'events':events,'reports':reports},indent=2))
assert stale_rejected>=1 and stale_reports==0 and ignored_reports==0 and fresh_reports>=1
n.teleport();n.initpose();n.move(w=.3,duration=4)
before=n.sample('correct');n.initpose(x=-1.4,y=-.2,a=.5,var=.3);n.wait(1);wrong=n.sample('wrong_initial')
n.move(w=.45,duration=4*math.pi/.45);n.wait(1);after=n.sample('two_turns')
writecsv(D/'relocation_fault.csv',[before,wrong,after])
n.initpose(*xyz(n.truth),var=.02)
print('Packet guards passed; relocation',wrong['position_error_m'],'->',after['position_error_m'])
n.destroy_node();rclpy.shutdown()
