"""Independent original terrain generator.

A passage consists of short rising/falling runs interrupted by deliberately
sparse landing shelves. Fixed sections have stable seeds and authored
constriction zones; intervening sections use the player's route seed.
"""
from random import Random

LENGTH=1760
FIXED=[
    (0,220,((72,105),(143,181))),
    (520,745,((52,94),(133,172))),
    (1090,1290,((36,68),(106,151))),
    (1540,LENGTH,((32,66),(86,118))),
]
MIN_GAP=7
ROUTE_REVISION=4
METERS_PER_COLUMN=5
START_X=15
FORK_INTERVAL=1500
FORKS=tuple(range(START_X+FORK_INTERVAL//METERS_PER_COLUMN,LENGTH-100,FORK_INTERVAL//METERS_PER_COLUMN))
UPPER_MAX=8
LOWER_MIN=15
ENTRANCE_END=70
OPEN_ROOF=-1
OPEN_FLOOR=24

def clip(n,a,b):return max(a,min(b,n))

def _walk(n,rng,start,end,lo,hi,run_lo,run_hi,pads=()):
    """Run-length constrained, piecewise slope profile (unit height per column)."""
    pts=[start]
    direction=rng.choice((-1,1))
    run=rng.randint(run_lo,run_hi)
    for x in range(1,n+1):
        y=pts[-1]
        if any(a<=x<=b for a,b in pads):
            v=y
        else:
            if y<=lo:direction=1
            if y>=hi:direction=-1
            if run<=0:
                direction=-direction
                if y<=lo:direction=1
                if y>=hi:direction=-1
                run=rng.randint(run_lo,run_hi)
                # A rare one-cell pause breaks up the sawtooth without
                # creating an artificial landing shelf.
                if rng.randrange(5)==0:
                    pts.append(clip(y,end-(n-x),end+(n-x)))
                    continue
            v=clip(y+direction,lo,hi)
            run-=1
        # Make each segment's endpoint reachable without a discontinuity.
        pts.append(clip(v,end-(n-x),end+(n-x)))
    return pts

def _shelves(n,rng,first=False,last=False):
    result=[]
    x=22 if first else rng.randint(28,45)
    while x<n-18:
        if last and x>n-120:break
        length=rng.randint(8,12)
        result.append((x,min(x+length,n-8)))
        x+=rng.randint(38,54)
    # The final arena is quiet enough to deal with the sentinel.
    if last:result.append((n-72,n-61))
    return result

def _limit_slopes(heights):
    """Greatest 1-Lipschitz profile no higher than the requested roof."""
    v=list(heights)
    for x in range(1,len(v)):v[x]=min(v[x],v[x-1]+1)
    for x in range(len(v)-2,-1,-1):v[x]=min(v[x],v[x+1]+1)
    return v

def _section(n,rng,zones,first=False,last=False):
    pads=_shelves(n,rng,first,last)
    floor=_walk(n,rng,21,21,11,23,3,9,pads)
    # Open the final boss chamber, but retain the terrain approach.
    if last:
        start=n-39
        for x in range(start,n+1):
            floor[x]=min(21,floor[start]+x-start) if floor[start]<=21 else max(21,floor[start]-(x-start))
    rough_roof=_walk(n,rng,4,4,0,10,3,8)
    # Window-minimum imposes a clearance margin across the *entire* five-cell
    # craft footprint, not merely at its center.
    nearby=[min(floor[max(0,x-5):min(n+1,x+6)]) for x in range(n+1)]
    requested=[]
    for x in range(n+1):
        tight=any(a<=x<=b for a,b in zones)
        pad=any(a-4<=x<=b+4 for a,b in pads)
        limit=nearby[x]-MIN_GAP
        # Deep overhangs occasionally narrow the useful aperture to six rows.
        roof=min(14,limit) if tight else min(rough_roof[x],limit)
        if pad:roof=min(roof,nearby[x]-10)
        if last and x>=n-39:roof=min(roof,4)
        requested.append(max(0,roof))
    requested[0]=requested[-1]=4
    return _limit_slopes(requested),floor,pads

def _open_entrance(roof,floor,pads):
    """Original surface approach: blank sky, rising ground, then a cave roof.

    Offscreen profiles are the limits of the flight field, not landable terrain.
    Blend back to the existing fixed cave by column 70.
    """
    for x in range(ENTRANCE_END):
        roof[x]=max(OPEN_ROOF,roof[ENTRANCE_END]-(ENTRANCE_END-x))
    # An incline enters from below, then a small first recovery shelf.
    for x in range(48):
        if x<37:floor[x]=min(OPEN_FLOOR,18+37-x)
        elif x<=46:floor[x]=18
        else:floor[x]=19
    pads[:]=[(37,46)]+[(a,b) for a,b in pads if a>=48]


def _base_build(seed):
    roof=[0]*LENGTH;floor=[0]*LENGTH;fixed=[False]*LENGTH
    pads=[];zones=[]
    sections=[]
    for i,(a,b,z) in enumerate(FIXED):
        sections.append((a,b,0xC411+i*997,z,True))
        if i+1<len(FIXED):
            c=FIXED[i+1][0];rng=Random(seed ^ (0xA173+i*9973))
            # Random overhangs have two or three narrow stretches.
            ss=range(32,c-b-38,80)
            constrictions=tuple((t+rng.randint(0,8),min(c-b-15,t+rng.randint(22,38))) for t in ss)
            sections.append((b,c,rng.getrandbits(32),constrictions,False))
    for a,b,s,z,known in sections:
        t,f,p=_section(b-a,Random(s),z,first=a==0,last=b==LENGTH)
        roof[a:b]=t[:-1];floor[a:b]=f[:-1]
        fixed[a:b]=[known]*(b-a)
        pads.extend((a+u,a+v) for u,v in p)
        zones.extend((a+u,a+v) for u,v in z)
    _open_entrance(roof,floor,pads)
    return roof,floor,fixed,pads,zones

def _blend(a,b,i,n):
    return round(a+(b-a)*i/n)

def branch_seed(seed,choices):
    # Stable across Python processes; the entire route history matters.
    for c in choices:
        seed=(seed*1664525+1013904223+(1 if c=="U" else 2)*0x9E3779B9)&0xffffffff
    return seed

def build(seed,choices=()):
    """An original route tree. Only the selected suffix is generated.

    Forks open into two navigable lanes around a central rock island. On
    commitment, the unused lane closes and the chosen one blends into a
    history-seeded passage. Earlier terrain is unchanged.
    """
    roof,floor,fixed,pads,zones=_base_build(seed)
    islands={}
    for i,f in enumerate(FORKS):
        # Widen the approach, preserving continuity with the old passage.
        a=f-36
        for x in range(a,f-12):
            roof[x]=_blend(roof[a],0,x-a,24)
            floor[x]=_blend(floor[a],23,x-a,24)
        chosen=choices[i] if i<len(choices) else None
        for x in range(f-12,f+19):
            roof[x],floor[x]=0,23
        # The angular divider separates two tunnels; it is not an enemy.
        # Before commitment its routes extend beyond the visible right edge.
        # Small irregularities in the rock keep it from looking like a platform.
        end_island=f+31 if chosen else f+96
        rock=Random(branch_seed(seed,choices[:i]) ^ f ^ 0x3A7F)
        high,low=11,12
        for x in range(f+4,end_island):
            if x>f+4:
                high=clip(high+rock.choice((-1,0,1)),9,11)
                low=clip(low+rock.choice((-1,0,1)),12,14)
            if chosen and x>=f+26:high,low=10,13
            islands[x]=(high,low)
        pads=[(a,b) for a,b in pads if b<f-36 or a>f+64]
        fixed[f-36:f+65]=[False]*101
        if chosen is None:
            # A neutral two-lane preview; before the gate no choice is made.
            r0,f0=roof[f+120],floor[f+120]
            for x in range(f+19,f+96):
                roof[x],floor[x]=0,23
            for x in range(f+96,f+121):
                roof[x]=_blend(0,r0,x-f-96,24)
                floor[x]=_blend(23,f0,x-f-96,24)
            fixed[f+65:f+121]=[False]*56
            break
        end=FORKS[i+1]-36 if i+1<len(FORKS) else LENGTH
        local=Random(branch_seed(seed,choices[:i+1]))
        n=end-(f+32)
        z=tuple((x,min(n-12,x+local.randint(18,34))) for x in range(76,n-38,75))
        t,b,p=_section(n,local,z,last=end==LENGTH)
        roof[f+32:end]=t[:-1];floor[f+32:end]=b[:-1]
        fixed[f+32:end]=[False]*n
        pads=[(a,b) for a,b in pads if b<f+32 or a>=end]
        pads.extend((f+32+a,f+32+b) for a,b in p if a>=32)
        zones=[(a,b) for a,b in zones if b<f-36 or a>=end]
        zones.extend((f+32+a,f+32+b) for a,b in z)
        # Preserve the full fork geometry and close only the unchosen lane.
        for x in range(f+19,f+32):
            k=x-f-18
            roof[x]=k if chosen=="D" else 0
            floor[x]=23-k if chosen=="U" else 23
        rt,ft=(0,10) if chosen=="U" else (13,23)
        target_roof,target_floor=roof[f+64],floor[f+64]
        for x in range(f+32,f+65):
            roof[x]=_blend(rt,target_roof,x-f-32,32)
            floor[x]=_blend(ft,target_floor,x-f-32,32)
        # The next chamber begins exactly at the generated seam.
        if i+1<len(FORKS):
            roof[end],floor[end]=t[-1],b[-1]
    return roof,floor,fixed,pads,zones,islands
