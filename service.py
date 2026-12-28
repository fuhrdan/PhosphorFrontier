"""Original, keyboard-only character-cell field service panel."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Upgrade:
    key: str
    name: str
    cost: int
    detail: str

UPGRADES={
    "1":Upgrade("hull","Reinforced hull",4,"+1 maximum hull point (3 total)"),
    "2":Upgrade("drive","Hydro drive",3,"Restores normal underwater travel speed"),
    "3":Upgrade("weapons","Pulse stabilizer",4,"Faster fire; full-speed underwater bolts"),
    "4":Upgrade("gear","Service struts",3,"Automatic repairs in 8 ticks (was 15)"),
    "5":Upgrade("scanner","Terrain scanner",2,"Find ledges and detect fissures sooner"),
}
UPGRADE_KEYS={u.key for u in UPGRADES.values()}
START_SALVAGE=3

def panel(game):
    """Exactly 80x25; ASCII schematic works in all terminal modes."""
    rows=[""]*25
    def put(y,line,center=False):
        rows[y]=line[:80].center(80) if center else line[:80].ljust(80)
    put(0,"PHOSPHOR FRONTIER  /  FIELD SERVICE",True)
    put(1,"="*80)
    put(2,f"  Hull [{ '#' * game.hull :<{game.max_hull}}] {game.hull}/{game.max_hull}   Salvage: {game.salvage:<4}   {'SUBMERGED SERVICE' if game.submerged else 'SURFACE SERVICE'}")
    put(3,"  "+("Hull restored. Ready for departure." if game.repaired else "Repair in progress. R completes service free of charge."))
    put(4,"                      [5] SCANNER       [1] HULL")
    put(5,"                           |                 |")
    put(6,"                      _____+_________________+____")
    put(7,"   [2] DRIVE  >>>====[ ENGINE | SCOUT CORE | GUNS ]==> [3] WEAPONS")
    put(8,r"                      \__________________________/")
    put(9,"                           |                 |")
    put(10,"                           L---[4] STRUTS----L")
    put(11,"-"*80)
    put(12,"  KEY  SYSTEM                 EFFECT                                    COST")
    for y,(k,u) in enumerate(UPGRADES.items(),13):
        tail=" FITTED" if u.key in game.upgrades else f" {u.cost:>2} SALV"
        put(y,f"  [{k}]  {u.name:<21} {u.detail:<39} {tail:>8}")
    put(18,"-"*80)
    put(19,"  "+(game.service_message or "Select 1-5 to install an upgrade using recovered salvage."))
    put(20,"  R  Repair / restore hull (free)")
    put(21,"  M or ESC  Return to the landed craft   V/TAB  Chart")
    put(22,"  Upgrades remain fitted for this expedition and its checkpoints.")
    put(23,"  "+("PRACTICE - progress is not saved." if game.practice else "Your serviced landing and installed systems are checkpointed."))
    put(24,"[1-5] INSTALL    [R] REPAIR    [TAB/V] MAP    [M / ESC] CLOSE",True)
    return "\n".join(line.ljust(80) for line in rows)
