"""Repeatable end-to-end trials; reset is only before a mission, never during navigation."""
from support import *
from std_msgs.msg import String,Empty
from vision_msgs.msg import Detection2DArray
from cv_bridge import CvBridge
from PIL import Image as PILImage,ImageDraw,ImageFont
import cv2,argparse
ap=argparse.ArgumentParser();ap.add_argument('--repeats',type=int,default=1);ap.add_argument('--tag',default='integration');ap.add_argument('--video',action='store_true');args=ap.parse_args()
P=ROOT/'submission/project2';rclpy.init();n=Lab();n.ready()
reports=[];events=[];annot=[None];state=['准备'];command=[''];intent=[''];latest_det=[[]];frames=[0]
pub=n.create_publisher(String,'/semantic/command',10);cancel=n.create_publisher(Empty,'/semantic/cancel',10)
n.create_subscription(String,'/semantic/report',lambda m:reports.append(json.loads(m.data)),10)
def event(m):
 d=json.loads(m.data);events.append(d);state[0]=d['state']
 if d['event']=='language_resolved':intent[0]=d['intent']['raw_model_output']
n.create_subscription(String,'/semantic/events',event,10)
n.create_subscription(Image,'/semantic/detection_image',lambda m:annot.__setitem__(0,m),10)
n.create_subscription(Detection2DArray,'/semantic/detections',lambda m:latest_det.__setitem__(0,[{'class':d.results[0].hypothesis.class_id,'confidence':d.results[0].hypothesis.score} for d in m.detections if d.results]),10)
font_path='/mnt/c/Windows/Fonts/msyh.ttc' if Path('/mnt/c/Windows/Fonts/msyh.ttc').exists() else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=ImageFont.truetype(font_path,23);small=ImageFont.truetype(font_path,18)
bridge=CvBridge();writer=cv2.VideoWriter(str(P/f'evidence/{args.tag}_raw.avi'),cv2.VideoWriter_fourcc(*'MJPG'),5,(1280,720)) if args.video else None
stations=json.loads((P/'data/scene_manifest.json').read_text())['stations']
def draw():
 canvas=PILImage.new('RGB',(1280,720),'#101a2b');d=ImageDraw.Draw(canvas)
 d.text((24,15),'题目二：视觉语义导航 | 实时 ROS 数据',font=font,fill='white')
 if annot[0]:
  im=bridge.imgmsg_to_cv2(annot[0],'bgr8');canvas.paste(PILImage.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)),(20,75))
 d=ImageDraw.Draw(canvas);d.text((700,70),'地图与 Gazebo 真值轨迹',font=small,fill='white')
 def xy(x,y):return (960+x*52,320-y*52)
 d.rectangle([xy(-4.5,3.5),xy(4.5,-3.5)],outline='#95a6bb',width=2)
 d.rectangle([xy(-1.05,.4),xy(-.55,-.4)],fill='#666666')
 colors={'bottle':'#45d69e','chair':'#f3c057','person':'#67adff'}
 for cls,s in stations.items():
  x,y=xy(*s['landmark']);d.rectangle((x-3,y-25,x+3,y+25),fill=colors[cls]);d.text((x+8,y-8),cls,font=small,fill=colors[cls])
 points=[xy(t[1],t[2]) for t in n.trail[-5000:]]
 if len(points)>1:d.line(points,fill='#dd88ff',width=2)
 if n.truth:
  x,y,a=xyz(n.truth);px,py=xy(x,y);d.ellipse((px-7,py-7,px+7,py+7),fill='white');d.line((px,py,px+20*math.cos(a),py-20*math.sin(a)),fill='white',width=3)
 d.text((24,580),'指令：'+command[0],font=font,fill='white')
 d.text((24,620),'LLM 原始输出：'+intent[0]+'    状态：'+state[0],font=font,fill='#67d3ff')
 d.text((24,665),'仿真时钟 %.1fs | 案例场景：照片地标板；预置语义位置；已知几何地图'%n.now(),font=small,fill='#c2cad7')
 return cv2.cvtColor(__import__('numpy').array(canvas),cv2.COLOR_RGB2BGR)
last_frame=[0.]
def capture():
 if writer and time.monotonic()-last_frame[0]>=.2:
  writer.write(draw());frames[0]+=1;last_frame[0]=time.monotonic()
n.create_timer(.05,capture)
rows=[];cases=[('请前往那个饮料瓶。','bottle'),('请开到座椅前面。','chair'),('请到工作人员身边。','person')]
for repeat in range(args.repeats):
 for text,expected in cases:
  command[0]='重置初始位置（任务尚未开始）';state[0]='RESET';n.teleport();n.initpose();n.trail=[];n.wait(3)
  command[0]=text;intent[0]='等待模型';count=len(reports);start=time.monotonic();pub.publish(String(data=text))
  while len(reports)==count and time.monotonic()-start<165:n.wait(.05)
  if len(reports)==count:cancel.publish(Empty());n.wait(1)
  report=reports[-1] if len(reports)>count else {'success':False,'reason':'harness_timeout'}
  before=xyz(n.truth);n.wait(1);after=xyz(n.truth);dist=math.hypot(after[0]-stations[expected]['landmark'][0],after[1]-stations[expected]['landmark'][1])
  row={'repeat':repeat+1,'expected':expected,**report,'truth_x':after[0],'truth_y':after[1],'distance_to_target_m':dist,'stop_drift_m':math.hypot(after[0]-before[0],after[1]-before[1]),'actual_detections':latest_det[0]}
  row['verified_success']=bool(report['success'] and report.get('target_class')==expected and dist<=2 and row['stop_drift_m']<.03)
  rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
  cv2.imwrite(str(P/f'evidence/{args.tag}_{repeat+1}_{expected}.jpg'),draw())
  (P/f'data/{args.tag}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
  (P/f'data/{args.tag}_events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2));n.wait(2)
if writer:writer.release()
n.destroy_node();rclpy.shutdown()
