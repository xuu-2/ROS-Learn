"""Integrity checks against independent saved action events, truth, artifacts and pinned weights."""
from pathlib import Path
import ast,json,re,hashlib,subprocess
import numpy as np,cv2
R=Path(__file__).resolve().parents[2];P=R/'submission/project2';checks=[]
def check(name,ok,detail=''):checks.append({'check':name,'passed':bool(ok),'detail':detail})
nav=json.loads((P/'data/release.json').read_text());events=json.loads((P/'data/release_events.json').read_text());summary=json.loads((P/'data/summary.json').read_text())
check('nine_trials_three_per_class',len(nav)==9 and all(sum(r['expected']==c for r in nav)==3 for c in ['bottle','chair','person']))
check('success_supported_by_actual_nav2_results',all(any(e.get('request_id')==r['request_id'] and e['event']=='nav_goal_result' and e['status']==4 for e in events) for r in nav if r['success']))
check('independent_truth_and_stop_bounds',all(r['distance_to_target_m']<=2 and r['stop_drift_m']<.03 for r in nav if r['verified_success']))
check('requested_class_really_detected',all(r['expected']==r['target_class'] and any(d['class']==r['expected'] and d['confidence']>=.23 for d in r['actual_detections']) for r in nav if r['success']))
lat=[r['end_to_end_wall_s'] for r in nav]
check('summary_recomputed',abs(summary['end_to_end_mean_s']-sum(lat)/len(lat))<1e-8 and abs(summary['end_to_end_p95_s']-np.percentile(lat,95))<1e-8 and summary['navigation_correct']==sum(r['verified_success'] for r in nav))
lang=json.loads((P/'data/language_holdout.json').read_text())
check('language_score_includes_all_failures',len(lang)==15 and sum(r['correct'] for r in lang)==12 and all(r['correct']==(r['expected']==r['target_class']) for r in lang))
guards=json.loads((P/'data/guard_checks.json').read_text());check('live_guard_checks',len(guards)==3 and all(r['passed'] for r in guards))
for p in list((R/'src/course_ugv/course_ugv').glob('semantic_*.py'))+list((R/'tools/labs').glob('*semantic*.py')):
 try:ast.parse(p.read_text());check('syntax:'+str(p.relative_to(R)),True)
 except SyntaxError as e:check('syntax:'+str(p.relative_to(R)),False,str(e))
missing=[]
for p in list(P.glob('*.md'))+[R/'README.md']:
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if target.startswith(('https://','http://','#')):continue
  if not (p.parent/target.split('#')[0]).exists():missing.append([str(p),target])
check('documentation_links',not missing,missing)
check('colcon_build','Summary: 1 package finished' in (P/'logs/build_final.log').read_text())
check('launch_description_loads','model_path' in (P/'logs/launch_args.log').read_text())
check('qt_console_live_image','Qt console rendered with live ROS image' in (P/'logs/console_smoke.log').read_text() and (P/'evidence/console_preview.png').stat().st_size>100000)
cap=cv2.VideoCapture(str(P/'evidence/semantic_demo.mp4'));frames=cap.get(cv2.CAP_PROP_FRAME_COUNT);fps=cap.get(cv2.CAP_PROP_FPS);success,frame=cap.read();cap.release()
check('playable_video_3_to_5_minutes',success and 180<=frames/fps<=300,{'duration_s':frames/fps,'frames':frames,'fps':fps})
h=hashlib.sha256()
with (R/'.semantic_models/qwen2.5-0.5b/model.safetensors').open('rb') as f:
 for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
check('pinned_qwen_weight_sha256',h.hexdigest()=='fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe',h.hexdigest())
files=[s for s in subprocess.check_output(['git','ls-files','-co','--exclude-standard','-z'],cwd=R).decode().split('\0') if s and (R/s).is_file()]
check('no_large_or_private_runtime_in_upload',all((R/s).stat().st_size<95*1024*1024 and not s.startswith(('.semantic_venv/','.semantic_models/','.venv/','.lab_build/','.lab_install/')) and not s.endswith(('.pt','_raw.avi')) for s in files))
(P/'validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2));print(json.dumps({'passed':sum(c['passed'] for c in checks),'total':len(checks),'failed':[c for c in checks if not c['passed']]},ensure_ascii=False,indent=2))
raise SystemExit(0 if all(c['passed'] for c in checks) else 1)
