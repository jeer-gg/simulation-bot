"""HUD and local 2D preview of the exact same physics data (not a Blender render)."""
import argparse,json,math,os,subprocess
from PIL import Image,ImageDraw,ImageFont
W,H=540,960
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(n,b=True): return ImageFont.truetype(FONT if b else REG,n)
def centered(d,x,y,t,n,fill='white',b=True): d.text((x,y),t,font=font(n,b),fill=fill,anchor='mm')
def xy(x,z): return (W/2+x*H/13.8,H/2-(z-4.5)*H/13.8)
def hud(data,f):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((16,14,524,108),18,fill=(12,22,37,245),outline=(66,100,125,255),width=2)
    centered(d,270,36,'MARBLE WORLD',15,'#83e3df'); centered(d,270,70,data.get('creative',{}).get('hook','¿QUÉ PAÍS GANARÁ?')[:45],17)
    d.rounded_rectangle((25,115,515,146),12,fill=(12,22,37,230)); d.rounded_rectangle((31,121,31+478*min(1,(f+1)/len(data['frames'])),140),8,fill='#32cbbd')
    cross={int(k):v for k,v in data['crossings'].items()}; finished=[i for i in data['order'] if cross[i]<=f]
    for i,(x,z) in enumerate(data['frames'][f]):
        a,b=xy(x,z); centered(d,a,b-25,data['teams'][i][0],12,'white')
    d.rounded_rectangle((16,855,524,945),16,fill=(12,22,37,247),outline=(66,100,125,255),width=2)
    lead=min(range(6),key=lambda i:data['frames'][f][i][1])
    title='¡PREPARADOS!' if f<12 else ('GANADOR: '+data['teams'][finished[0]][0] if finished else 'LÍDER: '+data['teams'][lead][0]); centered(d,270,875,title,20,'#f5d785')
    for j,(name,col) in enumerate(data['teams']):
        x=55+j*86; d.ellipse((x-8,899,x+8,915),fill=col); centered(d,x,929,(str(finished.index(j)+1)+'. ' if j in finished else '')+name,13)
    if os.path.isfile('assets/studio.hdr'): centered(d,270,835,'Powered by Poly Haven',10,'#d3dce7')
    return im

def preview(data,f):
    im=Image.new('RGBA',(W,H),'#091421'); d=ImageDraw.Draw(im)
    l,t=xy(-3.5,9.7); r,b=xy(3.5,-1.65); d.rounded_rectangle((l,t,r,b),16,fill='#173448',outline='#3e8190',width=6)
    for x,z,pr in data['pegs']:
        a,b=xy(x,z); q=pr*H/13.8; d.ellipse((a-q+2,b-q+4,a+q+2,b+q+4),fill='#102130'); d.ellipse((a-q,b-q,a+q,b+q),fill='#dba75a',outline='#ffda94',width=2)
    for i in range(14):
        for j in range(2):
            a,b=xy(-3.5+i*.5,.2+j*.2); c,e=xy(-3.0+i*.5,.4+j*.2); d.rectangle((a,e,c,b),fill='#e3ebed' if (i+j)%2==0 else '#101821')
    for i,(x,z) in enumerate(data['frames'][f]):
        a,b=xy(x,z); q=.25*H/13.8; col=data['teams'][i][1]; d.ellipse((a-q+3,b-q+5,a+q+3,b+q+5),fill='#0b1520'); d.ellipse((a-q,b-q,a+q,b+q),fill=col,outline='#d8e7ed',width=1); d.ellipse((a-q*.55,b-q*.65,a-q*.05,b-q*.15),fill='#e8f4ff')
    return Image.alpha_composite(im,hud(data,f)).convert('RGB')
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['preview','overlay'],default='preview'); p.add_argument('--output',default='preview.mp4'); a=p.parse_args(); data=json.load(open('race.json'))
    if a.mode=='overlay':
        os.makedirs('hud',exist_ok=True)
        for f in range(len(data['frames'])): hud(data,f).save(f'hud/frame_{f+1:04d}.png')
    else:
        cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(data['fps']),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',a.output]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for f in range(len(data['frames'])): proc.stdin.write(preview(data,f).tobytes())
        proc.stdin.close(); assert proc.wait()==0
