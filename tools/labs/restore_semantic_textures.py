"""Reconstruct shipped landmark textures from the exact archived COCO crop provenance."""
from pathlib import Path
import argparse,json,cv2,hashlib
R=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--coco-dir',required=True);ap.add_argument('--output-dir',required=True);a=ap.parse_args()
base=Path(a.coco_dir);out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
for row in json.loads((R/'submission/project2/data/texture_sources.json').read_text()):
 image=cv2.imread(str(base/'images/train2017'/row['source_coco_file']))
 if image is None:raise FileNotFoundError(row['source_coco_file'])
 h,w=image.shape[:2];x,y,bw,bh=row['original_yolo_normalized_bbox'];pad=row['crop_context_padding_ratio']
 x1=max(0,int((x-bw*(.5+pad))*w));x2=min(w,int((x+bw*(.5+pad))*w));y1=max(0,int((y-bh*(.5+pad))*h));y2=min(h,int((y+bh*(.5+pad))*h))
 crop=image[y1:y2,x1:x2];b=row['border_px']
 if b:crop=cv2.copyMakeBorder(crop,b,b,b,b,cv2.BORDER_CONSTANT,value=(235,235,235))
 p=out/(row['class']+'.jpg');cv2.imwrite(str(p),crop);sha=hashlib.sha256(p.read_bytes()).hexdigest()
 if sha!=row['texture_sha256']:raise RuntimeError('Texture differs from shipped provenance: '+row['class'])
 print(row['class'],sha)
