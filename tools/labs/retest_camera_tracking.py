from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'src/course_ugv'))
from course_ugv.detector_tracker import TrackerCore
D=R/'submission/final/data'
original=json.loads((D/'recorded_tracks_all.json').read_text());samples=json.loads((D/'paired_camera_tracks.json').read_text());labels={v['frame']:v['visible_blue_target'] for v in json.loads((D/'paired_manual_labels.json').read_text())}
all_results=[]
for area in [0.,40000.]:
    core=TrackerCore(immediate_area_px=area);by_stamp={}
    for msg in original:
        ds=[{k:t[k] for k in ['cx','cy','width','height','class','score']} for t in msg['tracks']]
        by_stamp[round(msg['stamp'],6)]=core.update(ds)
    tp=fp=fn=tn=0;details=[]
    for s in samples:
        out=by_stamp[round(s['stamp'],6)];pred=any(t['confirmed'] for t in out);gt=labels[s['frame']]
        tp+=pred and gt;fp+=pred and not gt;fn+=not pred and gt;tn+=not pred and not gt
        details.append({'frame':s['frame'],'stamp':s['stamp'],'expected':gt,'confirmed':pred,'tracks':out})
    row={'immediate_area_px':area,'recall':tp/(tp+fn),'false_positive_frame_rate':fp/(fp+tn),'TP':tp,'FP':fp,'FN':fn,'TN':tn}
    all_results.append(row);(D/f'camera_retest_area_{int(area)}.json').write_text(json.dumps(details,indent=2))
(D/'camera_retest.json').write_text(json.dumps({'source':'same real recorded detections, exact-stamp camera labels','limitation':'threshold selected on this sequence; this is in-sequence tuning, not independent generalization validation','results':all_results},indent=2))
print(all_results)
