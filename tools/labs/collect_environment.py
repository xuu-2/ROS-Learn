from pathlib import Path
import subprocess,os,json,yaml
r=Path('/home/kiki/ai-unmanned-systems-course');logs=r/'submission/logs'
for name,args in [
('lab01_environment.log',['bash','-c','printenv ROS_DISTRO; python3 --version; gazebo --version; colcon list']),
('lab01_topics.log',['ros2','topic','list','--no-daemon','--spin-time','3']),
('lab01_nodes.log',['ros2','node','list','--no-daemon','--spin-time','3'])]:
    p=subprocess.run(args,cwd=r,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20)
    (logs/name).write_text('$ '+' '.join(args)+'\n'+p.stdout)
p=r/'.gitignore'
with p.open('a') as f:f.write('\n# Local lab runtime and downloaded model weights\n.venv/\n.lab_build/\n.lab_install/\n*.pt\nsubmission/evidence/navigation_frames/\n')
for group in 'AB':
    p=r/f'src/course_ugv/config/lab08_{group}.yaml';v=yaml.safe_load(p.read_text());v['velocity_smoother']['ros__parameters']['max_velocity']=[.4,0.,1.];p.write_text(yaml.safe_dump(v,sort_keys=False))
p=r/'src/course_ugv/launch/perception.launch.py';s=p.read_text()
s=s.replace('model_arg,','model_arg,\n        DeclareLaunchArgument(\'conf\', default_value=\'0.5\'),\n        DeclareLaunchArgument(\'image_topic\', default_value=\'/camera/image_raw\'),')
s=s.replace('from launch_ros.actions import Node','from launch_ros.actions import Node\nfrom launch_ros.parameter_descriptions import ParameterValue')
s=s.replace("'image_topic': '/camera/image_raw'","'image_topic': LaunchConfiguration('image_topic')").replace("'conf': 0.5","'conf': ParameterValue(LaunchConfiguration('conf'), value_type=float)")
p.write_text(s)
# Keep the original course README at the repository root, preserving its relative links.
if not (r/'README.course.md').exists():(r/'README.course.md').write_bytes((r/'README.md').read_bytes())
