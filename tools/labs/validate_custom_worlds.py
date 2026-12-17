"""Offline Classic-compatible copies of both custom worlds; verify actual robot sensor streams."""
from pathlib import Path
import xml.etree.ElementTree as ET,os,subprocess,time,signal,json
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image,LaserScan
from nav_msgs.msg import Odometry
from gazebo_msgs.msg import ModelStates
ROOT=Path(__file__).resolve().parents[2];F=ROOT/'submission/final'
rclpy.init();n=Node('custom_world_verifier');seen={};models=[]
def mark(key):return lambda m:seen.__setitem__(key,seen.get(key,0)+1)
n.create_subscription(Image,'/camera/image_raw',mark('camera'),qos_profile_sensor_data)
n.create_subscription(LaserScan,'/scan',mark('scan'),qos_profile_sensor_data)
n.create_subscription(Odometry,'/odom',mark('odom'),qos_profile_sensor_data)
def model_cb(m):
    models[:]=m.name;seen['models']=seen.get('models',0)+1
n.create_subscription(ModelStates,'/gazebo/model_states',model_cb,qos_profile_sensor_data)
results=[]
for name in ['course','park']:
    tree=ET.parse(ROOT/f'src/course_ugv/worlds/{name}_world.sdf');root=tree.getroot();root.set('version','1.6');world=root.find('world')
    plugin=ET.SubElement(world,'plugin',name='truth',filename='libgazebo_ros_state.so')
    ros=ET.SubElement(plugin,'ros');ET.SubElement(ros,'namespace').text='/gazebo';ET.SubElement(plugin,'update_rate').text='10'
    model=ET.parse('/opt/ros/humble/share/turtlebot3_gazebo/models/turtlebot3_waffle_pi/model.sdf').getroot().find('model');model.set('name','waffle_pi')
    pose=model.find('pose')
    if pose is None:pose=ET.SubElement(model,'pose')
    pose.text='0 0 0.01 0 0 0';world.append(model)
    path=ROOT/f'src/course_ugv/worlds/classic_{name}.world';ET.indent(tree);tree.write(path,encoding='unicode')
    env=os.environ.copy();env['GAZEBO_MASTER_URI']='http://localhost:11347';env['GAZEBO_MODEL_PATH']='/opt/ros/humble/share/turtlebot3_gazebo/models';env['PYTHONNOUSERSITE']='1'
    log=open(F/f'logs/world_{name}.log','w');p=subprocess.Popen(['ros2','launch','gazebo_ros','gzserver.launch.py','world:='+str(path)],stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
    seen.clear();models.clear();t=time.monotonic()
    while time.monotonic()-t<65:
        rclpy.spin_once(n,timeout_sec=.1)
        if all(seen.get(k,0)>=2 for k in ['camera','scan','odom','models']) and 'waffle_pi' in models:break
        if p.poll() is not None:break
    results.append({'world':name,'sensor_messages':dict(seen),'robot_present':'waffle_pi' in models,'load_wall_s':time.monotonic()-t,'passed':all(seen.get(k,0)>0 for k in ['camera','scan','odom']) and 'waffle_pi' in models})
    os.killpg(p.pid,signal.SIGINT)
    try:p.wait(timeout=12)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
    log.close();print(results[-1],flush=True)
(F/'data/world_validation.json').write_text(json.dumps(results,indent=2));n.destroy_node();rclpy.shutdown()
