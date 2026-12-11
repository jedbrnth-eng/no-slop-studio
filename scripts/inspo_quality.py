"""Quality filters for inspo pulls: perceptual dedupe (dhash), size floor, blank/placeholder tiles, ad/promo tiles,
and maker names pulled out of titles. Pillow only, so it runs anywhere inspo.py runs."""
import re

MIN_LONG_SIDE = 400       # px: anything smaller is a thumbnail you can't learn from
MAX_ASPECT = 4.0          # wider/taller than 4:1 is a banner or a strip, not a piece of work
DHASH_SAME = 6            # hamming distance at or under this = same image (re-encode, resize, crop by a few px)

JUNK_SRC = re.compile(r"avatar|profile[-_]?pic|/profile|logo-|/logos?/|app_logos|/icons?/|sprite|emoji|favicon|placeholder|"
                      r"new-home/grid|/banners?/|/campaigns?/|/marketing/|default-avatar|/ads?/|adserver|doubleclick", re.I)
JUNK_ALT = re.compile(r"\b(sponsored|advertisement|promoted|promo|banner|logo icon|avatar|profile picture|favicon|"
                      r"get pro|upgrade|sign ?up|log ?in)\b", re.I)


def junk(src="", alt=""):
    """True for ad, promo, avatar, logo-icon and category/banner tiles (by URL or alt text)."""
    return bool(JUNK_SRC.search(src or "")) or bool(JUNK_ALT.search(alt or ""))


def dhash(im, size=8):
    """64-bit difference hash: shrink to 9x8 grey, compare neighbours. Survives resize and re-encode."""
    g = im.convert("L").resize((size + 1, size))
    px = list(g.tobytes())
    bits = 0
    for row in range(size):
        for col in range(size):
            left = px[row * (size + 1) + col]
            right = px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def hamming(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def is_dupe(h, seen, limit=DHASH_SAME):
    return any(hamming(h, s) <= limit for s in seen if s)


def blank(im):
    """True for solid or blurred-placeholder tiles: almost no detail at thumbnail size."""
    from PIL import ImageFilter, ImageStat
    small = im.convert("L").resize((64, 64))
    edges = small.filter(ImageFilter.FIND_EDGES)
    return ImageStat.Stat(small).stddev[0] < 6 or ImageStat.Stat(edges).mean[0] < 2.5


def size_ok(w, h, min_side=MIN_LONG_SIDE):
    if not w or not h:
        return False
    return max(w, h) >= min_side and max(w, h) / min(w, h) <= MAX_ASPECT


def reject_reason(im, seen_hashes, min_side=MIN_LONG_SIDE):
    """Why a downloaded image should not be kept ('' when it is fine), plus its dhash."""
    w, h = im.size
    if max(w, h) < min_side:
        return f"too small ({w}x{h}, floor {min_side}px long side)", ""
    if max(w, h) / max(1, min(w, h)) > MAX_ASPECT:
        return f"banner shape ({w}x{h})", ""
    if blank(im):
        return "blank or placeholder tile", ""
    hsh = dhash(im)
    if is_dupe(hsh, seen_hashes):
        return "duplicate image (dhash)", hsh
    return "", hsh


BY = re.compile(r"\b(?:by|designed by|identity by|packaging by)\s+([A-Z0-9][\w&.'’+ -]{1,60}?)\s*(?:[|:–—(,]|$)")


def maker_from_title(title):
    """'Mecca Coffee by Christopher Doyle & Co.' -> 'Christopher Doyle & Co.'. '' when the title names nobody."""
    m = BY.search((title or "").strip())
    return m.group(1).strip(" -") if m else ""
