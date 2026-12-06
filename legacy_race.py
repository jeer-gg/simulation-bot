"""Deterministic 2D rigid-disc physics, shared by preview and Blender."""
import math, random, json, argparse
FPS=24
TEAMS=[('RD','#ef4059'),('MEX','#37d59b'),('COL','#ffce46'),('ARG','#62b6ff'),('BRA','#a5df42'),('ESP','#c48bff')]
R=.25

def generate(seed, duration=12):
    rng=random.Random(seed)
    pegs=[(round(-2.85+c*1.12+(r%2)*.45+rng.uniform(-.12,.12),3),round(8.1-r*1.02,3),.18) for r in range(7) for c in range(6) if -3.1 < -2.85+c*1.12+(r%2)*.45 < 3.1]
    balls=[[ -2.65+i*1.06,9.25+rng.uniform(0,.12),rng.uniform(-.35,.35),0.] for i in range(6)]
    frames=[]; order=[]; crossings={}; dt=1/(FPS*8)
    for frame in range(duration*FPS):
        for sub in range(8):
            if frame < FPS/2: continue
            for i,b in enumerate(balls):
                if i in crossings: continue
                b[3]-=8.5*dt; b[2]*=.999; b[0]+=b[2]*dt; b[1]+=b[3]*dt
                if abs(b[0])>3.15: b[0]=math.copysign(3.15,b[0]); b[2]=-b[2]*.8
                for px,pz,pr in pegs:
                    dx=b[0]-px; dz=b[1]-pz; d=math.hypot(dx,dz); lim=R+pr
                    if d<lim:
                        nx,nz=(dx/d,dz/d) if d>1e-8 else (1.,0.)
                        b[0]=px+nx*(lim+.001); b[1]=pz+nz*(lim+.001)
                        dot=b[2]*nx+b[3]*nz
                        if dot<0: b[2]-=1.35*dot*nx; b[3]-=1.35*dot*nz
                        # Small deterministic lateral perturbation prevents symmetric resting.
                        b[2]+=rng.uniform(-.30,.30)
                if b[1]<=.55:
                    crossings[i]=frame; order.append(i); b[1]=.55; b[2]=b[3]=0
            for i,a in enumerate(balls):
                if i in crossings: continue
                for j in range(i):
                    if j in crossings: continue
                    b=balls[j]; dx=a[0]-b[0]; dz=a[1]-b[1]; d=math.hypot(dx,dz)
                    if 1e-8<d<2*R:
                        nx,nz=dx/d,dz/d; overlap=(2*R-d+.001)/2
                        a[0]+=nx*overlap; a[1]+=nz*overlap; b[0]-=nx*overlap; b[1]-=nz*overlap
                        dot=(a[2]-b[2])*nx+(a[3]-b[3])*nz
                        if dot<0:
                            impulse=-.85*dot; a[2]+=impulse*nx; a[3]+=impulse*nz; b[2]-=impulse*nx; b[3]-=impulse*nz
        positions=[]
        for i,b in enumerate(balls):
            if i in crossings:
                u=min(1.,(frame-crossings[i])/(FPS*.45)); u=u*u*(3-2*u)
                slot=-2.65+order.index(i)*1.06
                positions.append([round(b[0]+(slot-b[0])*u,4),round(.55-1.0*u,4)])
            else: positions.append([round(b[0],4),round(b[1],4)])
        frames.append(positions)
    return dict(seed=seed,fps=FPS,duration=duration,pegs=pegs,teams=TEAMS,frames=frames,order=order,crossings=crossings)

def quality(d):
    times=list(d['crossings'].values()); fps=d['fps']; total=len(d['frames'])
    return len(times)==6 and min(times)>=2*fps and max(times)<total-fps and max(times)-min(times)>=fps//3

def select(seed,duration=12):
    for n in range(100):
        d=generate(seed+n,duration)
        if quality(d): return d
    raise RuntimeError('No race passed quality gate in 100 attempts')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--seed',type=int,default=42); p.add_argument('--duration',type=int,default=12,choices=range(10,21)); p.add_argument('--out',default='race.json'); a=p.parse_args()
    d=select(a.seed,a.duration); open(a.out,'w').write(json.dumps(d)); print('Selected seed',d['seed'],'finish frames',d['crossings'])
