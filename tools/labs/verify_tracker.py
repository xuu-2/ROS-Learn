"""Meaningful tracker invariants + seeded three-repeat fault/ablation protocol."""
import sys,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src/course_ugv'))
from course_ugv.detector_tracker import TrackerCore
def box(x,c='person'):return {'cx':float(x),'cy':100.,'width':40.,'height':60.,'class':c,'score':.9}
t=TrackerCore(min_hits=3)
a=t.update([box(0),box(20)])
assert len({v['id'] for v in a})==2
b=t.update([box(2),box(22)])
assert [v['id'] for v in a]==[v['id'] for v in b]
assert not any(v['confirmed'] for v in b)
assert all(v['confirmed'] for v in t.update([box(4),box(24)]))
old=t.update([box(4)])[0]['id']
assert t.update([box(4,'bottle')])[0]['id']!=old
for _ in range(12):t.update([])
assert not t.tracks
# Newly created tracks cannot be matched twice within the same frame.
t=TrackerCore();r=t.update([box(0),box(1),box(2)]);assert len({v['id'] for v in r})==3
results=[]
for repeat in range(3):
    rng=random.Random(42+repeat)
    for hits in [1,3]:
        tracker=TrackerCore(min_hits=hits);tp=fn=fp=tn=0;ids=[];records=[]
        for frame in range(120):
            expected=20<=frame<80
            # Deterministic injected detections: sustained target plus isolated one-frame false positives.
            observed=expected and frame not in [45,65]
            dets=[box(200+frame*.5+rng.uniform(-1,1))] if observed else []
            if frame in [5,10,90,100]:dets=[box(400)]
            out=tracker.update(dets);positive=any(v['confirmed'] for v in out)
            if expected:tp+=positive;fn+=not positive
            else:fp+=positive;tn+=not positive
            if expected and positive:ids.append(out[0]['id'])
            records.append({'frame':frame,'expected':expected,'detections':dets,'tracks':out})
        switches=sum(a!=b for a,b in zip(ids,ids[1:]))
        results.append({'repeat':repeat+1,'min_hits':hits,'recall':tp/(tp+fn),'false_positive_frame_rate':fp/(fp+tn),'id_switches':switches})
        (ROOT/f'submission/final/data/injection_tracker_r{repeat+1}_hits{hits}.json').write_text(json.dumps(records,indent=2))
(ROOT/'submission/final/data/tracker_protocol.json').write_text(json.dumps(results,indent=2))
print(json.dumps({'invariants':'passed','data_source':'explicit synthetic detection injection, not Gazebo camera','results':results},indent=2))
