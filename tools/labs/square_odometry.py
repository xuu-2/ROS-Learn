#!/usr/bin/env python3
"""Three continuous 2m x 2m squares, wheel-encoder odometry vs independent world truth."""
from support import *
def relative(p,start):
    x,y,a=xyz(p);sx,sy,sa=start;dx=x-sx;dy=y-sy
    return (math.cos(sa)*dx+math.sin(sa)*dy,-math.sin(sa)*dx+math.cos(sa)*dy,angle(a-sa))
if __name__=='__main__':
    rclpy.init();n=Lab();n.ready()
    tr0=xyz(n.truth);od0=xyz(n.odom.pose.pose);rows=[];track=[]
    for rep in range(1,4):
        for side in range(4):
            start=xyz(n.odom.pose.pose);t0=n.now()
            while math.hypot(n.odom.pose.pose.position.x-start[0],n.odom.pose.pose.position.y-start[1])<2.:
                msg=Twist();msg.linear.x=.22;n.cmd.publish(msg);n.wait(.04)
                track.append([n.now(),*relative(n.truth,tr0),*relative(n.odom.pose.pose,od0)])
                if n.now()-t0>35:raise RuntimeError('Drive timeout')
            n.cmd.publish(Twist());n.wait(.4)
            start=yaw(n.odom.pose.pose.orientation);t0=n.now()
            while angle(yaw(n.odom.pose.pose.orientation)-start)<math.pi/2-.005:
                msg=Twist();msg.angular.z=max(.04,min(.35,1.2*(math.pi/2-angle(yaw(n.odom.pose.pose.orientation)-start))));n.cmd.publish(msg);n.wait(.04)
                track.append([n.now(),*relative(n.truth,tr0),*relative(n.odom.pose.pose,od0)])
                if n.now()-t0>20:raise RuntimeError('Turn timeout')
            n.cmd.publish(Twist());n.wait(.5)
        n.cmd.publish(Twist());n.wait(.5);t=relative(n.truth,tr0);o=relative(n.odom.pose.pose,od0)
        row=dict(round=rep,distance_commanded_m=8*rep,odom_x=o[0],odom_y=o[1],true_x=t[0],true_y=t[1],position_error_m=math.hypot(o[0]-t[0],o[1]-t[1]),yaw_error_deg=abs(math.degrees(angle(o[2]-t[2]))))
        rows.append(row);writecsv(DATA/'lab04_drift.csv',rows);(DATA/'lab04_square_trajectory.json').write_text(json.dumps(track));print(row,flush=True)
    n.cmd.publish(Twist());n.destroy_node();rclpy.shutdown()
