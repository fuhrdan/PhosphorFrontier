"""Literal character sprites, no private-use glyphs, custom fonts, or images.

Each row is written directly to the terminal. Unicode mode uses conventional
CP437-style blocks and modern standard geometrical symbols; the other modes
use legacy CP437-compatible or strict 7-bit ASCII characters only.
"""
MODES = ("unicode","cp437","ascii")

FRAMES = {
    "unicode": {
        "ship": (("≡╬▣▰▶",),),
        "damaged": (("░╬▣▰▶",),),
        "bat": (("◢●◣",),("◥●◤",)),
        "rest_bat": (("◥●◤",),),
        "float": (("◢▀◣","╲│╱"),("◢▀◣","╱│╲")),
        "turtle": (("◀▟▀▙"," ╵ ╵"),("◀▟▀▙"," ╱ ╲")),
        "fish": (("◀◉▰◀",),("◀◉▰◢",)),
        "cutter": (("◤◆◥"," ╵ "),("◥◆◤"," ╵ ")),
        "eel": (("◉≈≈╴",),("◉~≈╶",)),
        "gun": ((" ▪ ","╞▓╡","╱ ╲"),),
        "crawler": (("╲▙▓▟╱","╱╵ ╵╲"),("╱▙▓▟╲","╲╵ ╵╱")),
        "cruiser": (("◀▟▓▙◀"," ╚═╝ "),("◀▟▓▙◂"," ╚═╝ ")),
        "sentinel": (("╔═╤═╗","║◀◉▶║","╚═╧═╝"),("╔═╤═╗","║◀●▶║","╚═╧═╝")),
    },
    "cp437": {
        "ship": (("≡╬■▓»",),),
        "damaged": (("░╬■▓»",),),
        "bat": (("▄o▄",),("▀o▀",)),
        "rest_bat": (("▀o▀",),),
        "float": (("▄▀▄","\\│/"),("▄▀▄","/│\\")),
        "turtle": (("<▄▀▄"," ' '"),("<▄▀▄"," / \\")),
        "fish": (("<o▓<",),("<o▓▄",)),
        "cutter": (("▀■▀"," │ "),("▄■▄"," │ ")),
        "eel": (("o~~─",),("o≈~─",)),
        "gun": ((" ■ ","╞▓╡","/ \\"),),
        "crawler": (("\\▄▓▄/","/│ │\\"),("/▄▓▄\\","\\│ │/")),
        "cruiser": (("<▄▓▄<"," ╚═╝ "),("<▄▓▄»"," ╚═╝ ")),
        "sentinel": (("╔═╤═╗","║<o>║","╚═╧═╝"),("╔═╤═╗","║<■>║","╚═╧═╝")),
    },
    "ascii": {
        "ship": (("=+O=>",),),
        "damaged": ((".+O=>",),),
        "bat": (("/o\\",),("\\o/",)),
        "rest_bat": (("\\o/",),),
        "float": (("._.","\\|/"),("._.","/|\\")),
        "turtle": (("<##>"," ' '"),("<##>"," / \\")),
        "fish": (("<o=<",),("<o=>",)),
        "cutter": (("\\o/"," | "),("/o\\"," | ")),
        "eel": (("o~~-",),("o-~-",)),
        "gun": ((" o ","-#-","/ \\"),),
        "crawler": (("\\[o]/","/| |\\"),("/[o]\\","\\| |/")),
        "cruiser": (("<[#]<"," |_| "),("<[#]>"," |_| ")),
        "sentinel": (("[=+=]","|<o>|","[=+=]"),("[=+=]","|<#>|","[=+=]")),
    }
}

def art(mode="unicode"):
    return {key:frames[0] for key,frames in FRAMES[mode].items()}

def sprite(kind,mode="unicode",tick=0,phase=0):
    frames=FRAMES[mode][kind]
    return frames[((tick+phase)//5)%len(frames)]

def occupied(kind,mode="unicode",tick=0,phase=0):
    rows=sprite(kind,mode,tick,phase)
    return [(i-len(row)//2,j) for j,row in enumerate(rows) for i,ch in enumerate(row) if ch!=" "]

def surface(mode,current,following,upper=False):
    # A horizontal contour uses a top scan-line glyph. Diagonals use the
    # entire character cell (stock Unicode box drawing). Legacy ASCII uses
    # ordinary slashes instead.
    if mode=="unicode":
        glyph="╱" if following<current else "╲" if following>current else "▔"
    elif mode=="cp437":
        glyph="/" if following<current else "\\" if following>current else "─"
    else:
        glyph="/" if following<current else "\\" if following>current else "_"
    return min(current,following),glyph

def bolt(mode,hostile,dx,dy):
    if hostile:return "*"
    if mode=="unicode":return "─" if dy==0 else "│" if dx==0 else "╱" if dx*dy<0 else "╲"
    if mode=="cp437":return "─" if dy==0 else "│" if dx==0 else "/" if dx*dy<0 else "\\"
    return "-" if dy==0 else "|" if dx==0 else "/" if dx*dy<0 else "\\"


def landing_gear(mode="unicode"):
    return " L L " if mode=="ascii" else " ╧ ╧ "

# Original native character-cell debris and impact animations. All three
# debris frames have the same occupied width, so rendered collisions agree.
WRECK_FRAMES={
    "unicode": ("░▓░","▒█▒","▓▒▓"),
    "cp437": ("░▓░","▒█▒","▓▒▓"),
    "ascii": (".#.","%#%","x#x"),
}
IMPACT_FRAMES=(
    (" + "," + "," + "),
    (" . ","+o+"," . "),
    (" . . ",".   ."," . . "),
    ("     ",".   .","     "),
)

def wreck_frame(mode,age):
    return WRECK_FRAMES[mode][(age//2)%len(WRECK_FRAMES[mode])]

def impact_frame(mode,age):
    return IMPACT_FRAMES[min(len(IMPACT_FRAMES)-1,age//2)]
