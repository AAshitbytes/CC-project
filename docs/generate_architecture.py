from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
im=Image.new("RGB",(1500,1000),"#f3f6fb")
d=ImageDraw.Draw(im)
normal="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def text(x,y,s,size=22,b=False,color="#172b45",anchor="mm"): d.text((x,y),s,font=ImageFont.truetype(bold if b else normal,size),fill=color,anchor=anchor)
def box(xy,fill,edge):d.rounded_rectangle(xy,20,fill,edge,width=3)
def arrow(x1,y1,x2,y2):
 import math
 d.line((x1,y1,x2,y2),fill="#6481a0",width=4)
 a=math.atan2(y2-y1,x2-x1)
 d.polygon([(x2,y2),(x2-15*math.cos(a-.45),y2-15*math.sin(a-.45)),(x2-15*math.cos(a+.45),y2-15*math.sin(a+.45))],fill="#6481a0")
text(750,55,"CloudBridge · Simple Hybrid Cloud",40,True)
text(750,101,"One VirtualBox VM  +  One Azure VM",25,color="#58708b")
box((450,145,1050,230),"#e6effe","#a7bddd")
text(750,175,"Laptop browser",26,True);text(750,207,"SSH tunnel to dashboard and Jenkins",19,color="#526985")
arrow(750,230,750,300)
box((70,300,750,750),"#e6f4eb","#97c6a9")
box((795,300,1430,750),"#e7f0ff","#95b6dd")
text(410,340,"PRIVATE · VirtualBox Ubuntu VM",26,True,"#236341")
text(1113,340,"PUBLIC · Azure Ubuntu VM",26,True,"#25578b")
for y,title,sub in [(390,"CloudBridge dashboard","FastAPI + SQLite"),(480,"Jenkins pipeline","Build · Test · Deploy"),(570,"Docker application","Sample app :8081")]:
 box((115,y,705,y+65),"#ffffff","#c3d6c9");text(410,y+21,title,21,True);text(410,y+46,sub,17,color="#586f68")
box((840,410,1385,490),"#ffffff","#bed1e8");text(1112,438,"Azure Network Security Group",21,True);text(1112,466,"One-time allow for trusted IP + ports",17,color="#586d86")
box((840,525,1385,610),"#ffffff","#bed1e8");text(1112,550,"Docker application",21,True);text(1112,580,"Sample app :8081",17,color="#586d86")
box((115,665,705,725),"#f8fffa","#b5d4bf");text(410,695,"UFW · dashboard managed rules",20,True,"#286749")
box((840,665,1385,725),"#f8fbff","#b7cde8");text(1112,695,"UFW · dashboard managed rules",20,True,"#285b91")
arrow(750,520,795,520)
text(770,485,"SSH",16,True)
text(750,810,"Deploy: Private  /  Public  /  Both",28,True)
text(750,860,"UFW rules are edited in the dashboard. Azure NSG rules also apply.",21,color="#50677f")
text(750,905,"The SSH link is for deployment; a private VPN is not automatically configured.",19,color="#50677f")
im.save(Path(__file__).with_name("architecture.png"))
