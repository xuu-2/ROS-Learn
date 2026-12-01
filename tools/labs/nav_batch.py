#!/usr/bin/env python3
"""Await real action result (SUCCEEDED=4); use simulation time, save every failure."""
from support import *
import argparse
WAYPOINTS=[(-2.,.55),(-.55,.55),(-.55,-.55),(-2.,-.5)]
def run(n,group,repeat,localization=False):
    n.teleport();n.initpose(var=.02)
    n.move(w=.25,duration=3);n.move(w=-.25,duration=3);n.wait(1)
    rows=[];samples=[n.sample('P1')]
    for i,(x,y) in enumerate(WAYPOINTS,1):
        row,fb=n.goal(x,y,timeout=100)
        row={'group':group,'round':repeat,'goal':f'G{i}',**row}
        rows.append(row);writecsv(DATA/f'run{group}{repeat}.csv',rows)
        (DATA/f'feedback_{group}{repeat}_G{i}.json').write_text(json.dumps(fb))
        n.wait(1);samples.append(n.sample(f'P{i+1}'))
        (DATA/f'trajectory_{group}{repeat}.json').write_text(json.dumps(n.trail))
        (DATA/f'plans_{group}{repeat}.json').write_text(json.dumps(n.plans))
    if localization:writecsv(DATA/f'lab06_{group}.csv',samples)
    return rows
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--groups',default='AB');args=ap.parse_args()
    rclpy.init();n=Lab();n.ready()
    for group in args.groups:
        speed={'A':.20,'B':.30,'H':.20}[group]
        n.params('/controller_server',{'FollowPath.max_vel_x':speed})
        n.params('/velocity_smoother',{'max_velocity':[.40,0.,1.]})
        if group=='H':n.params('/amcl',{'max_particles':5000,'min_particles':500})
        (DATA/f'parameters_{group}.json').write_text(json.dumps({'FollowPath.max_vel_x':speed,'FollowPath.max_speed_xy':.30,'velocity_smoother.max_velocity':[.4,0,1.],'max_particles':5000 if group=='H' else 2000,'min_particles':500},indent=2))
        for rep in range(1,2 if group=='H' else 4):
            print(f'BEGIN {group}{rep}',flush=True);run(n,group,rep,localization=(rep==1 and group in 'AH'))
    n.destroy_node();rclpy.shutdown()
