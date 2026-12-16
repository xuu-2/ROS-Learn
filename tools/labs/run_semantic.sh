#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/../.."
source /opt/ros/humble/setup.bash
source .lab_install/setup.bash
export TURTLEBOT3_MODEL=waffle_pi
case "${1:-demo}" in
 all) exec ros2 launch course_ugv semantic_demo.launch.py python:="$PWD/.semantic_venv/bin/python" model_path:="$PWD/.semantic_models/qwen2.5-0.5b" weights:="$PWD/yolov8n.pt" console:=true ;;
 demo) exec ros2 launch course_ugv semantic_demo.launch.py python:="$PWD/.semantic_venv/bin/python" model_path:="$PWD/.semantic_models/qwen2.5-0.5b" weights:="$PWD/yolov8n.pt" ;;
 headless) exec ros2 launch course_ugv semantic_demo.launch.py python:="$PWD/.semantic_venv/bin/python" model_path:="$PWD/.semantic_models/qwen2.5-0.5b" weights:="$PWD/yolov8n.pt" gui:=false rviz:=false ;;
 console) exec .semantic_venv/bin/python -m course_ugv.semantic_console ;;
 *) echo "Usage: bash tools/labs/run_semantic.sh [all|demo|headless|console]"; exit 2 ;;
esac
