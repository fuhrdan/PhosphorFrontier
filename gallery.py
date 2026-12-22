"""Print the literal sprites as native terminal text."""
from graphics import FRAMES,MODES,landing_gear
import argparse,sys
NAMES=(("ship","SCOUT"),("bat","BAT"),("rest_bat","ROOSTING BAT"),
       ("float","JELLY"),("turtle","TURTLE"),("fish","PREDATORY FISH"),
       ("cutter","RAY"),("eel","EEL"),("crawler","CAVE SPIDER"),
       ("gun","SENTRY"),("cruiser","SEA CRUISER"),("sentinel","FINAL SENTINEL"),("damaged","DAMAGED SCOUT"),("landed","LANDED SCOUT"))
def gallery(mode="unicode"):
    table=dict(FRAMES[mode]);table["landed"]=(table["ship"][0]+(landing_gear(mode),),);lines=[]
    for k in range(0,len(NAMES),3):
        group=NAMES[k:k+3]
        lines.append("".join(name.ljust(25) for key,name in group))
        for y in range(max(len(table[key][0]) for key,_ in group)):
            parts=[]
            for key,_ in group:
                frames=table[key]
                parts.append("    ".join(frame[y] if y<len(frame) else " "*len(frame[0]) for frame in frames).center(25))
            lines.append("".join(parts))
        lines.append("")
    return "\n".join(lines)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--graphics",choices=MODES,default="unicode")
    a=p.parse_args()
    if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
    print(gallery(a.graphics))
