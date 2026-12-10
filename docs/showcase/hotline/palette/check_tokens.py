import math
def lin(c): c/=255; return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def rl(h): r,g,b=[int(h[i:i+2],16) for i in (1,3,5)]; return 0.2126*lin(r)+0.7152*lin(g)+0.0722*lin(b)
def cr(a,b): A,B=rl(a),rl(b); return (max(A,B)+0.05)/(min(A,B)+0.05)
def oklch(h):
    r,g,b=[lin(int(h[i:i+2],16)) for i in (1,3,5)]
    l=0.4122214708*r+0.5363325363*g+0.0514459929*b; m=0.2119034982*r+0.6806995451*g+0.1073969566*b; s=0.0883024619*r+0.2817188376*g+0.6299787005*b
    l,m,s=[x**(1/3) for x in (l,m,s)]
    L=0.2104542553*l+0.7936177850*m-0.0040720468*s; a=1.9779984951*l-2.4285922050*m+0.4505937099*s; bb=0.0259040371*l+0.7827717662*m-0.8086757660*s
    return f"oklch({L*100:.1f}% {math.hypot(a,bb):.3f} {math.degrees(math.atan2(bb,a))%360:.0f})"
T=dict(night="#181612",stall="#23201c",stall2="#2b2824",rule="#423f3a",border="#77726a",ink="#EDF1E8",ink2="#BCB7AD",
tungsten="#E2A822",red="#D0211C",blue="#1F6CA4",blue_t="#75BEFB",magenta="#BD2A70",orange="#D17D27",teal="#1F99B6",
warning="#EEAF4C",error="#FFA18E",success="#7FCC7C")
for k,v in T.items(): print(f"{k:9} {v} {oklch(v)}")
P=[("ink","night"),("ink","stall"),("ink","stall2"),("ink2","night"),("ink2","stall"),("ink2","stall2"),("tungsten","night"),("tungsten","stall"),("night","tungsten"),
("ink","red"),("ink","blue"),("ink","magenta"),("night","orange"),("night","teal"),("night","red"),("night","magenta"),("blue_t","night"),("blue_t","stall"),("warning","stall"),("error","stall"),("success","stall"),("border","night"),("border","stall"),("tungsten","stall2"),("ink2","rule")]
for a,b in P: print(f"{a:9} on {b:8} {cr(T[a],T[b]):5.2f}")
