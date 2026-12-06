"""Bullet rigid-body simulation, sampled at 24 fps; no AI or Blender physics cache."""
import argparse, json, math, random
from legacy_race import FPS, TEAMS, R, quality
from pathlib import Path

def generate(seed, duration=12):
    import pybullet as p
    rng=random.Random(seed)
    creative=json.loads(Path("creative.json").read_text()) if Path("creative.json").exists() else {}
    teams=[(name,col) for (name,_),col in zip(TEAMS,creative.get("palette",[c for _,c in TEAMS]))]
    pegs=[(round(-2.65+c*1.06+(r%2)*.48+rng.uniform(-.20,.20),3),round(8.0-r*1.05+rng.uniform(-.12,.12),3),creative.get("peg_radius",.17)) for r in range(creative.get("peg_rows",6)) for c in range(6) if abs(-2.65+c*1.06+(r%2)*.48)<3.0 and rng.random()>.20]
    client=p.connect(p.DIRECT)
    if client<0: raise RuntimeError('Bullet connection failed')
    try:
        def call(fn,*a,**kw): return fn(*a,physicsClientId=client,**kw)
        call(p.setGravity,0,2,-8.5); call(p.setTimeStep,1/240)
        call(p.setPhysicsEngineParameter,numSolverIterations=80,deterministicOverlappingPairs=1)
        def body(shape,pos,mass=0,orn=(0,0,0,1)):
            b=call(p.createMultiBody,baseMass=mass,baseCollisionShapeIndex=shape,basePosition=pos,baseOrientation=orn)
            call(p.changeDynamics,b,-1,lateralFriction=.12,restitution=.48,rollingFriction=.001,linearDamping=.02,angularDamping=.02)
            return b
        def box(pos,half): return body(call(p.createCollisionShape,p.GEOM_BOX,halfExtents=half),pos)
        box((0,.48,4.0),(3.5,.20,5.8)); box((0,-.68,4.0),(3.5,.15,5.8))
        box((0,-.12,-1.65),(3.5,.55,.12))
        for x in (-3.45,3.45): box((x,-.12,4.0),(.08,.55,5.8))
        for x,z,r in pegs:
            shape=call(p.createCollisionShape,p.GEOM_CYLINDER,radius=r,height=.85)
            body(shape,(x,-.08,z),orn=p.getQuaternionFromEuler((math.pi/2,0,0)))
        shape=call(p.createCollisionShape,p.GEOM_SPHERE,radius=R)
        ids=[body(shape,(-2.65+i*1.06,-.12,9.25+rng.uniform(0,.08)),1) for i in range(6)]
        for b in ids:
            call(p.resetBaseVelocity,b,linearVelocity=(rng.uniform(-.45,.45),0,-.1))
            call(p.changeDynamics,b,-1,ccdSweptSphereRadius=.20,contactProcessingThreshold=0)
        frames=[]; depths=[]; rotations=[]; order=[]; crossings={}; arrivals={}; impacts=[]
        for f in range(duration*FPS):
            if f>=12:
                for sub in range(10):
                    call(p.stepSimulation)
                    for i,b in enumerate(ids):
                        pos,q=call(p.getBasePositionAndOrientation,b)
                        if i not in crossings and pos[2]<=.55:
                            crossings[i]=f; order.append(i)
                        elif sub==9:
                            force=max((c[9] for c in call(p.getContactPoints,bodyA=b)),default=0)
                            if force>35: impacts.append((f,round(min(force,300),1)))
            row=[]; dep=[]; rot=[]
            for i,b in enumerate(ids):
                (x,y,z),q=call(p.getBasePositionAndOrientation,b)
                row.append([round(x,5),round(z,5)]); dep.append(round(y,5)); rot.append([round(v,6) for v in q])
            frames.append(row); depths.append(dep); rotations.append(rot)
        return dict(seed=seed,fps=FPS,duration=duration,pegs=pegs,teams=teams,creative=creative,frames=frames,depths=depths,rotations=rotations,order=order,crossings=crossings,impacts=impacts,engine='PyBullet 3.2.7')
    finally: p.disconnect(client)

def select(seed,duration=12):
    for n in range(80):
        d=generate(seed+n,duration)
        if quality(d) and all(abs(x)<3.35 and math.isfinite(z) for row in d['frames'] for x,z in row): return d
    raise RuntimeError('No valid Bullet race after 80 attempts; inspect track parameters')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--seed',type=int,default=42); p.add_argument('--duration',type=int,default=12,choices=range(10,61)); p.add_argument('--out',default='race.json'); a=p.parse_args()
    d=select(a.seed,a.duration)
    with open(a.out,'w') as f: json.dump(d,f)
    print(d['engine'],d['seed'],d['crossings'])
