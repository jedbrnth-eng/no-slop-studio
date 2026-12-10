# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Soft proof: the CMYK press TIFF back to sRGB through its own embedded ICC (relative colorimetric, no BPC on the way back),
so the Blender texture shows what the press file will print. Writes make/pack/<face>_softproof.png and
make/blender/<face>_tex.png (the same pixels).  uv run softproof.py [front] [back]"""
import io, os, sys
from PIL import Image, ImageCms

HERE = os.path.dirname(os.path.abspath(__file__))
MAKE = os.path.abspath(os.path.join(HERE, ".."))
OUTD = os.path.abspath(os.path.join(MAKE, "..", "out"))
for face in sys.argv[1:] or ["front", "back"]:
    tif = Image.open(os.path.join(OUTD, f"moonslope_{face}.tif"))
    src = ImageCms.ImageCmsProfile(io.BytesIO(tif.info["icc_profile"]))
    tr = ImageCms.buildTransform(src, ImageCms.createProfile("sRGB"), "CMYK", "RGB", renderingIntent=1,
                                 flags=ImageCms.Flags.NONE)   # matches the round-2 proofs (diff 0.1 DN)
    rgb = ImageCms.applyTransform(tif, tr)
    for p in (os.path.join(MAKE, "pack", f"{face}_softproof.png"), os.path.join(MAKE, "blender", f"{face}_tex.png")):
        rgb.save(p)
    print(face, "soft proof", rgb.size)
