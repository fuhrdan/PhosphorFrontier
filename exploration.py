"""Original side tunnels and persistent terminal expedition chart."""
from dataclasses import dataclass
from random import Random
from terrain import FORKS, LENGTH, START_X, METERS_PER_COLUMN, branch_seed

CACHE_SALVAGE=4
SECRET_COUNT=len(FORKS)-1

def blend(a,b,k,n):
    return round(a+(b-a)*k/n)

def meters(x):
    return max(0,(x-START_X)*METERS_PER_COLUMN)

@dataclass(frozen=True)
class Secret:
    key: str
    index: int
    side: str
    start: int
    end: int
    mouth: int
    exit: int
    ridge_start: int
    ridge_end: int
    cache_x: int
    cache_y: int

    @property
    def crack_left(self):return self.mouth+2
    @property
    def crack_right(self):return self.mouth+17
    @property
    def upper(self):return self.side=="U"
    @property
    def shot(self):return "W" if self.upper else "S"

def prepare_secrets(seed,choices,roof,floor):
    """Shape a normal route around a sealed, parallel side tunnel.

    The final sector remains the sentinel arena. The four earlier sectors
    have independently seeded, optional bypasses. Closed terrain is always
    navigable, and opening a bypass never removes the original main lane.
    """
    sites={}
    for i,c in enumerate(choices[:SECRET_COUNT]):
        f=FORKS[i]
        rng=Random(branch_seed(seed,choices[:i+1])^0x53CA)
        offset=rng.randint(0,4)
        start=f+125
        mouth=f+147+offset
        exit=f+229+offset
        end=f+248
        site=Secret("".join(choices[:i+1]),i,c,start,end,mouth,exit,
                    mouth+34,mouth+55,mouth+44,5 if c=="U" else 18)
        sites[site.key]=site
        old_top_a,old_floor_a=roof[start],floor[start]
        old_top_b,old_floor_b=roof[end],floor[end]
        # Consecutive small angular runs rather than a long flat rectangle.
        main_top,main_floor=(12,22) if site.upper else (1,11)
        for x in range(start,end+1):
            if x<mouth:
                r=blend(old_top_a,main_top,x-start,mouth-start)
                v=blend(old_floor_a,main_floor,x-start,mouth-start)
            elif x<=exit:
                k=x-mouth
                r=main_top+int(k//5%4==1)
                v=main_floor+int(k//7%4==2)
                if not site.upper:
                    v=main_floor-int(k//6%4==1)
                # Use the natural main profile at the end of the transition.
                if x==exit:r,v=main_top,main_floor
            else:
                r=blend(main_top,old_top_b,x-exit,end-exit)
                v=blend(main_floor,old_floor_b,x-exit,end-exit)
            roof[x],floor[x]=r,v
    return sites

def open_secret(site,roof,floor,islands):
    """Carve a wide transfer opening, separated bypass and physical rejoin."""
    edge=roof if site.upper else floor
    a,b=edge[site.mouth],edge[site.exit]
    deep=0 if site.upper else 23
    for x in range(site.mouth,site.exit+1):
        original=edge[x]
        if x<site.mouth+16:value=blend(a,deep,x-site.mouth,16)
        elif x>site.exit-16:value=blend(deep,b,x-site.exit+16,16)
        else:value=deep
        edge[x]=value
        if site.ridge_start<=x<=site.ridge_end:
            # Main corridor bounds are preserved by this interior ridge.
            if site.upper:islands[x]=(9+int((x-site.ridge_start)//5%3==1),original)
            else:islands[x]=(original,13+int((x-site.ridge_start)//6%3==1))

def chart(game):
    """An 80x25 ASCII route chart. Unchosen branches remain unsurveyed."""
    if game.chart_page=="terrain":return terrain_chart(game)
    lines=[""]*25
    def put(i,s,center=False):
        lines[i]=s[:80].center(80) if center else s[:80].ljust(80)
    total=meters(LENGTH-20)
    survey=meters(game.surveyed)
    pos=meters(game.wx)
    put(0,"PHOSPHOR FRONTIER / EXPEDITION CHART",True)
    put(1,"="*80)
    put(2,f"  Position {pos:5d}m   Surveyed {survey:5d}m   Salvage {game.salvage:<4}  Route {''.join(game.choices) or '-'}")
    n=48
    filled=min(n,round(n*survey/max(1,total)))
    marker=min(n-1,round((n-1)*pos/max(1,total)))
    bar=list("#"*filled+"."*(n-filled));bar[marker]="@"
    put(3,f"  0m [{''.join(bar)}] {total}m")
    put(4,"      # charted   . unexplored   @ your craft")
    put(5,"-"*80)
    put(6,"  JUNCTION       UPPER / ROOSTS       LOWER / ABYSS        SIDE PASSAGE")
    for i,f in enumerate(FORKS):
        chosen=game.choices[i] if i<len(game.choices) else None
        def lane(c):
            return "[*] SELECTED" if chosen==c else "[ ] unvisited"
        passage="--"
        key="".join(game.choices[:i+1])
        if key in game.collected_secrets:passage="CACHE RECOVERED"
        elif key in game.route.opened:passage="OPEN / CACHE UNCLAIMED"
        elif i<SECRET_COUNT and chosen and key in game.sighted_secrets:passage="FISSURE FOUND"
        put(7+i*2,f"  {meters(f):5d}m  +-- U {lane('U'):<15} D {lane('D'):<15} {passage}")
        put(8+i*2,"         |"+("     continuing surveyed passage" if chosen else "     awaiting exploration"))
    put(17,"-"*80)
    stations=sorted(game.stations)
    put(18,f"  SERVICE BEACONS: {len(stations)} recorded     CACHES: {len(game.collected_secrets)} recovered")
    if stations:
        index=min(game.chart_index,len(stations)-1)
        target=stations[index]
        prev="   <" if index>0 else "    "
        nxt=">" if index<len(stations)-1 else " "
        put(19,f"  {prev} Beacon {index+1}/{len(stations)}  [{meters(target)}m  {'SUBMERGED' if game.route.immersed(target,game.route.landing_y(target)) else 'DRY'}]  {nxt}")
    else:put(19,"  No serviced landing beacons yet.")
    if game.landed and game.repaired and stations:
        put(20,"  Up/Down or J/K selects beacon; ENTER revisits it.")
    else:put(20,"  Revisit beacons only from a fully serviced landing.")
    put(21,"  "+(game.chart_message or "Chart and discoveries are saved at serviced landings."))
    put(22,"  "+("PRACTICE - no real save changes." if game.practice else "Unvisited branches remain unknown; choices cannot be changed."))
    put(23,"-"*80)
    put(24,"[V / TAB / ESC] CLOSE    [L] TERRAIN    [ENTER] REVISIT",True)
    return "\n".join(s.ljust(80) for s in lines)

def terrain_chart(game):
    """Plot actual charted rock profiles; hide the unsurveyed part of a sector."""
    cells=[[" "]*76 for _ in range(17)]
    span=FORKS[0]-START_X
    sector=game.chart_sector
    left=START_X+sector*span
    right=min(LENGTH-1,left+span-1)
    def sy(y):return min(16,max(0,round(y*16/23)))
    def sx(x):return min(75,max(0,round((x-left)*75/max(1,right-left))))
    def paint(x,y,ch):
        if left<=x<=right and x<=game.surveyed:
            cells[sy(y)][sx(x)]=ch
    for i in range(76):
        x=left+round(i*(right-left)/75)
        if x>game.surveyed:
            for j in (2,6,10,14):cells[j][i]="."
            continue
        roof,floor=game.route.top[x],game.route.bottom[x]
        if roof>=0:cells[sy(roof)][i]="#"
        if floor<24:cells[sy(floor)][i]="#"
        if x in game.route.islands:
            a,b=game.route.islands[x]
            for j in range(sy(a),sy(b)+1):cells[j][i]="#"
        if x in game.route.water and i%3==0:
            level=game.route.water[x]
            y=max(roof+1,level)
            if y<floor and cells[sy(y)][i]==" ":cells[sy(y)][i]="~"
    for x in sorted(game.stations):
        paint(x,game.route.landing_y(x),"B")
    for key,site in game.route.secret_sites.items():
        if key in game.collected_secrets:
            paint(site.cache_x,site.cache_y,"C")
        elif key in game.route.opened:
            # Show the surveyed mouth, not the position of an unseen cache.
            paint(site.mouth+5,game.route.top[site.mouth+5]+1 if site.upper else game.route.bottom[site.mouth+5]-1,"S")
        elif key in game.sighted_secrets:
            x=site.crack_left
            paint(x,game.route.top[x] if site.upper else game.route.bottom[x],":")
    paint(game.wx,game.y,"@")
    lines=[
        "PHOSPHOR FRONTIER / TERRAIN SURVEY".center(80),
        "="*80,
        f"  Sector {sector+1}/6   {meters(left)}m - {meters(right)}m   Surveyed {meters(game.surveyed)}m",
        "  # rock  ~ water  B beacon  : fissure  S open  C cache  @ scout  . unknown",
    ]
    lines.extend("  "+"".join(row)+"  " for row in cells)
    lines.extend(["-"*80,"  Left / Right: browse surveyed sectors. L: expedition overview.",
        "  Chart derived from explored terrain; unsurveyed sections stay hidden.",
        "[V / TAB / ESC] CLOSE     [L] OVERVIEW     [LEFT / RIGHT] SECTOR".center(80)])
    return "\n".join(line[:80].ljust(80) for line in lines)
