from support import *
if __name__=='__main__':
    rclpy.init();n=Lab();n.ready();n.teleport();n.params('/amcl',{'max_particles':2000,'min_particles':500})
    n.initpose(var=.30);n.cloud('lab06_initial')
    n.move(w=.35,duration=2*math.pi/.35);n.wait(1);n.cloud('lab06_converged');normal=n.sample('correct_initial')
    n.initpose(x=-1.4,y=-.2,a=.5,var=.30);n.wait(1);bad=n.sample('wrong_initial');n.cloud('lab06_wrong_initial')
    n.move(w=.45,duration=4*math.pi/.45);n.wait(1);after=n.sample('after_two_turns');n.cloud('lab06_relocalized')
    writecsv(DATA/'lab06_relocalization.csv',[normal,bad,after])
    print(json.dumps([normal,bad,after]),flush=True)
    n.initpose(*xyz(n.truth),var=.02);n.move(w=.3,duration=3)
    n.destroy_node();rclpy.shutdown()
