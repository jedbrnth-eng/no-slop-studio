# /// script
# dependencies = ["pillow"]
# ///
# Crops licensed food photos (food/) to the UI sizes. Focus point = plate centre, picked by eye from scratch/food_pick.png.
from PIL import Image
import os
S='../food/'; D='app/img/'
J=[ # out, src, aspect w/h, width px, fx, fy, zoom
('krapao-egg-hero', '08_openverse_kao-rad-pad-kra-pao.jpg', 390/290, 780, .5,.5, 1.0),
('krapao-egg-sq',   '08_openverse_kao-rad-pad-kra-pao.jpg', 1, 300, .55,.5, 1.25),
('mooping',         '04_openverse_moo-ping.jpg', 1.6, 600, .5,.45, 1.15),
('mooping-sq',      '04_openverse_moo-ping.jpg', 1, 300, .4,.45, 1.4),
('boatnoodle',      '13_commons_boat-noodles-jpg.jpg', 1.6, 600, .55,.55, 1.25),
('boatnoodle-wide', '14_commons_pathumthani-boat-noodles-res.jpg', 2.2, 760, .45,.5, 1.15),
('khaokhamoo-wide', '29_commons_khao-kha-mu-02-jpg.jpg', 2.2, 760, .55,.7, 1.0),
('khaokhamoo-sq',   '28_commons_khao-kha-moo-thailand-jpg.jpg', 1, 300, .5,.5, 1.3),
('mango',           '20_commons_mango-sticy-rice-3859549574.jpg', 2.2, 760, .5,.55, 1.0),
('mango-sq',        '20_commons_mango-sticy-rice-3859549574.jpg', 1, 300, .55,.55, 1.2),
('krapao-sq',       '07_openverse_kao-pad-kra-pao.jpg', 1, 300, .5,.45, 1.2),
('padthai-sq',      '26_openverse_pad-thai.jpg', 1, 300, .5,.5, 1.2),
('khaomangai-sq',   '11_openverse_khao-man-gai.jpg', 1, 300, .55,.6, 1.4),
('krapao-cc0-sq',   '06_commons_kao-rad-pad-kra-pao-with-chi.jpg', 1, 300, .5,.5, 1.5),
]
os.makedirs(D,exist_ok=True)
for out,src,ar,w,fx,fy,z in J:
    im=Image.open(S+src).convert('RGB'); W,H=im.size
    cw=min(W, H*ar)/z; ch=cw/ar
    if ch>H: ch=H; cw=ch*ar
    x=min(max(fx*W-cw/2,0),W-cw); y=min(max(fy*H-ch/2,0),H-ch)
    im.crop((int(x),int(y),int(x+cw),int(y+ch))).resize((w,round(w/ar)),Image.LANCZOS).save(D+out+'.jpg',quality=86)
    print(out, src, f'{int(cw)}x{int(ch)} -> {w}x{round(w/ar)}')
