"""Local capture for an 11 by 8 ChArUco board, 15 mm squares, 11 mm markers."""
from pathlib import Path
import cv2 as cv
import numpy as np
import json, time
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'submission/data/real_camera'
RUN = DATA/('charuco_'+time.strftime('%Y%m%d_%H%M%S'))
A = cv.aruco

def write_json(p, obj):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False), encoding='utf8')
    tmp.replace(p)

class BoardFinder:
    def __init__(self):
        self.shape = (11, 8)
        self.offset = 0
        self.legacy = True
        self.lock = 'DICT_4X4_1000'
        dictionary = A.getPredefinedDictionary(A.DICT_4X4_1000)
        self.board = A.CharucoBoard(self.shape, .015, .011, dictionary)
        self.board.setLegacyPattern(True)
        self.detector = A.CharucoDetector(self.board)

    def detect(self, g):
        pts, ids, mc, _ = self.detector.detectBoard(g)
        if ids is None or len(ids) < 10:
            return None, len(mc)
        obj = self.board.getChessboardCorners()[ids.ravel()]
        h, inliers = cv.findHomography(obj[:, :2], pts.reshape(-1, 2), cv.RANSAC, 3.)
        if h is None or inliers.sum() < .8 * len(ids):
            return None, len(mc)
        quad = np.float32([[[0, 0], [.165, 0], [.165, .120], [0, .120]]])
        return (pts, ids, cv.perspectiveTransform(quad, h)[0]), len(mc)

def main():
    RUN.mkdir(parents=True)
    write_json(DATA/'charuco_active.json',{'run':RUN.name})
    root=tk.Tk()
    root.title('实验 09   |   ChArUco  实拍标定')
    root.geometry('990x715')
    root.configure(bg='#122334')
    def label(s,size,fg='white'):
        w=tk.Label(root,text=s,bg='#122334',fg=fg,font=('Microsoft YaHei UI',size,'bold'),anchor='w')
        w.pack(fill='x',padx=16,pady=4)
        return w
    headline=label('正在连接笔记本摄像头…',15)
    preview=tk.Label(root,bg='#122334')
    preview.pack()
    hint=label('将整张纸举至镜头前，保持平整，稍停 1 秒。',12,'#91e1be')
    sub=label('11×8 格    |    方格 15 mm    |    标记 11 mm    |    仅在本机保存有效画面',10)
    ctrl=ttk.Frame(root);ctrl.pack(pady=3)
    active=True
    def toggle():
        nonlocal active
        active=not active
        pause.config(text='暂停采集' if active else '继续采集')
    pause=ttk.Button(ctrl,text='暂停采集',command=toggle);pause.pack(side='left',padx=12)
    ttk.Button(ctrl,text='结束采集并保存',command=root.destroy).pack(side='left',padx=12)
    root.update()
    cap=cv.VideoCapture(0,cv.CAP_DSHOW)
    if not cap.isOpened():cap=cv.VideoCapture(0,cv.CAP_MSMF)
    cap.set(3,1280);cap.set(4,720)
    finder=BoardFinder()
    saved=[];features=[];prev=None;lastsave=0.;laststatus=0.;start=time.monotonic()
    state={}
    def tick():
        nonlocal lastsave,prev,laststatus,active
        now=time.monotonic()
        if (RUN/'stop').exists() or now-start>900:
            root.destroy();return
        ok,frame=cap.read()
        if not ok:
            headline.config(text='摄像头暂时无法读取，请检查是否被占用')
            write_json(RUN/'status.json',{'state':'no_frame','saved':len(saved)})
            root.after(700,tick);return
        g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        H,W=g.shape;result,nmarkers=finder.detect(g)
        count=0;note='请将棋盘靠近镜头，完整入镜，避免反光。'
        if result is None:prev=None
        else:
            pts,ids,quad=result
            count=len(ids)
            A.drawDetectedCornersCharuco(frame,pts,ids)
            cv.polylines(frame,[np.int32(quad)],True,(20,235,136),2)
            feat=quad/[W,H]
            motion=np.inf if prev is None else np.linalg.norm(feat-prev,axis=1).mean()
            prev=feat
            different=all(np.linalg.norm(feat-v,axis=1).mean()>.058 for v in features)
            if count<32:note='请把纸稍微靠近或转正，尽量让四边都入镜。'
            elif motion>.013:note='请停稳约一秒。'
            elif not different:note='已拍过这个角度。换到四角、改变距离，或向左、右、上、下倾斜。'
            elif active and now-lastsave>1.1:
                name=f'view_{len(saved)+1:03}.png'
                if not cv.imwrite(str(RUN/name),g):raise IOError(name)
                saved.append(dict(file=name,ids=ids.ravel().tolist(),points=pts.reshape(-1,2).tolist(),quad=quad.tolist()))
                features.append(feat);lastsave=now
                write_json(RUN/'views.json',dict(squares=list(finder.shape),legacy=finder.legacy,first_marker=finder.offset,square_mm=15,marker_mm=11,dictionary=finder.lock,size=[W,H],views=saved))
                note='采集成功，换个位置或倾斜角度。'
            else:note='已识别，保持平稳。'
        if len(saved)>=24:
            root.destroy();return
        if not active:note='采集暂停，点击下方按钮继续。'
        headline.config(text=f'已采集 {len(saved)} / 24     检出角点 {count} / 70     '+('自动采集中' if active else '已暂停'))
        hint.config(text=note)
        if now-laststatus>.65:
            state.update(state='active' if active else 'paused',size=[W,H],saved=len(saved),dictionary=finder.lock,corners=count,markers=nmarkers,hint=note)
            write_json(RUN/'status.json',state);laststatus=now
        rgb=cv.cvtColor(cv.resize(frame,(928,522)),cv.COLOR_BGR2RGB)
        img=ImageTk.PhotoImage(Image.fromarray(rgb))
        preview.configure(image=img);preview.image=img
        root.after(55,tick)
    try:
        root.after(1,tick);root.mainloop()
    finally:
        cap.release()
        state.update(state='closed',saved=len(saved))
        write_json(RUN/'status.json',state)
if __name__=='__main__':main()
