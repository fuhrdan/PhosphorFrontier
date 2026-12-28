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
ROUTE_REVISION=8
METERS_PER_COLUMN=5
START_X=15
FORK_INTERVAL=1500
FORKS=tuple(range(START_X+FORK_INTERVAL//METERS_PER_COLUMN,LENGTH-100,FORK_INTERVAL//METERS_PER_COLUMN))
UPPER_MAX=8
LOWER_MIN=15
FORK_SHARED=46
FORK_MERGE=60
FORK_TRANSITION=92
ENTRANCE_END=70
ENTRANCE_FLOOR_END=86
OPEN_FLOOR_UNTIL=43
FIRST_SHELF_START=59
FIRST_SHELF_END=69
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

def _open_entrance(roof,floor,pads,legacy=False):
    """Open surface approach with a later, gentler rising floor.

    The ceiling keeps its original approach. The floor stays below the
    screen longer, climbs one row every three columns, then meets a short
    landing shelf. It blends back into the original fixed floor by x=86.
    The legacy option is only for validating pre-v0.9.4 checkpoints.
    """
    for x in range(ENTRANCE_END):
        roof[x]=max(OPEN_ROOF,roof[ENTRANCE_END]-(ENTRANCE_END-x))
    if legacy:
        for x in range(48):
            if x<37:floor[x]=min(OPEN_FLOOR,18+37-x)
            elif x<=46:floor[x]=18
            else:floor[x]=19
        pads[:]=[(37,46)]+[(a,b) for a,b in pads if a>=48]
        return

    original_end=floor[ENTRANCE_FLOOR_END]
    for x in range(ENTRANCE_FLOOR_END):
        if x<=OPEN_FLOOR_UNTIL:floor[x]=OPEN_FLOOR
        elif x<FIRST_SHELF_START:floor[x]=23-(x-OPEN_FLOOR_UNTIL-1)//3
        elif x<=FIRST_SHELF_END:floor[x]=18
        else:
            floor[x]=_blend(18,original_end,x-FIRST_SHELF_END,ENTRANCE_FLOOR_END-FIRST_SHELF_END)
    pads[:]=[(FIRST_SHELF_START,FIRST_SHELF_END)]+[(a,b) for a,b in pads if a>=ENTRANCE_FLOOR_END]

def _base_build(seed,legacy_entrance=False):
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
    _open_entrance(roof,floor,pads,legacy_entrance)
    return roof,floor,fixed,pads,zones

def _blend(a,b,i,n):
    return round(a+(b-a)*i/n)

def branch_seed(seed,choices):
    # Stable across Python processes; the entire route history matters.
    for c in choices:
        seed=(seed*1664525+1013904223+(1 if c=="U" else 2)*0x9E3779B9)&0xffffffff
    return seed

def _rough_chamber(seed,length):
    """Long uneven contours, with ample clearance for both flight lanes."""
    rng=Random(seed)
    roof=[0];floor=[23]
    for i in range(1,length):
        if i%3==0:
            roof.append(clip(roof[-1]+rng.choice((-1,0,1)),0,2))
            floor.append(clip(floor[-1]+rng.choice((-1,0,1)),21,23))
        else:
            roof.append(roof[-1]);floor.append(floor[-1])
    return roof,floor

def _flood_branch(f,end,water,last=False):
    """Dive through the lower mouth, then stay in a flooded tunnel.

    Waterlines are screen-relative: as the camera follows the sub down,
    the surface rises out of view. An ordinary lower segment resurfaces
    near the next junction; a final lower segment stays submerged.
    """
    for x in range(f,end):
        if x<f+FORK_MERGE:
            y=15
        elif x<f+FORK_TRANSITION:
            y=_blend(15,-1,x-f-FORK_MERGE,FORK_TRANSITION-FORK_MERGE)
        elif not last and x>=end-24:
            y=_blend(-1,24,x-end+24,24)
        else:
            y=-1
        water[x]=y

def _recovery_shelf(roof,floor,f,pads):
    # Guaranteed short recovery opportunity immediately after a branch.
    a,b=f+93,f+123
    old_a,old_b=floor[a],floor[b]
    roof_a,roof_b=roof[a],roof[b]
    level=21
    for x in range(a,b+1):
        if x<a+10:
            floor[x]=_blend(old_a,level,x-a,10)
            roof[x]=_blend(roof_a,5,x-a,10)
        elif x<=a+20:
            floor[x]=level;roof[x]=5
        else:
            floor[x]=_blend(level,old_b,x-a-20,10)
            roof[x]=_blend(5,roof_b,x-a-20,10)
    pads.append((a+10,a+20))

def build(seed,choices=(),*,legacy_entrance=False):
    """Original branching rock contours and seeded upper/lower habitats."""
    roof,floor,fixed,pads,zones=_base_build(seed,legacy_entrance)
    islands={};water={}
    for i,f in enumerate(FORKS):
        history=choices[:i]
        a=f-36
        chosen=choices[i] if i<len(choices) else None
        chamber_top,chamber_bottom=_rough_chamber(branch_seed(seed,history)^f^0x39CC,108)
        # Identical near-junction geometry before and after commitment.
        for x in range(a,f-12):
            roof[x]=_blend(roof[a],chamber_top[0],x-a,24)
            floor[x]=_blend(floor[a],chamber_bottom[0],x-a,24)
        end_island=f+FORK_MERGE if chosen else f+96
        for x in range(f-12,end_island):
            roof[x],floor[x]=chamber_top[x-f+12],chamber_bottom[x-f+12]
        rock=Random(branch_seed(seed,history)^f^0x3A7F)
        high,low=11,12
        for x in range(f+4,end_island):
            if x==f+5:
                high,low=10,13
            elif x>f+5 and (x-f-5)%3==0:
                high=clip(high+rock.choice((-1,0,1)),9,11)
                low=clip(low+rock.choice((-1,0,1)),12,14)
            if chosen and x>=f+FORK_SHARED+5:high,low=10,13
            islands[x]=(high,low)
        pads=[(a,b) for a,b in pads if b<f-36 or a>f+FORK_TRANSITION]
        fixed[f-36:f+FORK_TRANSITION+1]=[False]*(36+FORK_TRANSITION+1)
        if chosen is None:
            r0,f0=roof[f+120],floor[f+120]
            for x in range(f+96,f+121):
                roof[x]=_blend(roof[f+95],r0,x-f-95,25)
                floor[x]=_blend(floor[f+95],f0,x-f-95,25)
            fixed[f+FORK_TRANSITION+1:f+121]=[False]*(120-FORK_TRANSITION)
            break
        end=FORKS[i+1]-36 if i+1<len(FORKS) else LENGTH
        local=Random(branch_seed(seed,choices[:i+1]))
        n=end-(f+32)
        z=tuple((x,min(n-12,x+local.randint(18,34))) for x in range(76,n-38,75))
        t,b,p=_section(n,local,z,last=end==LENGTH)
        roof[f+FORK_MERGE:end]=t[FORK_MERGE-32:-1]
        floor[f+FORK_MERGE:end]=b[FORK_MERGE-32:-1]
        fixed[f+FORK_MERGE:end]=[False]*(end-f-FORK_MERGE)
        pads=[(a,b) for a,b in pads if b<f+FORK_MERGE or a>=end]
        pads.extend((f+32+a,f+32+b) for a,b in p if a>=FORK_TRANSITION-32)
        zones=[(a,b) for a,b in zones if b<f-36 or a>=end]
        zones.extend((f+32+a,f+32+b) for a,b in z)
        # Past the shared fork, the rejected lane pinches shut gradually.
        ra,fa=roof[f+FORK_SHARED-1],floor[f+FORK_SHARED-1]
        rt,ft=(0,10) if chosen=="U" else (13,23)
        for x in range(f+FORK_SHARED,f+FORK_MERGE):
            k=x-f-FORK_SHARED+1
            roof[x]=_blend(ra,rt,k,FORK_MERGE-FORK_SHARED+1)
            floor[x]=_blend(fa,ft,k,FORK_MERGE-FORK_SHARED+1)
        tr,tf=roof[f+FORK_TRANSITION],floor[f+FORK_TRANSITION]
        for x in range(f+FORK_MERGE,f+FORK_TRANSITION+1):
            roof[x]=_blend(rt,tr,x-f-FORK_MERGE,FORK_TRANSITION-FORK_MERGE)
            floor[x]=_blend(ft,tf,x-f-FORK_MERGE,FORK_TRANSITION-FORK_MERGE)
        _recovery_shelf(roof,floor,f,pads)
        # A lower route is a sustained submerged tunnel, not a pool.
        if chosen=="D":
            _flood_branch(f,end,water,end==LENGTH)
        if i+1<len(FORKS):
            roof[end],floor[end]=t[-1],b[-1]
    return roof,floor,fixed,pads,zones,islands,water
