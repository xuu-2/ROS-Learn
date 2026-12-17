"""Check retained measurements, source syntax, map metadata, and all local README links."""
from support import ROOT,DATA,EVID
import ast,csv,json,math,re,hashlib,yaml
from pathlib import Path
checks=[]
def record(name,ok,details=''):
    checks.append({'check':name,'passed':bool(ok),'details':details})
for group in 'AB':
    for rep in range(1,4):
        rr=list(csv.DictReader((DATA/f'run{group}{rep}.csv').open()))
        record(f'{group}{rep}: four genuine completed goals',len(rr)==4 and all(v['reached']=='True' and int(v['status'])==4 and float(v['time_s'])>0 and float(v['path_m'])>0 for v in rr))
for g in 'AH':
    rr=list(csv.DictReader((DATA/f'lab06_{g}.csv').open()))
    correct=len(rr)==5 and all(math.isclose(math.hypot(float(v['true_x'])-float(v['amcl_x']),float(v['true_y'])-float(v['amcl_y'])),float(v['position_error_m']),abs_tol=1e-10) for v in rr)
    record(f'AMCL {g}: independent truth and recomputed errors',correct)
rr=list(csv.DictReader((DATA/'lab04_drift.csv').open()))
record('Wheel odometry: three rounds',len(rr)==3 and all(float(v['position_error_m'])>0 for v in rr))
for stem in ['lab10_yolov8n_0.3','lab10_yolov8n_0.5','lab10_yolov8n_0.7','lab10_yolov8s_0.5']:
    v=json.loads((DATA/(stem+'.json')).read_text());record(stem+': actual detection outputs',v['frames']>=3 and v['output_hz']>0 and len(v['detections'])>0 and v['input_topic']=='/lab10/reference_image')
for p in list((ROOT/'src').rglob('*.py'))+list((ROOT/'tools/labs').glob('*.py')):
    ast.parse(p.read_text(),filename=str(p))
record('Python syntax',True)
broken=[]
for p in [ROOT/'README.md',ROOT/'tools/labs/README.md',ROOT/'submission/CAMERA_CALIBRATION_TODO.md']:
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if target.startswith(('https:','http:','#')):continue
        if not (p.parent/target.split('#')[0]).exists():broken.append(str(p)+': '+target)
record('Local Markdown links',not broken,str(broken))
mapv=yaml.safe_load((ROOT/'maps/map.yaml').read_text());record('Portable map metadata',(ROOT/'maps'/mapv['image']).is_file() and not Path(mapv['image']).is_absolute())
record('Service result', 'sum=7' in (ROOT/'submission/logs/lab02_service.log').read_text())
record('Full action result','SUCCEEDED' in (ROOT/'submission/logs/lab02_action.log').read_text())
calibration = ROOT / 'submission/lab09-calibration'
res = json.loads((calibration/'result.json').read_text())
cam = yaml.safe_load((calibration/'camera.yaml').read_text())
obs = json.loads((calibration/'observations.json').read_text())
record('Real camera: ROS parameters match the measured calibration',
       [cam['image_width'],cam['image_height']] == res['resolution'] == obs['size']
       and cam['camera_matrix']['data'] == [v for row in res['K'] for v in row]
       and cam['distortion_coefficients']['data'] == res['D']
       and len(obs['samples']) == res['views'] == len(res['per_view_rms_px'])
       and sum(len(v['pixels']) for v in obs['samples']) == res['corner_count']
       and math.isclose(math.sqrt(sum(len(v['pixels'])*e**2 for v,e in zip(obs['samples'],res['per_view_rms_px'])) / res['corner_count']), res['rms_px'], rel_tol=1e-6))
(ROOT/'submission/validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
assert all(c['passed'] for c in checks)
