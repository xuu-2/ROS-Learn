"""Validate actual final metrics, source syntax, portable links, video and GitHub-size limits."""
from pathlib import Path
import json,re,ast,subprocess,cv2,yaml
R=Path(__file__).resolve().parents[2];F=R/'submission/final';D=F/'data'
checks=[]
def ck(name,ok,details=''):checks.append({'check':name,'passed':bool(ok),'details':details})
metrics=json.loads((D/'mission_metrics.json').read_text())
ck('Eight completed recorded missions and 32 distinct reached goals',len(metrics)==8 and all(v['done'] and v['reached']==4 for v in metrics))
for group in ['fsm_stable','fsm_raw']:
    ck(group+' has three repeats',sum(v['run'].startswith(group) for v in metrics)==3)
for row in metrics:
    raw=json.loads((D/(row['run']+'.json')).read_text())
    done=next((e for e in raw['events'] if e['event']=='mission_done'),None)
    ck(row['run']+' has truthful terminal state',done is not None)
    for report in raw['reports']:
        ck(row['run']+' report has finite actual pose',all(isinstance(report[k],(int,float)) for k in ['robot_x','robot_y','stamp','detection_stamp']))
packet=json.loads((D/'packet_faults.json').read_text())
ck('Actual stale/class ROS guards',packet['reports_after_stale']==0 and packet['reports_after_ignored_class']==0 and packet['reports_after_fresh_target']>=1 and packet['stale_messages_rejected']>=1)
ck('Two real custom world sensor validations',all(v['passed'] for v in json.loads((D/'world_validation.json').read_text())))
ck('Included bag actually replays',json.loads((D/'replay_validation.json').read_text())['passed'])
ret=json.loads((D/'camera_retest.json').read_text())['results'];ck('Exact-stamp retest reproduces 20% -> 80%',ret[0]['recall']==.2 and ret[1]['recall']==.8)
for p in list((R/'src').rglob('*.py'))+list((R/'tools/labs').glob('*.py')):ast.parse(p.read_text(),filename=str(p))
ck('All Python source parses',True)
smoke=(F/'logs/one_command_target_smoke.log').read_text()
ck('Final one-command real-target FSM completes', 'mission_done' in smoke and 'report_published' in smoke and 'Traceback' not in smoke)
bad=[]
docs=[R/'README.md']+list(F.rglob('*.md'))
for p in docs:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if link.startswith(('http:','https:','#')):continue
        target=p.parent/link.split('#')[0]
        if not target.exists():bad.append(str(p.relative_to(R))+': '+link)
ck('All final report local links resolve',not bad,str(bad))
cap=cv2.VideoCapture(str(F/'evidence/inspection_demo.mp4'));fps=cap.get(5);dur=cap.get(7)/fps;ok,_=cap.read();cap.release()
ck('Final actual video decodes and lasts 3-5 minutes',ok and 180<=dur<=300,f'{dur:.1f} seconds')
for name in ['M1_PROPOSAL.md','TECHNICAL_REPORT.md','DEFENSE_SCRIPT.md','REFLECTION_DRAFT.md','PEER_REVIEW.md','FINAL_CHECKLIST.md']:ck(name+' present',(F/'reports'/name).is_file())
paths=[s for s in subprocess.check_output(['git','ls-files','-co','--exclude-standard','-z'],cwd=R).decode().split('\0') if s and (R/s).is_file()]
big=[p for p in paths if (R/p).stat().st_size>95*1024*1024];ck('No GitHub upload candidate >95MiB',not big,str(big))
ck('Full raw bags excluded from Git',not any('/camera_sequence/' in p for p in paths))
(F/'validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
assert all(c['passed'] for c in checks)
