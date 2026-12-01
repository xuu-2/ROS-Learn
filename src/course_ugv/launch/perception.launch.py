"""Lab 5：仿真 + 相机 + YOLOv8 检测节点。
另开终端用 rqt_image_view 看 /detections_image 验证检测效果。
"""
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.substitutions import PathJoinSubstitution, LaunchConfiguration
from launch.actions import DeclareLaunchArgument
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    model_arg = DeclareLaunchArgument(
        'model', default_value='yolov8n.pt',
        description='YOLOv8 模型权重，如 yolov8n.pt / yolov8s.pt')
    return LaunchDescription([
        model_arg,
        DeclareLaunchArgument('conf', default_value='0.5'),
        DeclareLaunchArgument('image_topic', default_value='/camera/image_raw'),
        SetEnvironmentVariable('TURTLEBOT3_MODEL', 'waffle_pi'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                [FindPackageShare('turtlebot3_gazebo'),
                 '/launch/turtlebot3_world.launch.py'])),
        Node(
            package='course_ugv', executable='perception', name='perception',
            parameters=[{'model': LaunchConfiguration('model'),
                          'image_topic': LaunchConfiguration('image_topic'),
                          'conf': ParameterValue(LaunchConfiguration('conf'), value_type=float)}],
            output='screen'),
    ])
