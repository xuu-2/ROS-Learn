"""Verify the included raw-image bag is replayable without affecting the live robot."""
from pathlib import Path
import subprocess,time,json,os
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String
R=Path(__file__).resolve().parents[2];F=R/'submission/final'
rclpy.init();n=Node('replay_verifier');counts={'images':0,'tracks':0}
def inc(key):
    def cb(msg):counts[key]+=1
    return cb
n.create_subscription(Image,'/camera/image_raw',inc('images'),qos_profile_sensor_data)
n.create_subscription(String,'/tracks',inc('tracks'),10)
log=open(F/'logs/bag_replay.log','w')
p=subprocess.Popen(['ros2','bag','play',str(F/'data/replay_sample'),'--clock','20','--rate','2','--disable-keyboard-controls'],stdout=log,stderr=subprocess.STDOUT)
t=time.monotonic()
while time.monotonic()-t<35:
    rclpy.spin_once(n,timeout_sec=.1)
    if p.poll() is not None:break
p.wait(timeout=5);log.close();n.destroy_node();rclpy.shutdown()
v={'domain':43,'returncode':p.returncode,**counts,'passed':p.returncode==0 and counts['images']>=20 and counts['tracks']>0}
(F/'data/replay_validation.json').write_text(json.dumps(v,indent=2));print(v);assert v['passed']
