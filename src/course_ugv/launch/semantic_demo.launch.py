"""Project 2: Qwen language grounding + real-camera YOLO + Nav2/visual servo."""
import sys
from launch import LaunchDescription
from launch.conditions import IfCondition
from launch.actions import DeclareLaunchArgument,IncludeLaunchDescription,ExecuteProcess,SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration,PathJoinSubstitution,EnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare
def generate_launch_description():
    share=FindPackageShare('course_ugv');cfg=PathJoinSubstitution([share,'config','semantic.yaml']);py=LaunchConfiguration('python')
    def module(name,extra=[]):
        return ExecuteProcess(cmd=[py,'-m','course_ugv.'+name,'--ros-args','--params-file',cfg]+extra,output='screen')
    return LaunchDescription([
        DeclareLaunchArgument('python',default_value=sys.executable),
        DeclareLaunchArgument('model_path',default_value=PathJoinSubstitution([EnvironmentVariable('HOME'),'ai-unmanned-systems-course','.semantic_models','qwen2.5-0.5b'])),
        DeclareLaunchArgument('weights',default_value=PathJoinSubstitution([EnvironmentVariable('HOME'),'ai-unmanned-systems-course','yolov8n.pt'])),
        DeclareLaunchArgument('gui',default_value='true'),DeclareLaunchArgument('rviz',default_value='true'),
        DeclareLaunchArgument('console',default_value='false'),
        SetEnvironmentVariable('GAZEBO_MODEL_PATH',[PathJoinSubstitution([share,'models']),':',EnvironmentVariable('GAZEBO_MODEL_PATH',default_value='')]),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(PathJoinSubstitution([share,'launch','evaluation.launch.py'])),
            launch_arguments={'map':PathJoinSubstitution([share,'maps','semantic_map.yaml']),'world':PathJoinSubstitution([share,'worlds','semantic_room.world']),'params_file':PathJoinSubstitution([share,'config','semantic_nav2.yaml']),'gui':LaunchConfiguration('gui'),'rviz':LaunchConfiguration('rviz')}.items()),
        module('semantic_language',['-p',['model_path:=',LaunchConfiguration('model_path')]]),
        module('semantic_detector',['-p',['weights:=',LaunchConfiguration('weights')]]),
        module('semantic_navigator'),
        ExecuteProcess(cmd=[py, '-m', 'course_ugv.semantic_console'],
                       condition=IfCondition(LaunchConfiguration('console')), output='screen'),
    ])
