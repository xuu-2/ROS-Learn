"""Create an exact-stamp paired camera/tracks dataset and a portable <=100 MB rosbag."""
from pathlib import Path
import rosbag2_py,cv2,json
from rclpy.serialization import deserialize_message,serialize_message
from rosidl_runtime_py.utilities import get_message
from cv_bridge import CvBridge
from collections import OrderedDict
ROOT=Path(__file__).resolve().parents[2];D=ROOT/'submission/final/data';E=ROOT/'submission/final/evidence'
reader=rosbag2_py.SequentialCompressionReader()
reader.open(rosbag2_py.StorageOptions(uri=str(D/'camera_sequence'),storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
topics={t.name:t.type for t in reader.get_all_topics_and_types()};types={k:get_message(v) for k,v in topics.items()}
outdir=D/'replay_sample'
if outdir.exists():raise RuntimeError('replay_sample already exists; preserve it before regenerating')
writer=rosbag2_py.SequentialWriter();writer.open(rosbag2_py.StorageOptions(uri=str(outdir),storage_id='sqlite3'),rosbag2_py.ConverterOptions('',''))
for name,typ in topics.items():writer.create_topic(rosbag2_py.TopicMetadata(name=name,type=typ,serialization_format='cdr'))
images=OrderedDict();paired=[];next_sample=-1.;last_kept=-1.;bridge=CvBridge();tracks_all=[];first_stamp=None;last_stamp=None
while reader.has_next():
    name,data,stamp=reader.read_next()
    if first_stamp is None:first_stamp=stamp
    last_stamp=stamp
    if name=='/camera/image_raw':
        msg=deserialize_message(data,types[name]);key=round(msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9,6)
        images[key]=msg
        while len(images)>120:images.popitem(last=False)
        if key-last_kept>=1.:
            writer.write(name,data,stamp);last_kept=key
    else:
        writer.write(name,data,stamp)
        if name=='/tracks':
            msg=deserialize_message(data,types[name]);v=json.loads(msg.data);tracks_all.append(v)
            key=round(v['stamp'],6)
            if key>=next_sample and key in images:
                idx=len(paired);file=f'paired_frame_{idx:02d}.jpg';cv2.imwrite(str(D/file),bridge.imgmsg_to_cv2(images[key],'bgr8'))
                paired.append({'frame':idx,'stamp':key,'image':file,'tracks':v['tracks']});next_sample=key+1.
del writer
(D/'paired_camera_tracks.json').write_text(json.dumps(paired,indent=2))
(D/'recorded_tracks_all.json').write_text(json.dumps(tracks_all,indent=2))
(D/'bag_summary.json').write_text(json.dumps({'original_duration_wall_s':(last_stamp-first_stamp)/1e9,'paired_frames':len(paired),'original_camera':'full camera image stream in local-only camera_sequence','portable_bag':'replay_sample: original raw image at ~1 Hz plus complete detections/tracks/events/odom/reports','pairing':'exact original camera header stamp, no nearest-frame substitution'},indent=2))
from PIL import Image,ImageDraw
out=Image.new('RGB',(800,150*((len(paired)+3)//4)),'white');draw=ImageDraw.Draw(out)
for i,s in enumerate(paired):
    out.paste(Image.open(D/s['image']).resize((200,130)),((i%4)*200,(i//4)*150));draw.text(((i%4)*200,(i//4)*150+130),str(i),fill='black')
out.save(E/'paired_contact_sheet.jpg')
print('Exact paired frames:',len(paired))
