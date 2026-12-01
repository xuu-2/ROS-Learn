"""Lab 6（AI 系统核心）：仿真 + Nav2 + 感知 + 巡逻集成状态机。
一键拉起"感知->决策->规划/控制"完整管线：
  perception 发布 /detections，patrol_system 订阅并驱动 Nav2 巡逻+反应。
"""
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    rviz = PathJoinSubstitution(
        [FindPackageShare('course_ugv'), 'rviz', 'sim.rviz'])
    return LaunchDescription([
        SetEnvironmentVariable('TURTLEBOT3_MODEL', 'waffle_pi'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                [FindPackageShare('turtlebot3_gazebo'),
                 '/launch/turtlebot3_world.launch.py'])),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                [FindPackageShare('nav2_bringup'),
                 '/launch/bringup_launch.py']),
            launch_arguments={
                'use_sim_time': 'True', 'slam': 'True', 'autostart': 'True',
            }.items()),
        Node(
            package='course_ugv', executable='perception', name='perception',
            parameters=[{'model': 'yolov8n.pt',
                         'image_topic': '/camera/image_raw', 'conf': 0.5}],
            output='screen'),
        Node(
            package='course_ugv', executable='patrol_system', name='patrol_system',
            output='screen'),
        Node(package='rviz2', executable='rviz2', name='rviz2',
             arguments=['-d', rviz], output='screen'),
    ])
