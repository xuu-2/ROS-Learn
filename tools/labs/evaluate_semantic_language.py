"""Measured model-only holdout evaluation, independent of the navigation controller."""
from support import *
from std_msgs.msg import String
P=ROOT/'submission/project2'
cases=[('请前往那个饮料瓶。','bottle'),('导航到瓶子旁边。','bottle'),('去找水瓶。','bottle'),('请开到座椅前面。','chair'),('到椅子旁停下。','chair'),('我想去那把椅子那里。','chair'),('请到工作人员身边。','person'),('靠近前面的人。','person'),('去找那个人。','person'),('去找冰箱。','unknown'),('到那边去。','ambiguous'),('不要去椅子，去瓶子。','bottle'),('先看瓶子，最后到人旁边。','person'),('去苹果那里。','unknown'),('去瓶子还是椅子？','ambiguous')]
rclpy.init();n=Lab();out={};pub=n.create_publisher(String,'/semantic/request',10)
def cb(m):
    d=json.loads(m.data);out[d.get('request_id')]=d
n.create_subscription(String,'/semantic/intent',cb,10);n.wait(2);rows=[]
for i,(text,expected) in enumerate(cases):
    rid='eval-holdout-'+str(i);pub.publish(String(data=json.dumps({'request_id':rid,'instruction':text},ensure_ascii=False)));end=time.monotonic()+60
    while rid not in out and time.monotonic()<end:n.wait(.1)
    d=out.get(rid,{'target_class':'timeout'});row={'instruction':text,'expected':expected,**d,'correct':d['target_class']==expected};rows.append(row)
    (P/'data/language_holdout.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps(row,ensure_ascii=False),flush=True)
n.destroy_node();rclpy.shutdown()
