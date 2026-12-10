# /// script
# dependencies = ["fonttools", "uharfbuzz"]
# ///
"""Construction drawing of the plate: unit grid, lobe circles, pin holes, the two waist cutters."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_logo as B

u, R, P, r, h = B.u, B.R, B.P, B.r, B.h
a = P / 2
Rc = (a * a + h * h - R * R) / (2 * (R - h))
W, H = P + 2 * R + 8 * u, 2 * R + 8 * u
cx, cy = W / 2, H / 2
g = []
for i in range(int(W // u) + 1):
    g.append(f'<line x1="{i*u}" y1="0" x2="{i*u}" y2="{H}" stroke="#c9d3de" stroke-width="0.6"/>')
for j in range(int(H // u) + 1):
    g.append(f'<line x1="0" y1="{j*u}" x2="{W}" y2="{j*u}" stroke="#c9d3de" stroke-width="0.6"/>')
body = "".join(g)
body += f'<path fill-rule="evenodd" fill="#2D6BB4" fill-opacity=".9" d="{B.plate_path(cx, cy)}"/>'
st = 'fill="none" stroke="#16181B" stroke-width="1.4"'
for x in (cx - a, cx + a):
    body += f'<circle cx="{x}" cy="{cy}" r="{R}" {st} stroke-dasharray="4 3"/><circle cx="{x}" cy="{cy}" r="{r}" {st}/>'
    body += f'<circle cx="{x}" cy="{cy}" r="2" fill="#16181B"/>'
for s in (-1, 1):
    body += f'<circle cx="{cx}" cy="{cy + s*(h + Rc)}" r="{Rc}" fill="none" stroke="#F7AE2E" stroke-width="2"/>'
body += f'<line x1="{cx-a}" y1="{cy}" x2="{cx+a}" y2="{cy}" stroke="#16181B" stroke-width="1.2"/>'
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W*2}" height="{H*2}"><rect width="100%" height="100%" fill="#E6EFF7"/>{body}</svg>'
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "construction.svg"), "w").write(svg)
print("construction.svg", round(Rc, 1))
