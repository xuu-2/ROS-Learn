# M1 开题材料：视觉语义导航

选题：题目二，基于本地 Qwen 语言模型、YOLOv8 和 Nav2 的无人车语义导航。输入中文请求，选择 bottle/chair/person 中的目标，到达预置目标区后通过实际相机完成视觉闭环停车。

架构：中文控制台 → /semantic/command → semantic_navigator → /semantic/request → semantic_language → /semantic/intent → Nav2 /navigate_to_pose → 视觉对准 /cmd_vel → /semantic/report。semantic_detector 从 /camera/image_raw 发布 /semantic/detections；定位与避障由 AMCL、激光及 Nav2 完成。

拟定指标（开题目标，不是已通过标准）：15 条语言指令准确率 ≥80%；三类目标各三次，正确完成率 ≥80%；同时报告完整端到端墙钟均值与P95。最终实测值见 README，失败全部纳入分母。

风险与对策：小模型可能误解复合句，保留原始输出并拒绝非枚举输出；照片投影后检测退化，记录阈值/照片调参并实际验证；语言模型加载与 ROS 回调相互阻塞，采用独立进程与工作队列。

实施任务：语言接地、视觉检测、导航与安全状态机、量化评估及材料整理均已在仓库实现。提交人姓名/学号、真实协作分工与教师确认由本人按实际情况填写。本文件是材料草稿，不代表教师已审批。
