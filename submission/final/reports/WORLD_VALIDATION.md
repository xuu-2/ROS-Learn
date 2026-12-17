# 自定义场景验证

课程原始 course_world.sdf、park_world.sdf 为SDFormat1.9，并以ros_gz_sim介绍；本机是Gazebo Classic11。没有混用Gazebo Classic插件与新Gazebo来声称验证成功。

脚本 validate_custom_worlds.py 保留原始场景，生成Classic1.6兼容副本，内联一台WafflePi，加载Gazebo ROS真值插件。在独立ROS domain42、Gazebo端口11347分别运行。world_validation.json记录了模型存在与相机、激光、里程计实际消息计数；两场景均通过。

验证范围是场景能加载、机器人可生成、传感器话题有真实数据。并未在园区场景另行声称完成建图/定位/导航；主线量化实验使用已经建出的官方场景地图。

原手册 verify_world.md 中 ros_gz_sim 命令对本机不适用，故保留原文，新增本说明和可运行验证脚本而不改写为伪造的原命令成功输出。
