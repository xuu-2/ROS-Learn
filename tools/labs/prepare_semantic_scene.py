"""Build a labelled landmark simulation and an engineering occupancy map, not a fake SLAM map."""
from pathlib import Path
import xml.etree.ElementTree as ET,json,yaml
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];pkg=R/'src/course_ugv'
modeldir=pkg/'models/semantic_landmarks';(modeldir/'materials/scripts').mkdir(parents=True,exist_ok=True);(modeldir/'materials/textures').mkdir(parents=True,exist_ok=True)
(modeldir/'model.config').write_text('<model><name>semantic_landmarks</name><version>1.0</version><sdf version="1.6">model.sdf</sdf></model>')
(modeldir/'model.sdf').write_text('<sdf version="1.6"><model name="semantic_landmarks"><static>true</static><link name="unused"/></model></sdf>')
mat=''
for name in ['bottle','chair','person']:
    mat+=('material Semantic/'+name+'\n{\n technique\n {\n  pass\n  {\n   lighting off\n   texture_unit\n   {\n    texture '+name+'.jpg\n   }\n  }\n }\n}\n')

(modeldir/'materials/scripts/semantic.material').write_text(mat)
root=ET.Element('sdf',version='1.6');world=ET.SubElement(root,'world',name='semantic_room')
for name in ['ground_plane','sun']:ET.SubElement(ET.SubElement(world,'include'),'uri').text='model://'+name
physics=ET.SubElement(world,'physics',type='ode');ET.SubElement(physics,'max_step_size').text='.001';ET.SubElement(physics,'real_time_update_rate').text='1000'
scene=ET.SubElement(world,'scene');ET.SubElement(scene,'shadows').text='false'
plugin=ET.SubElement(world,'plugin',name='truth',filename='libgazebo_ros_state.so');ET.SubElement(ET.SubElement(plugin,'ros'),'namespace').text='/gazebo';ET.SubElement(plugin,'update_rate').text='20'
rectangles=[]
def box(name,x,y,z,sx,sy,sz,texture=None):
    model=ET.SubElement(world,'model',name=name);ET.SubElement(model,'static').text='true';ET.SubElement(model,'pose').text=f'{x} {y} {z} 0 0 0'
    link=ET.SubElement(model,'link',name='link')
    for kind in ['collision','visual']:
        e=ET.SubElement(link,kind,name=kind);ET.SubElement(ET.SubElement(ET.SubElement(e,'geometry'),'box'),'size').text=f'{sx} {sy} {sz}'
        if kind=='visual':
            m=ET.SubElement(e,'material')
            if texture:
                script=ET.SubElement(m,'script')
                ET.SubElement(script,'uri').text='model://semantic_landmarks/materials/scripts'
                ET.SubElement(script,'uri').text='model://semantic_landmarks/materials/textures'
                ET.SubElement(script,'name').text='Semantic/'+texture
            else:ET.SubElement(m,'ambient').text='.65 .65 .65 1';ET.SubElement(m,'diffuse').text='.65 .65 .65 1'
    rectangles.append((x-sx/2,y-sy/2,x+sx/2,y+sy/2))
box('west',-4.5,0,.6,.12,7.,1.2);box('east',4.5,0,.6,.12,7.,1.2)
box('north',0,3.5,.6,9.,.12,1.2);box('south',0,-3.5,.6,9.,.12,1.2)
box('obstacle',-.8,0,.3,.5,.8,.6)
stations={}
for cls,y in [('bottle',1.8),('chair',0.),('person',-1.8)]:
    box('landmark_'+cls,2.,y,.35,.04,1.2,.65,cls)
    stations[cls]={'landmark':[2.,y],'approach':[.4,y+.2,0.],'representation':'COCO object photograph on a textured 3D landmark board'}
ET.indent(root);(pkg/'worlds/semantic_room.world').write_text(ET.tostring(root,encoding='unicode'))
im=Image.new('L',(190,150),254);draw=ImageDraw.Draw(im)
def pix(x,y):return ((x+4.75)/.05,150-(y+3.75)/.05)
for x1,y1,x2,y2 in rectangles:
    a=pix(x1,y2);b=pix(x2,y1);draw.rectangle([*a,*b],fill=0)
(pkg/'maps').mkdir(exist_ok=True);im.save(pkg/'maps/semantic_map.pgm')
(pkg/'maps/semantic_map.yaml').write_text(yaml.safe_dump({'image':'semantic_map.pgm','mode':'trinary','resolution':.05,'origin':[-4.75,-3.75,0.],'negate':0,'occupied_thresh':.65,'free_thresh':.25},sort_keys=False))
nav=yaml.safe_load((pkg/'config/lab08_A.yaml').read_text());nav['amcl']['ros__parameters'].update(set_initial_pose=True,initial_pose={'x':-2.,'y':-.5,'z':0.,'yaw':0.})
(pkg/'config/semantic_nav2.yaml').write_text(yaml.safe_dump(nav,sort_keys=False))
cfg={'/**':{'ros__parameters':{'use_sim_time':True,'stations_json':json.dumps(stations),'understanding_timeout':60.,'navigation_timeout':90.,'visual_timeout':30.,'detection_max_age':1.,'stop_area_ratio':.12,'stop_distance':.85,'align_tolerance':.1,'servo_speed':.06,'angular_gain':.7,'conf':.23,'max_rate_hz':4.,'torch_threads':2}}}
(pkg/'config/semantic.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True))
(R/'submission/project2/data/scene_manifest.json').write_text(json.dumps({'map_source':'rasterized known simulator geometry; not SLAM output','stations':stations,'start':[-2.,-.5,0.],'rectangles':rectangles},indent=2))
print('Semantic world, map and configuration generated')
