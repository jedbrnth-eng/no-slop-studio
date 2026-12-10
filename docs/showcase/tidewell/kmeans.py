import sys, numpy as np
from PIL import Image
for f in sys.argv[1:]:
    im=Image.open(f).convert('RGB'); im.thumbnail((160,160)); a=np.asarray(im).reshape(-1,3).astype(float)
    rng=np.random.default_rng(0); c=a[rng.choice(len(a),6,replace=False)]
    for _ in range(25):
        d=((a[:,None]-c[None])**2).sum(-1); l=d.argmin(1)
        c=np.array([a[l==k].mean(0) if (l==k).any() else c[k] for k in range(6)])
    n=np.bincount(l,minlength=6)/len(a)
    o=np.argsort(-n)
    print(f[:38], ' '.join('#%02X%02X%02X:%d%%'%(*c[k].astype(int),n[k]*100) for k in o))
