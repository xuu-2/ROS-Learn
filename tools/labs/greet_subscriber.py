import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from example_interfaces.srv import AddTwoInts
class Subscriber(Node):
    def __init__(self):
        super().__init__('greet_subscriber');self.count=0
        self.client=self.create_client(AddTwoInts,'/add_two_ints')
        self.sub=self.create_subscription(String,'/greet',self.cb,10)
    def cb(self,msg):
        self.count+=1
        if not self.client.service_is_ready():return
        req=AddTwoInts.Request();req.a=3;req.b=4;count=self.count
        future=self.client.call_async(req)
        future.add_done_callback(lambda f:self.get_logger().info(f'count={count} greet={msg.data} sum={f.result().sum}'))
def main():
    rclpy.init();n=Subscriber()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    n.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()
