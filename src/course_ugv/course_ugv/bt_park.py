"""Actual priority Selector using a shared Blackboard and asynchronous Nav2 actions."""
import rclpy,py_trees
from std_msgs.msg import String
from .patrol_system import PatrolFSM
S=py_trees.common.Status
class Check(py_trees.behaviour.Behaviour):
    def __init__(self,name,bb,fn):
        super().__init__(name);self.bb=bb;self.fn=fn
    def update(self):return S.SUCCESS if self.fn(self.bb.mission) else S.FAILURE
class Do(py_trees.behaviour.Behaviour):
    def __init__(self,name,bb,fn):
        super().__init__(name);self.bb=bb;self.fn=fn
    def update(self):return self.fn(self.bb.mission)
class BTPatrol(PatrolFSM):
    def __init__(self):
        super().__init__('bt_park',autotick=False)
        self.bb=py_trees.blackboard.Client(name='patrol_shared_state')
        self.bb.register_key('mission',access=py_trees.common.Access.WRITE);self.bb.mission=self
        def report(m):m.start_reaction();return S.SUCCESS
        def pause(m):return S.RUNNING if m.state in ['CANCELING','REACT'] else S.SUCCESS
        def home(m):
            m.patrol();return S.SUCCESS if m.state=='DONE' else S.RUNNING
        def patrol(m):
            m.patrol();return S.SUCCESS if m.state=='DONE' else S.RUNNING
        anomaly=py_trees.composites.Sequence(name='Anomaly priority',memory=True,children=[
            Check('IsAnomalyDetected',self.bb,lambda m:m.anomaly()),
            Do('Cancel and Report',self.bb,report),Do('PauseAndResume',self.bb,pause)])
        returning=py_trees.composites.Sequence(name='Return home',memory=True,children=[
            Check('AllWaypointsDone',self.bb,lambda m:m.idx>=len(m.wps)),Do('GoHome',self.bb,home)])
        self.root=py_trees.composites.Selector(name='Inspection',memory=False,children=[anomaly,returning,Do('Patrol',self.bb,patrol)])
        self.tree=py_trees.trees.BehaviourTree(self.root);self.tree.setup()
        self.tree_pub=self.create_publisher(String,'/patrol/tree',10)
        self.create_timer(.2,self.bt_tick)
    def bt_tick(self):
        self.housekeeping();self.tree.tick()
        self.tree_pub.publish(String(data=py_trees.display.unicode_tree(self.root,show_status=True)))
def main(args=None):
    rclpy.init(args=args);n=BTPatrol()
    try:rclpy.spin(n)
    except KeyboardInterrupt:
        if n.goal_handle:n.goal_handle.cancel_goal_async()
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
