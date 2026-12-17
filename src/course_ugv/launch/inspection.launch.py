"""One command: saved-map simulation, image perception, tracking, FSM/BT, reports."""
import os,sys
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument,IncludeLaunchDescription,ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration,PathJoinSubstitution,PythonExpression
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node
def generate_launch_description():
    share=FindPackageShare('course_ugv')
    cfg=LaunchConfiguration('config')
    python=LaunchConfiguration('python')
    def process(module,condition=None):
        kw={} if condition is None else {'condition':condition}
        return ExecuteProcess(cmd=[python,'-m','course_ugv.'+module,'--ros-args','--params-file',cfg],output='screen',**kw)
    return LaunchDescription([
        DeclareLaunchArgument('map',default_value=PathJoinSubstitution([share,'maps','map.yaml'])),
        DeclareLaunchArgument('perception',default_value='color',choices=['color','yolo']),
        DeclareLaunchArgument('mode',default_value='fsm',choices=['fsm','bt']),
        DeclareLaunchArgument('python',default_value=sys.executable),
        DeclareLaunchArgument('config',default_value=PathJoinSubstitution([share,'config','inspection_enhanced.yaml'])),
        DeclareLaunchArgument('gui',default_value='true'),
        DeclareLaunchArgument('demo_target',default_value='false'),
        DeclareLaunchArgument('rviz',default_value='true'),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(PathJoinSubstitution([share,'launch','evaluation.launch.py'])),
            launch_arguments={'map':LaunchConfiguration('map'),'gui':LaunchConfiguration('gui'),'rviz':LaunchConfiguration('rviz')}.items()),
        Node(package='gazebo_ros',executable='spawn_entity.py',arguments=['-entity','final_blue_target','-file',PathJoinSubstitution([share,'worlds','blue_target.sdf']),'-x','-0.9','-y','-0.5','-z','0.35','-timeout','120.0'],condition=IfCondition(LaunchConfiguration('demo_target')),output='screen'),
        process('color_perception',IfCondition(PythonExpression(["'",LaunchConfiguration('perception'),"' == 'color'"]))),
        process('perception',IfCondition(PythonExpression(["'",LaunchConfiguration('perception'),"' == 'yolo'"]))),process('detector_tracker'),process('report_logger'),
        process('patrol_system',IfCondition(PythonExpression(["'",LaunchConfiguration('mode'),"' == 'fsm'"]))),
        process('bt_park',IfCondition(PythonExpression(["'",LaunchConfiguration('mode'),"' == 'bt'"]))),
    ])
