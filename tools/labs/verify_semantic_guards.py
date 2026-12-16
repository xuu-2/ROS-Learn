"""Live ROS guard checks; protocol injection is labelled separately from model accuracy."""
from support import *
from std_msgs.msg import String,Empty
P=ROOT/'submission/project2';rclpy.init();n=Lab();n.ready();events=[];reports=[]
n.create_subscription(String,'/semantic/events',lambda m:events.append(json.loads(m.data)),10)
n.create_subscription(String,'/semantic/report',lambda m:reports.append(json.loads(m.data)),10)
pub=n.create_publisher(String,'/semantic/command',10);intent=n.create_publisher(String,'/semantic/intent',10)
def until(pred,seconds=20):
 end=time.monotonic()+seconds
 while not pred() and time.monotonic()<end:n.wait(.05)
 return bool(pred())
n.wait(1);rows=[]
# A real unsupported language input: no navigation should be requested.
start=len(events);count=len(reports);before=xyz(n.truth);pub.publish(String(data='去找冰箱。'));arrived=until(lambda:len(reports)>count)
after=xyz(n.truth);drift=math.hypot(after[0]-before[0],after[1]-before[1]);part=events[start:]
rows.append({'case':'unsupported_instruction','real_model':True,'passed':arrived and not reports[-1]['success'] and reports[-1]['reason']=='unsupported_or_ambiguous_intent' and not any(e['event']=='nav_goal_sent' for e in part) and drift<.02,'drift_m':drift,'events':part})
# An unmatched protocol packet must leave the controller idle and emit an ignore event.
start=len(events);count=len(reports);intent.publish(String(data=json.dumps({'request_id':'deliberately_wrong_id','target_class':'bottle'})));n.wait(1)
rows.append({'case':'unmatched_intent_packet','protocol_injection':True,'passed':len(reports)==count and any(e['event']=='late_or_unmatched_intent_ignored' for e in events[start:]),'events':events[start:]})
# Busy request followed by the text emergency-stop path, while Nav2 is actually active.
start=len(events);count=len(reports);pub.publish(String(data='请前往那个饮料瓶。'))
active=until(lambda:any(e['event']=='nav_goal_sent' for e in events[start:]),25)
pub.publish(String(data='请开到座椅前面。'));n.wait(.3);pub.publish(String(data='停止'));stopped=until(lambda:len(reports)>count,10);n.wait(1)
before=xyz(n.truth);n.wait(1);after=xyz(n.truth);drift=math.hypot(after[0]-before[0],after[1]-before[1])
part=events[start:];rows.append({'case':'busy_rejected_and_stop_during_navigation','passed':active and stopped and reports[-1]['reason']=='user_cancelled' and any(e['event']=='command_rejected_busy' for e in part) and drift<.02,'settled_one_second_drift_m':drift,'events':part})
(P/'data/guard_checks.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
print(json.dumps([{'case':r['case'],'passed':r['passed']} for r in rows],ensure_ascii=False),flush=True)
n.destroy_node();rclpy.shutdown()
