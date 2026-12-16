"""Preview real terminal character buffers using an ordinary monospaced font."""
from PIL import Image,ImageDraw,ImageFont
from frontier import Game
from gallery import gallery
from pathlib import Path
import argparse
def render(lines,path,color=(150,226,177),size=22):
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",size)
    width=round(font.getlength("M"))
    asc,desc=font.getmetrics();height=asc+desc
    cols=max(map(len,lines));im=Image.new("RGB",(cols*width+28,len(lines)*height+28),(6,9,8))
    draw=ImageDraw.Draw(im)
    for y,row in enumerate(lines):
        for x,ch in enumerate(row):
            if ch!=" ":draw.text((14+x*width,14+y*height+asc),ch,font=font,fill=color,anchor="ls")
    im.save(path)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",default="Frontier-Terminal-Preview.png");a=p.parse_args()
    g=Game(42);g.mile=35;g.x=22;g.y=g.route.safe(g.wx,11)
    for e in g.route.enemies:
        if e.born<g.mile+2:e.alive=False
    render(g.render().splitlines(),a.output)
    render(gallery().splitlines(),Path(a.output).with_name("Frontier-Terminal-Gallery.png"),(238,190,115),22)
