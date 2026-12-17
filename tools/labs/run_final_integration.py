"""Real Gazebo-camera integration experiments; every goal result and report is retained."""
from support import *
import sys,os,signal,subprocess
from gazebo_msgs.srv import SpawnEntity,DeleteEntity
from std_msgs.msg import String
from vision_msgs.msg import Detection2DArray
from cv_bridge import CvBridge
import cv2,numpy as np
FINAL=ROOT/'submission/final';LOG=FINAL/'logs';FD=FINAL/'data';FE=FINAL/'evidence'
class Monitor(Lab):
    def __init__(self):
        super().__init__();self.events=[];self.reports=[];self.tracks={'tracks':[]};self.dets=None;self.timings=[];self.tree=''
        self.bridge=CvBridge();self.video=None;self.frames_written=0;self.video_start=time.monotonic();self.next_video=0.;self.runname='starting';self.samples=[];self.sample_next=0.
        self.map=cv2.imread(str(ROOT/'maps/map.pgm'));self.meta=__import__('yaml').safe_load((ROOT/'maps/map.yaml').read_text())
        self.event_pub=self.create_publisher(String,'/patrol/events',10)
        self.create_subscription(String,'/patrol/events',lambda m:self.events.append(json.loads(m.data)),10)
        self.create_subscription(String,'/report',lambda m:self.reports.append(json.loads(m.data)),10)
        self.create_subscription(String,'/tracks',lambda m:setattr(self,'tracks',json.loads(m.data)),10)
        self.create_subscription(Detection2DArray,'/detections',lambda m:setattr(self,'dets',m),10)
        self.create_subscription(String,'/perception/timing',lambda m:self.timings.append(float(m.data)),10)
        self.create_subscription(String,'/patrol/tree',lambda m:setattr(self,'tree',m.data),10)
        self.create_timer(.2,self.render)
    def render(self):
        if self.truth is None:return
        canvas=np.full((720,1280,3),25,np.uint8)
        m=cv2.resize(self.map,(580,580),interpolation=cv2.INTER_NEAREST);canvas[60:640,10:590]=m
        oh,ow=self.map.shape[:2];ox,oy,_=self.meta['origin'];res=self.meta['resolution']
        def pixel(x,y):return (int(10+(x-ox)/res/ow*580),int(60+(oh-(y-oy)/res)/oh*580))
        for x,y in [(-2.,.55),(-.55,.55),(-.55,-.55),(-2.,-.5)]:cv2.circle(canvas,pixel(x,y),5,(0,0,240),-1)
        tr=self.trail[-2000:]
        if len(tr)>1:cv2.polylines(canvas,[np.array([pixel(v[1],v[2]) for v in tr],np.int32)],False,(220,100,10),2)
        x,y,a=xyz(self.truth);p=pixel(x,y);cv2.circle(canvas,p,9,(20,20,240),-1)
        cv2.arrowedLine(canvas,p,pixel(x+.3*math.cos(a),y+.3*math.sin(a)),(20,20,240),3)
        if self.image:
            frame=self.bridge.imgmsg_to_cv2(self.image,'bgr8').copy()
            for t in self.tracks.get('tracks',[]):
                x1=int(t['cx']-t['width']/2);y1=int(t['cy']-t['height']/2)
                cv2.rectangle(frame,(x1,y1),(int(x1+t['width']),int(y1+t['height'])),(0,255,0),2)
                cv2.putText(frame,f"ID {t['id']} "+('CONFIRMED' if t['confirmed'] else 'candidate'),(max(0,x1),max(18,y1)),0,.5,(0,255,0),1)
            canvas[60:540,620:1260]=cv2.resize(frame,(640,480))
        lines=[f'LIVE ROS telemetry | {self.runname}',f'Simulation time {self.now():.1f}s | pose {x:.2f},{y:.2f}',
               f'Reports: {len(self.reports)} | real camera HSV -> tracker -> decision -> Nav2']
        for i,line in enumerate(lines):cv2.putText(canvas,line,(15,25+i*20),0,.55,(230,230,230),1)
        for i,e in enumerate(self.events[-7:]):
            cv2.putText(canvas,f"{e['stamp']:.1f} {e['state']}: {e['event']}",(620,565+i*20),0,.48,(150,240,180),1)
        if self.video is None:
            self.video=cv2.VideoWriter(str(FE/('live_enhanced_raw.mp4' if '--enhanced-only' in sys.argv else ('live_bt_raw.mp4' if '--bt-only' in sys.argv else 'live_demo_raw.mp4'))),cv2.VideoWriter_fourcc(*'mp4v'),5.,(1280,720))
            if not self.video.isOpened():raise RuntimeError('Video encoder unavailable')
        if self.frames_written<1000:self.video.write(canvas);self.frames_written+=1
        if len(self.events)%10==0:cv2.imwrite(str(FE/'live_dashboard.png'),canvas)
        if self.image and self.runname=='fsm_stable_1' and self.now()>=self.sample_next and len(self.samples)<35:
            idx=len(self.samples);imgpath=f'lab11_frame_{idx:02d}.jpg'
            cv2.imwrite(str(FD/imgpath),self.bridge.imgmsg_to_cv2(self.image,'bgr8'))
            self.samples.append({'frame':idx,'stamp':self.now(),'image':imgpath,'tracks':self.tracks.get('tracks',[]),'robot_pose':xyz(self.truth)})
            self.sample_next=self.now()+1.
    def target(self,present):
        if present:
            c=self.create_client(SpawnEntity,'/spawn_entity');assert c.wait_for_service(timeout_sec=10)
            q=SpawnEntity.Request();q.name='final_blue_target';q.xml="""<sdf version='1.6'><model name='final_blue_target'><static>true</static><pose>-0.9 -0.5 0.35 0 0 0</pose><link name='target'><visual name='blue'><geometry><box><size>0.25 0.35 0.7</size></box></geometry><material><ambient>0 0 1 1</ambient><diffuse>0 0 1 1</diffuse></material></visual></link></model></sdf>"""
        else:
            c=self.create_client(DeleteEntity,'/delete_entity');assert c.wait_for_service(timeout_sec=10);q=DeleteEntity.Request();q.name='final_blue_target'
        res=self.future(c.call_async(q));self.destroy_client(c);return res
def start(module,name,tracking=True):
    f=open(LOG/(name+'.log'),'w')
    cmd=[sys.executable,'-m','course_ugv.'+module,'--ros-args','--params-file',str(ROOT/('src/course_ugv/config/inspection_enhanced.yaml' if '--enhanced-only' in sys.argv else 'src/course_ugv/config/inspection.yaml'))]
    if module in ['patrol_system','bt_park']:cmd+=['-p','use_tracking:='+str(tracking).lower()]
    return subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,start_new_session=True),f
def stop(pair):
    p,f=pair
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
    f.close()
if __name__=='__main__':
    rclpy.init();n=Monitor();n.ready();vision=start('color_perception','color_perception');tracker=start('detector_tracker','tracker')
    runs=[];bag=None
    try:
        for kind,tracking,count in ([('fsm_enhanced',True,1)] if '--enhanced-only' in sys.argv else [('bt_stable',True,1)] if '--bt-only' in sys.argv else [('fsm_stable',True,3),('fsm_raw',False,3),('bt_stable',True,1)]):
            for rep in range(1,count+1):
                name=f'{kind}_{rep}';n.runname=name;n.target(False);n.teleport();n.initpose();n.wait(2)
                n.events=[];n.reports=[];n.trail=[];n.tree='';n.dets=None;n.samples=n.samples
                state=start('bt_park' if kind=='bt_stable' else 'patrol_system',name,tracking)
                t0=n.now();wall=time.monotonic();spawned=False;killed=False;restored=False;stale=False;badpose=False;bagstop=False
                if name=='fsm_stable_1':
                    oldbag=FD/'camera_sequence'
                    if oldbag.exists():oldbag.rename(FD/('camera_sequence_failed_'+str(time.time_ns())))
                    bf=open(LOG/'rosbag_record.log','w')
                    bag=(subprocess.Popen(['ros2','bag','record','--compression-mode','file','--compression-format','zstd','-o',str(FD/'camera_sequence'),'/camera/image_raw','/odom','/detections','/tracks','/report','/patrol/events'],stdout=bf,stderr=subprocess.STDOUT,start_new_session=True),bf)
                while n.now()-t0<200 and time.monotonic()-wall<500:
                    n.wait(.05)
                    if not spawned and any(e['event']=='goal_sent' for e in n.events) and n.now()-t0>3:
                        n.target(True);spawned=True
                    if bag and n.now()-t0>34:
                        stop(bag);bag=None;bagstop=True
                    # Explicit faults only in BT run, after the normal path has been tested.
                    if kind=='bt_stable' and n.now()-t0>12 and not killed:
                        stop(vision);killed=True;n.event_pub.publish(String(data=json.dumps({'stamp':n.now(),'event':'INJECT_detector_process_killed','state':'TEST','waypoint':-1})))
                    if kind=='bt_stable' and killed and not restored and n.now()-t0>20:
                        vision=start('color_perception','color_perception_restored');restored=True
                    if any(e['event']=='mission_done' for e in n.events):break
                    if state[0].poll() is not None:raise RuntimeError('Decision process exited unexpectedly: '+name)
                stop(state)
                rr={'name':name,'tracking':tracking,'elapsed_sim_s':n.now()-t0,'done':any(e['event']=='mission_done' for e in n.events),'events':n.events,'reports':n.reports,'trajectory':n.trail,'tree':n.tree}
                (FD/(name+'.json')).write_text(json.dumps(rr,indent=2))
                if n.samples:(FD/'lab11_camera_samples.json').write_text(json.dumps(n.samples,indent=2))
                runs.append({k:rr[k] for k in ['name','tracking','elapsed_sim_s','done']});print(runs[-1],flush=True)
                if not rr['done']:raise RuntimeError('Mission timeout: '+name)
        (FD/'integration_summary.json').write_text(json.dumps(runs,indent=2))
    finally:
        if bag:stop(bag)
        stop(vision);stop(tracker)
        if n.video:n.video.release()
        (FD/'vision_processing_ms.json').write_text(json.dumps(n.timings))
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
