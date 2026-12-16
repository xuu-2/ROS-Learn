"""Local Qwen command grounding. No keyword-to-class replacement for model inference."""
import json,re,time,queue,threading
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
class QwenGrounder:
    def __init__(self,path,threads=2):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        torch.set_num_threads(threads);self.torch=torch
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
        self.model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,torch_dtype=torch.float32).to('cpu').eval()
    def parse(self,instruction,visible):
        prompt='''你是移动机器人的语言目标解析器。根据用户真正想前往的物体，选择目标英文类别。
只允许输出 bottle（瓶子、水瓶、饮料瓶）、chair（椅子、座椅）、person（人、工作人员）、unknown（不支持的物体）或 ambiguous（没有唯一明确目标）。
注意否定、先后顺序：选择用户最终要去的目标；不要因为当前看见别的物体就改变用户意图。
只输出一个英文类别词，不输出解释。'''
        messages=[{'role':'system','content':prompt},
            {'role':'user','content':'导航指令：请到水瓶那里。'},{'role':'assistant','content':'bottle'},
            {'role':'user','content':'导航指令：靠近那把椅子。'},{'role':'assistant','content':'chair'},
            {'role':'user','content':'导航指令：去那个人身边。'},{'role':'assistant','content':'person'},
            {'role':'user','content':'导航指令：去找冰箱。'},{'role':'assistant','content':'unknown'},
            {'role':'user','content':'导航指令：去那边。'},{'role':'assistant','content':'ambiguous'},
            {'role':'user','content':'导航指令：'+instruction}]

        text=self.tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        inputs=self.tokenizer([text],return_tensors='pt');t=time.perf_counter()
        with self.torch.inference_mode():out=self.model.generate(**inputs,max_new_tokens=12,do_sample=False,pad_token_id=self.tokenizer.eos_token_id)
        raw=self.tokenizer.decode(out[0][inputs['input_ids'].shape[-1]:],skip_special_tokens=True).strip()
        target=raw.strip(' .\n\t"').lower()
        if target not in {'bottle','chair','person','unknown','ambiguous'}:target='invalid_output'
        return {'target_class':target,'raw_model_output':raw,'inference_wall_s':time.perf_counter()-t,'model':'Qwen/Qwen2.5-0.5B-Instruct','input_kind':'text instruction; YOLO is used independently for visual confirmation'}
class LanguageNode(Node):
    def __init__(self):
        super().__init__('semantic_language')
        self.declare_parameter('model_path','');self.declare_parameter('torch_threads',2)
        self.work=queue.Queue(maxsize=1);self.results=queue.Queue()
        self.pub=self.create_publisher(String,'/semantic/intent',10);self.status=self.create_publisher(String,'/semantic/model_status',10)
        self.ready=False;self.failed=None
        self.create_subscription(String,'/semantic/request',self.receive,10)
        self.create_timer(.1,self.flush)
        threading.Thread(target=self.worker,daemon=True).start()
    def receive(self,msg):
        try:req=json.loads(msg.data)
        except ValueError:return
        if self.work.full():
            self.results.put({'request_id':req.get('request_id'),'error':'language_queue_busy','target_class':'unknown'});return
        self.work.put(req)
    def worker(self):
        try:
            grounder=QwenGrounder(self.get_parameter('model_path').value,self.get_parameter('torch_threads').value);self.ready=True
            while rclpy.ok():
                req=self.work.get()
                try:self.results.put({'request_id':req['request_id'],**grounder.parse(req['instruction'],req.get('visible_objects',[]))})
                except Exception as e:self.results.put({'request_id':req.get('request_id'),'error':str(e),'target_class':'unknown'})
        except Exception as e:self.failed=str(e)
    def flush(self):
        self.status.publish(String(data=json.dumps({'ready':self.ready,'error':self.failed})))
        while not self.results.empty():self.pub.publish(String(data=json.dumps(self.results.get(),ensure_ascii=False)))
def main(args=None):
    rclpy.init(args=args);n=LanguageNode()
    try:rclpy.spin(n)
    except KeyboardInterrupt:pass
    finally:
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
