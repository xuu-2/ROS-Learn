"""Labs 06-08: saved-map AMCL + navigation + independent Gazebo truth."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
def generate_launch_description():
    share=FindPackageShare
    def include(pkg,file,args):
        return IncludeLaunchDescription(PythonLaunchDescriptionSource(
            PathJoinSubstitution([share(pkg),'launch',file])),launch_arguments=args.items())
    return LaunchDescription([
        DeclareLaunchArgument('map',description='Absolute path to saved map.yaml'),
        DeclareLaunchArgument('world',default_value=PathJoinSubstitution([share('course_ugv'),'worlds','evaluation.world'])),
        DeclareLaunchArgument('params_file',default_value=PathJoinSubstitution([share('course_ugv'),'config','lab08_A.yaml'])),
        DeclareLaunchArgument('gui',default_value='true'),
        DeclareLaunchArgument('rviz',default_value='true'),
        SetEnvironmentVariable('TURTLEBOT3_MODEL','waffle_pi'),
        include('gazebo_ros','gzserver.launch.py',{'world':LaunchConfiguration('world')}),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(PathJoinSubstitution([share('gazebo_ros'),'launch','gzclient.launch.py'])),condition=IfCondition(LaunchConfiguration('gui'))),
        include('turtlebot3_gazebo','robot_state_publisher.launch.py',{'use_sim_time':'true'}),
        Node(package='gazebo_ros', executable='spawn_entity.py', arguments=['-entity','waffle_pi','-file',PathJoinSubstitution([share('turtlebot3_gazebo'),'models','turtlebot3_waffle_pi','model.sdf']),'-x','-2.0','-y','-0.5','-z','0.01','-timeout','120.0'], output='screen'),
        include('nav2_bringup','bringup_launch.py',{'map':LaunchConfiguration('map'),'params_file':LaunchConfiguration('params_file'),'use_sim_time':'true','autostart':'true','slam':'False','use_composition':'False'}),
        Node(package='rviz2',executable='rviz2',arguments=['-d',PathJoinSubstitution([share('course_ugv'),'rviz','evaluation.rviz'])],parameters=[{'use_sim_time':True}],condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
