"""Local-only Windows camera calibration collector. Saves only accepted chessboard frames."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
import cv2,numpy as np,json,time,threading,queue
from PIL import Image,ImageTk
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'submission/data/real_camera'
EVID=ROOT/'submission/evidence/real_camera'
OUT.mkdir(parents=True,exist_ok=True);EVID.mkdir(parents=True,exist_ok=True)
statusfile=OUT/'capture_status.json'
def status(**v):
    statusfile.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
class Collector:
    def __init__(self):
        self.app=tk.Tk();self.app.title('ROS2 实验09 · 真实摄像头棋盘格标定')
        self.app.geometry('1160x820');self.app.protocol('WM_DELETE_WINDOW',self.close)
        self.cap=None;self.last=None;self.gray=None;self.corners=None;self.busy=False;self.samples=[];self.imgpoints=[];self.coverage=[]
        self.auto=False;self.lastsave=0.;self.lastdetect=0.;self.framecount=0;self.resultq=queue.Queue()
        ttk.Label(self.app,text='请用手机显示 9×7 个方格（8×6 内角点），让整块棋盘进入摄像头画面。',font=('Microsoft YaHei UI',13)).pack(pady=8)
        self.preview=ttk.Label(self.app);self.preview.pack()
        controls=ttk.Frame(self.app);controls.pack(pady=8)
        ttk.Label(controls,text='单格实际边长（毫米）：').pack(side='left')
        self.square=tk.StringVar(value='');ttk.Entry(controls,textvariable=self.square,width=10).pack(side='left',padx=5)
        self.btn=ttk.Button(controls,text='开始自动采集',command=self.toggle);self.btn.pack(side='left',padx=8)
        ttk.Button(controls,text='拍摄当前棋盘',command=lambda:self.save(force=True)).pack(side='left',padx=8)
        ttk.Button(controls,text='计算标定（至少15张）',command=self.calibrate).pack(side='left',padx=8)
        ttk.Button(controls,text='关闭摄像头',command=self.close).pack(side='left',padx=8)
        self.msg=tk.StringVar(value='正在连接 USB 摄像头……')
        ttk.Label(self.app,textvariable=self.msg,font=('Microsoft YaHei UI',12),wraplength=1100).pack(pady=8)
        ttk.Label(self.app,text='采集方法：改变手机位置、距离和倾斜角度；每个姿态停稳约一秒。保持图片缩放不变，避免反光和屏幕条纹。\n只保存成功识别棋盘格的画面，文件仅保存在本机。格子边长量好后再填，不能照填25毫米。',font=('Microsoft YaHei UI',10),justify='left').pack(pady=5)
        threading.Thread(target=self.open_camera,daemon=True).start()
        self.app.after(80,self.tick);self.app.mainloop()
    def open_camera(self):
        for backend in [cv2.CAP_DSHOW,cv2.CAP_MSMF]:
            cap=cv2.VideoCapture(0,backend)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)
                ok,frame=cap.read()
                if ok:
                    self.cap=cap;self.last=frame
                    status(state='preview_ready',width=int(cap.get(3)),height=int(cap.get(4)),saved=0,backend=backend)
                    return
            cap.release()
        self.resultq.put(('error','摄像头打开失败：请检查是否被其他软件占用。'));status(state='camera_open_failed')
    def detect(self,gray):
        try:
            small=cv2.resize(gray,None,fx=.5,fy=.5)
            ok,pts=cv2.findChessboardCorners(small,(8,6),cv2.CALIB_CB_ADAPTIVE_THRESH+cv2.CALIB_CB_NORMALIZE_IMAGE+cv2.CALIB_CB_FAST_CHECK)
            if ok:
                pts*=2.;pts=cv2.cornerSubPix(gray,pts,(7,7),(-1,-1),(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.01))
            self.resultq.put(('corners',(gray,pts if ok else None)))
        except Exception as e:self.resultq.put(('error',str(e)))
    def tick(self):
        try:
            while True:
                kind,value=self.resultq.get_nowait()
                if kind=='corners':
                    self.gray,self.corners=value;self.busy=False
                    if self.auto:self.save()
                elif kind=='calibrated':
                    self.busy=False;self.msg.set(value);messagebox.showinfo('标定结果已保存',value)
                else:self.msg.set(value);self.busy=False
        except queue.Empty:pass
        if self.cap is not None:
            ok,frame=self.cap.read()
            if ok:
                self.last=frame;display=frame.copy();now=time.monotonic()
                if not self.busy and now-self.lastdetect>.4:
                    self.busy=True;self.lastdetect=now
                    threading.Thread(target=self.detect,args=(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),),daemon=True).start()
                if self.corners is not None:cv2.drawChessboardCorners(display,(8,6),self.corners,True)
                cv2.putText(display,f'Accepted views: {len(self.samples)} | Board: '+('FOUND' if self.corners is not None else 'NOT FOUND'),(18,32),cv2.FONT_HERSHEY_SIMPLEX,.75,(0,255,0) if self.corners is not None else (0,180,255),2)
                hh,ww=display.shape[:2];display=cv2.resize(display,(min(1080,ww),int(hh*min(1080,ww)/ww)))
                photo=ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(display,cv2.COLOR_BGR2RGB)));self.preview.configure(image=photo);self.preview.image=photo
                self.framecount+=1
                if self.framecount==1:self.msg.set('摄像头已打开。把完整棋盘放进画面，识别后会显示彩色角点；准备好后点“开始自动采集”。')
        self.app.after(40,self.tick)
    def toggle(self):
        self.auto=not self.auto;self.btn.configure(text='暂停自动采集' if self.auto else '开始自动采集')
        self.msg.set('正在自动采集不同姿态。请改变位置、远近和角度，停稳后采集。' if self.auto else '已暂停采集。')
    def save(self,force=False):
        if self.corners is None or self.gray is None:
            if force:self.msg.set('还没识别到完整的8×6内角点，请调整棋盘。')
            return
        if time.monotonic()-self.lastsave<1.:return
        pts=self.corners.copy();hh,ww=self.gray.shape
        center=pts.reshape(-1,2).mean(axis=0)/[ww,hh]
        area=cv2.contourArea(cv2.convexHull(pts))/(ww*hh)
        edge=(pts[7,0]-pts[0,0]);ang=np.arctan2(edge[1],edge[0])
        feature=np.array([*center,np.sqrt(area),ang*.15])
        if not force and any(np.linalg.norm(feature-v)<.065 for v in self.coverage):return
        # Save the exact grayscale frame used to refine these corners.
        if cv2.Laplacian(self.gray,cv2.CV_64F).var()<25:
            self.msg.set('画面偏模糊，手机停稳后再采集。');return
        idx=len(self.samples)+1;filename=f'view_{time.time_ns()}_{idx:02d}.png'
        cv2.imwrite(str(OUT/filename),self.gray);self.samples.append(filename);self.imgpoints.append(pts);self.coverage.append(feature);self.lastsave=time.monotonic()
        np.savez(OUT/'corners_current_session.npz',image_points=np.array(self.imgpoints),image_size=np.array([ww,hh]))
        (OUT/'session.json').write_text(json.dumps(dict(pattern_inner_corners=[8,6],image_size=[ww,hh],files=self.samples),ensure_ascii=False,indent=2),encoding='utf-8')
        status(state='collecting',width=ww,height=hh,saved=idx)
        self.msg.set(f'已采集 {idx} 张不同姿态。建议20–30张，至少15张；记得覆盖中心、四角和不同倾斜角度。')
    def calibrate(self):
        if len(self.imgpoints)<15:self.msg.set('至少需要15张有效不同姿态的棋盘图像。');return
        try:
            mm=float(self.square.get());assert 0<mm<1000
        except Exception:self.msg.set('请先量好并填写屏幕上单个方格的实际边长，单位毫米。');return
        self.auto=False;self.btn.configure(text='开始自动采集')
        obj=np.zeros((8*6,3),np.float32);obj[:,:2]=np.mgrid[0:8,0:6].T.reshape(-1,2)*(mm/1000)
        size=(self.gray.shape[1],self.gray.shape[0])
        rms,k,d,rv,tv=cv2.calibrateCamera([obj.copy() for _ in self.imgpoints],self.imgpoints,size,None,None)
        per=[]
        for pts,r,t in zip(self.imgpoints,rv,tv):
            proj,_=cv2.projectPoints(obj,r,t,k,d);per.append(float(np.sqrt(np.mean(np.sum((pts-proj)**2,axis=2)))))
        result=dict(camera='USB2.0 HD UVC WebCam',pattern_inner_corners=[8,6],square_size_m=mm/1000,image_width=size[0],image_height=size[1],rms_reprojection_px=float(rms),K=k.tolist(),D=d.ravel().tolist(),per_view_rmse_px=per,source_images=self.samples)
        (OUT/'calibration_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        np.savez(OUT/'calibration_result.npz',K=k,D=d,rvecs=np.array(rv),tvecs=np.array(tv))
        preview=cv2.cvtColor(self.gray,cv2.COLOR_GRAY2BGR);cv2.drawChessboardCorners(preview,(8,6),self.imgpoints[-1],True)
        cv2.imwrite(str(EVID/'detected_corners.png'),preview);cv2.imwrite(str(EVID/'undistorted.png'),cv2.undistort(self.gray,k,d))
        status(state='calibrated',saved=len(self.samples),rms_reprojection_px=float(rms))
        self.msg.set(f'已保存标定结果：{len(self.samples)}张，重投影RMS={rms:.3f}像素。请保持窗口，回聊天告诉我“采好了”，我再检查覆盖与误差并更新作业。')
    def close(self):
        if self.cap is not None:self.cap.release()
        self.app.destroy()
if __name__=='__main__':Collector()
