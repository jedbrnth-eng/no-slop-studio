# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""The board is a solid object in the gate's shade, so instead of transferring the gate's shading
(which prints the lattice through it) we light the art itself: 0.90 at the top to 0.78 at the bottom,
matched by eye to the zinc gate beside it in ref 10."""
import numpy as np
from PIL import Image
im = Image.open("make/board_art.png").convert("RGBA")
a = np.asarray(im).astype(np.float32)
g = np.linspace(0.90, 0.78, a.shape[0])[:, None, None]
a[..., :3] *= g
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save("make/board_art_lit.png")
print("make/board_art_lit.png")
