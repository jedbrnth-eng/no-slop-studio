# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Before mockup.py: cast the hung board's soft shadow onto the gate photo (light from upper left, under an awning)."""
from PIL import Image, ImageDraw, ImageFilter
base = Image.open("make/base_gate_k.jpg").convert("RGB")
m = Image.new("L", base.size, 0); d = ImageDraw.Draw(m)
d.polygon([(488, 92), (1216, 80), (1222, 440), (494, 448)], fill=150)
m = m.filter(ImageFilter.GaussianBlur(18))
dark = Image.new("RGB", base.size, (18, 20, 22))
Image.composite(dark, base, m).save("make/base_gate_shadow.jpg", quality=95)
print("make/base_gate_shadow.jpg")
