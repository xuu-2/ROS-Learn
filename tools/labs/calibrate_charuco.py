"""Fit the measured 11 x 8 ChArUco print. Export numeric data only, no camera frames."""
from pathlib import Path
import argparse
import json
import cv2 as cv
import numpy as np
import yaml
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from capture_charuco import BoardFinder

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / 'submission/data/real_camera'
DEFAULT = ROOT / 'submission/lab09-calibration'

def extract(folder):
    finder = BoardFinder()
    samples = []
    size = None
    for file in sorted(folder.glob('view_*.png')):
        frame = cv.imread(str(file), cv.IMREAD_GRAYSCALE)
        if frame is None:
            raise ValueError(file.name)
        if size is None:
            size = frame.shape[::-1]
        if frame.shape[::-1] != size:
            raise ValueError('Inconsistent frame dimensions')
        pts, ids, _, _ = finder.detector.detectBoard(frame)
        if ids is None or len(ids) < 20 or len(set(ids.ravel())) != len(ids):
            raise ValueError('Insufficient or duplicate corners: ' + file.name)
        samples.append(dict(view=len(samples)+1, ids=ids.ravel().tolist(),
                            pixels=pts.reshape(-1,2).tolist()))
    return dict(size=size, dictionary=finder.lock, first_marker=0, legacy=True,
                squares=[11,8], square_mm=15, marker_mm=11, samples=samples)

def solve(data, out):
    samples = data['samples']
    if len(samples) < 15:
        raise ValueError('Collect at least 15 different views')
    size = tuple(data['size'])
    points = BoardFinder().board.getChessboardCorners()
    obj = [points[v['ids']] for v in samples]
    img = [np.float32(v['pixels']).reshape(-1,1,2) for v in samples]
    def fit(indices, flags):
        return cv.calibrateCameraExtended([obj[i] for i in indices],
            [img[i] for i in indices],size,None,None,flags=flags)
    all_ids = list(range(len(samples)))
    test = all_ids[5::6]
    train = [i for i in all_ids if i not in test]
    flags = cv.CALIB_FIX_K3
    baseline = fit(all_ids, 0)
    rms, k, dist, rv, tv, std, _, err = fit(all_ids, flags)
    train_rms, kt, dt, *_ = fit(train, flags)
    residuals = []
    check = []
    for i in test:
        ok,r,t = cv.solvePnP(obj[i],img[i],kt,dt)
        if not ok:
            raise RuntimeError('Pose estimation failed')
        e = cv.projectPoints(obj[i],r,t,kt,dt)[0] - img[i]
        sq = np.sum(e.reshape(-1,2)**2,axis=1)
        residuals.extend(sq.tolist())
        check.append(dict(view=i+1,rms_px=float(np.sqrt(sq.mean()))))
    check_rms = float(np.sqrt(np.mean(residuals)))
    xy = np.vstack(img).reshape(-1,2)
    output = dict(camera='USB2.0 HD UVC WebCam',opencv=cv.__version__,
        resolution=list(size),views=len(samples),corner_count=len(xy),
        board={key:val for key,val in data.items() if key not in ('samples','size')},
        model='plumb_bob',flags='CALIB_FIX_K3',K=k.tolist(),D=dist.ravel().tolist(),
        distortion_order=['k1','k2','p1','p2','k3'],rms_px=rms,
        per_view_rms_px=err.ravel().tolist(),intrinsic_std_px=std[:4].ravel().tolist(),
        free_k3_fit=dict(rms_px=baseline[0],D=baseline[2].ravel().tolist()),
        coverage_xy_px=[xy.min(axis=0).tolist(),xy.max(axis=0).tolist()],
        split_check=dict(train_views=len(train),train_rms_px=train_rms,test=check,
                         test_rms_px=check_rms))
    def matrix(a):
        return dict(rows=a.shape[0],cols=a.shape[1],data=a.ravel().tolist())
    ros = dict(image_width=size[0],image_height=size[1],camera_name='laptop_camera',
        camera_matrix=matrix(k),distortion_model='plumb_bob',
        distortion_coefficients=matrix(dist.reshape(1,5)),
        rectification_matrix=matrix(np.eye(3)),projection_matrix=matrix(np.c_[k,np.zeros(3)]))
    out.mkdir(parents=True,exist_ok=True)
    (out/'camera.yaml').write_text(yaml.safe_dump(ros,sort_keys=False),encoding='utf8')
    (out/'result.json').write_text(json.dumps(output,indent=2,allow_nan=False),encoding='utf8')
    (out/'observations.json').write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    fig,(left,right)=plt.subplots(1,2,figsize=(11,3.9),layout='constrained')
    left.scatter(*xy.T,s=5,c='#157c8b',alpha=.45,linewidths=0)
    left.scatter(k[0,2],k[1,2],color='#d94735',marker='+',s=100,label='Principal point')
    left.set(xlim=(0,size[0]),ylim=(size[1],0),xlabel='x (px)',ylabel='y (px)',
             title=f'{len(xy):,} measured ChArUco corners')
    left.set_aspect('equal')
    left.legend(loc='upper right',fontsize=8)
    right.bar(np.arange(1,len(img)+1),err.ravel(),color='#157c8b')
    right.axhline(rms,color='#d94735',linestyle='--',label=f'Overall RMS {rms:.3f} px')
    right.set(xlabel='View number',ylabel='RMS (px)',title='Reprojection error per view')
    right.set_xticks([1]+list(range(4,len(img)+1,4)))
    right.legend(loc='upper right')
    fig.savefig(out/'quality.png',dpi=155)
    plt.close(fig)
    print(json.dumps(output,indent=2))

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--observations',type=Path,help='Recalculate from saved corner coordinates')
    parser.add_argument('--run',type=Path,help='Private folder containing view_*.png files')
    parser.add_argument('--out',type=Path,default=DEFAULT)
    args=parser.parse_args()
    if args.observations:
        data=json.loads(args.observations.read_text(encoding='utf8'))
    else:
        folder=args.run or PRIVATE/json.loads((PRIVATE/'charuco_active.json').read_text())['run']
        data=extract(folder)
    solve(data,args.out)
