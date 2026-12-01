from pathlib import Path
import xml.etree.ElementTree as ET
r=Path('/home/kiki/ai-unmanned-systems-course')
m=ET.parse('/opt/ros/humble/share/turtlebot3_gazebo/models/turtlebot3_waffle_pi/model.sdf').getroot().find('model')
m.set('name','waffle_pi')
p=m.find("plugin[@name='turtlebot3_diff_drive']")
ET.SubElement(p,'odometry_source').text='0'
world=ET.fromstring('''<sdf version="1.6"><world name="default">
<include><uri>model://ground_plane</uri></include><include><uri>model://sun</uri></include>
<physics type="ode"><max_step_size>0.002</max_step_size><real_time_update_rate>500</real_time_update_rate></physics>
<plugin name="ground_truth" filename="libgazebo_ros_state.so"><ros><namespace>/gazebo</namespace></ros><update_rate>30</update_rate></plugin>
</world></sdf>''')
world.find('world').append(m)
ET.indent(world)
(r/'src/course_ugv/worlds/odometry.world').write_text(ET.tostring(world,encoding='unicode'))
