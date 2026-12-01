import rclpy
from rclpy.node import Node
from tf2_ros import Buffer,TransformListener,TransformException
class Watcher(Node):
    def __init__(self):
        super().__init__('tf_watcher');self.buf=Buffer();self.listener=TransformListener(self.buf,self)
        self.timer=self.create_timer(1.,self.tick)
    def tick(self):
        try:
            t=self.buf.lookup_transform('odom','my_sensor',rclpy.time.Time()).transform.translation
            self.get_logger().info(f'my_sensor in odom x={t.x:.4f} y={t.y:.4f} z={t.z:.4f}')
        except TransformException as e:self.get_logger().warn(str(e))
if __name__=='__main__':
    rclpy.init();n=Watcher()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    n.destroy_node();rclpy.shutdown()
