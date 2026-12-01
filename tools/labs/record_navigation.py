from support import *
from nav_batch import WAYPOINTS
rclpy.init();n=Lab();n.ready();rows=[]
for x,y in WAYPOINTS:
    row,fb=n.goal(x,y);rows.append(row);writecsv(DATA/'lab07_navigation.csv',rows)
n.destroy_node();rclpy.shutdown()
