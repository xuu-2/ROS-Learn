from pathlib import Path
import subprocess,os,signal,time,sys
root=Path(__file__).resolve().parents[2];logs=root/'submission/logs'
procs=[]
def start(args,name):
    f=open(logs/name,'w');p=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True);procs.append((p,f))
def run(args,name):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=25)
    (logs/name).write_text('$ '+' '.join(args)+'\n'+p.stdout);return p
try:
    start(['ros2','run','demo_nodes_cpp','add_two_ints_server'],'lab02_server.log')
    start([sys.executable,str(root/'tools/labs/hello_ros.py')],'lab02_greeter.log')
    start([sys.executable,str(root/'tools/labs/greet_subscriber.py')],'lab02_subscriber.log')
    start([sys.executable,str(root/'tools/labs/count_action.py')],'lab02_action_server.log')
    time.sleep(4)
    p=run(['ros2','service','call','/add_two_ints','example_interfaces/srv/AddTwoInts','{a: 3, b: 4}'],'lab02_service.log');assert 'sum=7' in p.stdout
    p=run(['ros2','action','send_goal','/count','example_interfaces/action/Fibonacci','{order: 8}','--feedback'],'lab02_action.log');assert 'SUCCEEDED' in p.stdout
    p=run(['ros2','topic','echo','/greet','std_msgs/msg/String','--once'],'lab02_echo.log');assert 'hello from lab02' in p.stdout
finally:
    for p,f in procs:
        os.killpg(p.pid,signal.SIGINT)
    for p,f in procs:
        try:p.wait(timeout=6)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM)
        f.close()
