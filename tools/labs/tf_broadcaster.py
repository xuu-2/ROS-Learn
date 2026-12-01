import math,rclpy
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster
from geometry_msgs.msg import TransformStamped
class VirtualSensorTF(Node):
    def __init__(self):
        super().__init__('virtual_sensor_tf');self.br=StaticTransformBroadcaster(self)
        t=TransformStamped();t.header.stamp=self.get_clock().now().to_msg()
        t.header.frame_id='base_footprint';t.child_frame_id='my_sensor'
        t.transform.translation.x=.2;t.transform.translation.z=.15
        t.transform.rotation.y=math.sin(math.radians(15)/2);t.transform.rotation.w=math.cos(math.radians(15)/2)
        self.br.sendTransform(t);self.get_logger().info('my_sensor x=0.20 z=0.15 pitch=15 deg')
if __name__=='__main__':
    rclpy.init();n=VirtualSensorTF()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    n.destroy_node();rclpy.shutdown()
