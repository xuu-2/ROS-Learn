#!/usr/bin/env bash
# 实验室 ROS 2 机器上运行：验证 course_world + 机器人话题，结果写入 verify_out/
# 用法： bash tools/verify_world.sh
set -u
source "/opt/ros/${ROS_DISTRO:-humble}/setup.bash"
export TURTLEBOT3_MODEL="${TURTLEBOT3_MODEL:-waffle_pi}"
mkdir -p verify_out

echo "[1/3] Gazebo world 话题（course_world，headless）..."
gz sim "$(ros2 pkg prefix course_ugv)/share/course_ugv/worlds/course_world.sdf" -r -s &
GZ_PID=$!
sleep 6
gz topic -l > verify_out/gz_topics.txt 2>&1 || true
kill "$GZ_PID" 2>/dev/null || true
wait "$GZ_PID" 2>/dev/null || true

echo "[2/3] 机器人话题（sim.launch.py）..."
ros2 launch course_ugv sim.launch.py &
SIM_PID=$!
sleep 12
ros2 topic list > verify_out/ros_topics.txt 2>&1 || true
kill "$SIM_PID" 2>/dev/null || true
pkill -f "gazebo" 2>/dev/null || true
pkill -f "rviz2" 2>/dev/null || true

echo "[3/3] 完成。请打开 verify_out/gz_topics.txt 与 verify_out/ros_topics.txt，"
echo "      并把结果回填到 docs/labs/verify_world.md 的表格与 lab02/lab06。"
