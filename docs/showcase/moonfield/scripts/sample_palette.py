# /// script
# dependencies = ["numpy","pillow"]
# ///
"""Sample dominant colours from ref photos (k-means), optional crop box as fractions."""
import sys, numpy as np
from PIL import Image
def km(px,k=6,it=20):
    rng=np.random.default_rng(1); c=px[rng.choice(len(px),k,replace=False)]
    for _ in range(it):
        d=((px[:,None,:]-c[None])**2).sum(-1); l=d.argmin(1)
        c=np.array([px[l==i].mean(0) if (l==i).any() else c[i] for i in range(k)])
    n=np.bincount(l,minlength=k); return c[n.argsort()[::-1]], np.sort(n)[::-1]/len(px)
for arg in sys.argv[1:]:
    path,*box=arg.split("@")
    im=Image.open(path).convert("RGB")
    if box:
        x0,y0,x1,y1=map(float,box[0].split(",")); W,H=im.size; im=im.crop((int(x0*W),int(y0*H),int(x1*W),int(y1*H)))
    im.thumbnail((200,200)); px=np.asarray(im).reshape(-1,3).astype(float)
    c,n=km(px)
    print(arg.split('/')[-1][:40], " ".join(f"#{int(r):02x}{int(g):02x}{int(b):02x}:{s:.0%}" for (r,g,b),s in zip(c,n)))
