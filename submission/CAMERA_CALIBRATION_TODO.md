# 实验 09：真实相机标定待补

当前没有真实摄像头的棋盘格照片/标定结果。用户已确认先完成其他部分。本目录 camera_info.json 来自 Gazebo，不能作为真实镜头标定结果提交。

需要准备摄像头和 8×6 内角点棋盘格，测量格子实际边长；示例 0.025 m 只在实物确为该尺寸时使用。用 usb_cam/v4l2 将实拍图像发布到 /image_raw，核查 topic 的实际分辨率与 camera_info。

按课程要求启动：
~~~bash
source /opt/ros/humble/setup.bash
ros2 run camera_calibration cameracalibrator.py --size 8x6 --square 0.025 image:=/image_raw camera:=/camera
~~~

软件未安装时需要安装 ros-humble-camera-calibration 和摄像头驱动，此过程可能需要本机 sudo 密码。当前没有修改系统权限，也没有尝试获取摄像头隐私授权。

让棋盘格覆盖画面中心、四角和不同角度/距离，直到样本覆盖充分，执行标定并保存。提交真实 K、D、分辨率、格子尺寸、重投影误差、标定界面截图及输出归档；将文件放在 submission/data/real_camera/ 和 submission/evidence/real_camera/，再更新根 README 的待补状态。图像如果含个人环境信息，先自行检查再上传 GitHub。

本次仅仿真内参与颜色分割已完成，不给出虚构真实相机参数。
