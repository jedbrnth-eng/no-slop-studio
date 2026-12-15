#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy", "torch", "transformers"]
# ///
"""slop_score: does this look like generic AI output? An objective, reference-based check.

  uv run scripts/slop_score.py score out/icon-512.png out/banner.png --discipline logo --sheet qa/slop_sheet.jpg
  uv run scripts/slop_score.py score docs/showcase/*/hero.jpg --discipline auto --json qa/slop_score.json
  uv run scripts/slop_score.py bank status
  uv run scripts/slop_score.py bank pull-pro [--discipline logo] [--limit 12]   # look-only refs via inspo.py
  uv run scripts/slop_score.py bank gen-slop [--discipline logo] [--per-route 2]  # median prompts via gen_image.py
  uv run scripts/slop_score.py bank add ~/Desktop/ai-templates --bank slop --discipline banner --source templates
  uv run scripts/slop_score.py bank build        # embed both banks, then calibrate on a held-out split (AUC)

Why: a model judging its own picture (or a second model asked "is this good?") scores the median 3-4 because the
median IS what those models think good looks like. This asks a narrower, checkable question instead: in an image
embedding space (CLIP ViT-L/14), is this piece nearer to what free generators make from median prompts ("minimal
modern logo for a design studio") or to award-level human work pulled from Brand New, BP&O, Fonts In Use, Savee,
Cosmos, Are.na, Behance, Refero and Minimal Gallery? It returns:

  slop_score  0-1, a logistic fit of the kNN margin, calibrated on a held-out split of the banks (higher = more
              like the generated median). Verdict: generic (>= the calibrated threshold), borderline, distinct.
  margin      mean cosine sim to the k nearest SLOP images minus the k nearest PRO images
  vote        share of SLOP among the 2k nearest across both banks
  density     how central the piece sits in the slop cloud (its top-k slop sim vs. slop-to-slop top-k sims,
              as a percentile): a 'median-ness' reading that does not depend on the pro bank
  neighbours  the 5 nearest from each bank, drawn on a sheet so you SEE what the piece resembles.

It is evidence, not a verdict on taste: a high score means "this sits in the cloud of things a generator makes
when nobody had an idea", which is the owner's complaint in a number. A low score is not a crit pass. Read the
sheet: if every slop neighbour is the same gradient app-icon, so is your mark.

Banks are LOCAL and never committed (~/.cache/no-slop-studio/banks/, or $NO_SLOP_CACHE/banks): pro images are
other people's copyrighted work kept as look-only thumbnails for measurement only; slop images are generator
output. Recipes (queries, prompts, routes) live in scripts/data/slop_score_banks.json.

Exit codes: 0 ok, 1 something failed, 2 bad usage, 3 banks not built.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safeio  # noqa: E402  (same folder; stdlib only)
RECIPES = os.path.join(HERE, "data", "slop_score_banks.json")
DISCIPLINES = ("logo", "banner", "poster", "ui")
BANKS = ("pro", "slop")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
DEFAULT_MODEL = "clip-l14"
MODELS = {
    # name: (hf repo, note). ViT-L/14 is also the backbone of the LAION aesthetic predictor.
    "clip-l14": ("openai/clip-vit-large-patch14", "CLIP ViT-L/14, 768-d"),
    "clip-b32": ("openai/clip-vit-base-patch32", "CLIP ViT-B/32, 512-d"),
    "siglip-b16": ("google/siglip-base-patch16-224", "SigLIP B/16, 768-d"),
    "fake": (None, "pixel statistics, for offline tests only"),
}
K = 5
THUMB = 256


# ------------------------------------------------------------------------------------------- paths
def cache_root():
    return os.path.expanduser(os.environ.get("NO_SLOP_CACHE") or "~/.cache/no-slop-studio")


def raw_dir(bank, discipline):
    return os.path.join(cache_root(), "banks", "raw", bank, discipline)


def built_dir(model):
    return os.path.join(cache_root(), "banks", model)


def load_recipes(path=RECIPES):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------------------------------- image prep
def prep_image(path_or_im, size=224):
    """Open, flatten alpha onto white, letterbox to a square on the image's own edge colour (so a 3:1 banner is
    seen whole instead of centre-cropped), return an RGB PIL image of size x size."""
    from PIL import Image
    im = path_or_im if hasattr(path_or_im, "size") else Image.open(path_or_im)
    im.load()
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg
    im = im.convert("RGB")
    w, h = im.size
    if max(w, h) / max(1, min(w, h)) > 1.15:
        side = max(w, h)
        edge = edge_colour(im)
        canvas = Image.new("RGB", (side, side), edge)
        canvas.paste(im, ((side - w) // 2, (side - h) // 2))
        im = canvas
    return im.resize((size, size), 3)


WIDE = 1.6  # long/short side ratio above which an image is embedded as square tiles, not a letterboxed square


BANNER_WINDOW = 2.0  # every banner-discipline image (bank and query) is seen through the same 2:1 window


def window_crop(im, ratio):
    """Centre-crop to width/height = ratio."""
    w, h = im.size
    if w / h > ratio:
        nw = int(round(h * ratio))
        return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    nh = int(round(w / ratio))
    return im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))


def views(path, size=224, window=None):
    """Square views to embed. Up to 1.6:1 the whole image, letterboxed. Wider or taller (banners, strips): square
    tiles along the long side, averaged later. Letterboxing a 3:1 banner into a square makes 'two thirds flat
    field' the dominant feature, so every banner looks like every other banner whatever its design; tiles compare
    the content instead. Measured on this bank: 0% of pro banner refs are >= 2.5:1 and 100% of slop banners are."""
    from PIL import Image
    im = Image.open(path) if not hasattr(path, "size") else path
    im.load()
    if window:
        im = window_crop(_flatten(im), window)
    w, h = im.size
    if max(w, h) / max(1, min(w, h)) <= WIDE:
        return [prep_image(im, size)]
    rgb = _flatten(im)
    side = min(w, h)
    n = int(math.ceil(max(w, h) / side))
    out = []
    for i in range(n):
        off = int(round(i * (max(w, h) - side) / max(1, n - 1)))
        box = (off, 0, off + side, side) if w > h else (0, off, side, off + side)
        out.append(rgb.crop(box).resize((size, size), 3))
    return out


def _flatten(im):
    from PIL import Image
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        return bg.convert("RGB")
    return im.convert("RGB")


def ink_share(path_or_im):
    """Share of pixels (64x64) that differ clearly from the image's edge colour. Logofolio decks are full of
    near-empty slides (a black frame, a tiny mark in a corner): they match anything simple on colour alone."""
    from PIL import Image
    im = path_or_im if hasattr(path_or_im, "size") else Image.open(path_or_im)
    small = _flatten(im).resize((64, 64))
    e = edge_colour(small)
    b = small.tobytes()
    px = [b[i:i + 3] for i in range(0, len(b), 3)]
    return sum(1 for p in px if sum(abs(a - b) for a, b in zip(p, e)) > 60) / len(px)


MIN_INK = 0.02


def edge_colour(im):
    small = im.resize((32, 32))
    px = [small.getpixel((x, y)) for x in range(32) for y in (0, 31)] + \
         [small.getpixel((x, y)) for y in range(32) for x in (0, 31)]
    px.sort(key=lambda p: sum(p))
    return px[len(px) // 2]


# ------------------------------------------------------------------------------------------- embedders
class FakeEmbedder:
    """Deterministic, model-free embedding from pixel statistics. Used by the tests; never for real scores."""
    name = "fake"
    dim = 64 + 48

    def embed(self, paths, windows=None):
        import numpy as np
        out = []
        for i, p in enumerate(paths):
            vs = []
            for im in views(p, 64, windows[i] if windows else None):
                g = np.asarray(im.convert("L").resize((8, 8)), dtype="float32").ravel() / 255.0
                arr = np.asarray(im, dtype="float32") / 255.0
                hist = []
                for c in range(3):
                    h, _ = np.histogram(arr[..., c], bins=16, range=(0, 1))
                    hist.append(h / max(1, h.sum()))
                vs.append(np.concatenate([g - g.mean(), np.concatenate(hist)]))
            out.append(normalise(np.stack(vs)).mean(axis=0))
        return normalise(np.stack(out))


class HFEmbedder:
    def __init__(self, name):
        self.name = name
        self.repo = MODELS[name][0]
        import torch  # noqa: F401  (lazy: tests never import it)
        from transformers import AutoModel, AutoProcessor
        self.torch = torch
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.model = AutoModel.from_pretrained(self.repo).to(self.device).eval()
        self.proc = AutoProcessor.from_pretrained(self.repo)

    def embed(self, paths, windows=None, batch=16):
        import numpy as np
        vecs = []
        windows = windows or [None] * len(paths)
        for i in range(0, len(paths), batch):
            chunk = [views(p, 336, w) for p, w in zip(paths[i:i + batch], windows[i:i + batch])]
            flat = [v for vs in chunk for v in vs]
            inp = self.proc(images=flat, return_tensors="pt").to(self.device)
            with self.torch.no_grad():
                f = self.model.get_image_features(**inp)
            if not hasattr(f, "detach"):  # some transformers versions return an output object
                f = getattr(f, "image_embeds", None) or f.pooler_output
            f = normalise(f.float().cpu().numpy())
            j = 0
            for vs in chunk:  # one vector per image: the mean of its views
                vecs.append(f[j:j + len(vs)].mean(axis=0))
                j += len(vs)
        return normalise(np.stack(vecs))


def get_embedder(name):
    if name == "fake" or os.environ.get("SLOP_SCORE_FAKE_EMBED") == "1":
        return FakeEmbedder()
    if name not in MODELS:
        raise SystemExit(f"unknown model {name}; choose {', '.join(MODELS)}")
    return HFEmbedder(name)


def normalise(m):
    import numpy as np
    m = np.asarray(m, dtype="float32")
    n = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.maximum(n, 1e-8)


# ------------------------------------------------------------------------------------------- maths (pure numpy)
def topk_mean(sims, k):
    """Mean of the k largest values along the last axis (k clipped to the row length)."""
    import numpy as np
    k = max(1, min(k, sims.shape[-1]))
    part = np.partition(sims, -k, axis=-1)[..., -k:]
    return part.mean(axis=-1)


def knn_features(q, slop, pro, k=K):
    """q: (n,d) normalised; slop/pro: (m,d). Returns dict of arrays: s_slop, s_pro, margin, vote."""
    import numpy as np
    ss, sp = q @ slop.T, q @ pro.T
    s_slop, s_pro = topk_mean(ss, k), topk_mean(sp, k)
    allsim = np.concatenate([ss, sp], axis=1)
    kk = min(2 * k, allsim.shape[1])
    idx = np.argsort(-allsim, axis=1)[:, :kk]
    vote = (idx < ss.shape[1]).mean(axis=1)
    return {"s_slop": s_slop, "s_pro": s_pro, "margin": s_slop - s_pro, "vote": vote}


def auc(scores, labels):
    """ROC AUC by the rank-sum (Mann-Whitney) formula, ties averaged. labels: 1 = slop."""
    pairs = sorted(zip(scores, labels))
    n = len(pairs)
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        r = (i + j) / 2.0 + 1
        for t in range(i, j + 1):
            ranks[t] = r
        i = j + 1
    pos = sum(1 for _, y in pairs if y == 1)
    neg = n - pos
    if not pos or not neg:
        return float("nan")
    rsum = sum(r for r, (_, y) in zip(ranks, pairs) if y == 1)
    return (rsum - pos * (pos + 1) / 2.0) / (pos * neg)


def fit_logistic(x, y, iters=3000, lr=0.5, l2=1e-3, balanced=True):
    """1-D logistic regression p = sigmoid(a*z + b) on standardised x. Returns (a, b, mu, sd). balanced: weight
    the classes equally, so p = 0.5 means 'as near the slop bank as the pro bank' whatever the bank sizes."""
    x = [float(v) for v in x]
    y = [int(v) for v in y]
    npos = max(1, sum(y))
    nneg = max(1, len(y) - sum(y))
    w = [(len(y) / (2.0 * npos) if yi else len(y) / (2.0 * nneg)) if balanced else 1.0 for yi in y]
    mu = sum(x) / len(x)
    sd = math.sqrt(sum((v - mu) ** 2 for v in x) / len(x)) or 1.0
    z = [(v - mu) / sd for v in x]
    a = b = 0.0
    n = len(z)
    for _ in range(iters):
        ga = gb = 0.0
        for zi, yi, wi in zip(z, y, w):
            p = sigmoid(a * zi + b)
            ga += wi * (p - yi) * zi
            gb += wi * (p - yi)
        a -= lr * (ga / n + l2 * a)
        b -= lr * gb / n
    return a, b, mu, sd


def sigmoid(t):
    if t >= 0:
        return 1.0 / (1.0 + math.exp(-t))
    e = math.exp(t)
    return e / (1.0 + e)


def apply_logistic(cal, margin):
    return sigmoid(cal["a"] * (margin - cal["mu"]) / cal["sd"] + cal["b"])


def fit_probe(X, y, l2=1e-2, iters=400, lr=2.0):
    """Class-balanced L2 logistic regression on the full embedding (a 'slop direction', as in UnivFD's linear
    probe on frozen CLIP features). Returns weight vector w (last entry = bias)."""
    import numpy as np
    X = np.asarray(X, dtype="float64")
    y = np.asarray(y, dtype="float64")
    Xb = np.hstack([X, np.ones((len(X), 1))])
    pos, neg = max(1, y.sum()), max(1, len(y) - y.sum())
    sw = np.where(y == 1, len(y) / (2 * pos), len(y) / (2 * neg))
    w = np.zeros(Xb.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Xb @ w)))
        g = Xb.T @ (sw * (p - y)) / len(y) + l2 * np.r_[w[:-1], 0]
        w -= lr * g
    return w


def probe_prob(w, X):
    import numpy as np
    X = np.atleast_2d(np.asarray(X, dtype="float64"))
    return 1 / (1 + np.exp(-(X @ w[:-1] + w[-1])))


def best_threshold(probs, labels):
    """Youden's J: the probability cut that maximises TPR - FPR. Returns (threshold, tpr, fpr)."""
    best = (0.5, 0.0, 0.0, -1.0)
    pos = sum(labels) or 1
    neg = (len(labels) - sum(labels)) or 1
    for t in sorted(set(probs)):
        tp = sum(1 for p, y in zip(probs, labels) if p >= t and y == 1)
        fp = sum(1 for p, y in zip(probs, labels) if p >= t and y == 0)
        j = tp / pos - fp / neg
        if j > best[3]:
            best = (t, tp / pos, fp / neg, j)
    return best[0], best[1], best[2]


def loo_margins(emb, labels, groups, k=K, mask=None, disc=None):
    """Leave-one-GROUP-out kNN margins: an item never sees itself or its siblings (same prompt / same page), so
    a generator's 4 variants of one prompt can't vouch for each other. mask: optional boolean array restricting
    which items act as neighbours (and are scored)."""
    import numpy as np
    labels = np.asarray(labels)
    groups = np.asarray(groups)
    sims = emb @ emb.T
    out = np.full(len(emb), np.nan, dtype="float32")
    votes = np.full(len(emb), np.nan, dtype="float32")
    for i in range(len(emb)):
        if mask is not None and not mask[i]:
            continue
        ok = groups != groups[i]
        if mask is not None:
            ok &= mask
        if disc is not None:
            ok &= disc == disc[i]  # same neighbourhood the scorer uses
        s_sl = sims[i][ok & (labels == 1)]
        s_pr = sims[i][ok & (labels == 0)]
        if not len(s_sl) or not len(s_pr):
            continue
        out[i] = topk_mean(s_sl[None], k)[0] - topk_mean(s_pr[None], k)[0]
        allsim = np.concatenate([s_sl, s_pr])
        kk = min(2 * k, len(allsim))
        votes[i] = (np.argsort(-allsim)[:kk] < len(s_sl)).mean()
    return out, votes


def group_split(groups, labels, frac=0.25, seed=7):
    """Stratified split by group: a held-out item's siblings are held out with it."""
    rng = random.Random(seed)
    test = set()
    for lab in (0, 1):
        gs = sorted({g for g, y in zip(groups, labels) if y == lab})
        rng.shuffle(gs)
        test.update(gs[:max(1, int(round(len(gs) * frac)))])
    return [g in test for g in groups]


def calibrate(emb, labels, groups, disciplines, k=K, frac=0.25, seed=7):
    """Fit the margin -> probability map on the TRAIN part (leave-group-out inside train), then measure on the
    HELD-OUT part scored against train-only banks. Returns the calibration dict written next to the bank."""
    import numpy as np
    labels = np.asarray(labels)
    disciplines = np.asarray(disciplines)
    is_test = np.asarray(group_split(list(groups), list(labels), frac, seed))
    train = ~is_test
    m_train, _ = loo_margins(emb, labels, groups, k, mask=train, disc=disciplines)
    tr = train & ~np.isnan(m_train)
    a, b, mu, sd = fit_logistic(list(m_train[tr]), list(labels[tr]))
    cal = {"a": a, "b": b, "mu": mu, "sd": sd}
    p_train = [apply_logistic(cal, m) for m in m_train[tr]]
    thr, tpr_tr, fpr_tr = best_threshold(p_train, list(labels[tr]))
    # held-out: neighbours come only from train
    te = np.where(is_test)[0]
    feats = {"margin": np.zeros(len(te), "float32"), "vote": np.zeros(len(te), "float32")}
    for d in sorted(set(disciplines[te])):
        rows = np.where(disciplines[te] == d)[0]
        nb = train & (disciplines == d)
        sl, pr = np.where(nb & (labels == 1))[0], np.where(nb & (labels == 0))[0]
        if not len(sl) or not len(pr):  # thin discipline: whole train bank, as the scorer does
            sl, pr = np.where(train & (labels == 1))[0], np.where(train & (labels == 0))[0]
        f = knn_features(emb[te[rows]], emb[sl], emb[pr], k)
        feats["margin"][rows] = f["margin"]
        feats["vote"][rows] = f["vote"]
    # per-discipline maps: margins live on different scales per discipline (banner bank vs logo bank), so one
    # global cut over-flags some disciplines. A discipline with < 8 train items per bank keeps the global map.
    maps = {}
    for d in sorted(set(disciplines)):
        sel = tr & (disciplines == d)
        if (labels[sel] == 1).sum() >= 8 and (labels[sel] == 0).sum() >= 8:
            ad, bd, mud, sdd = fit_logistic(list(m_train[sel]), list(labels[sel]))
            cd = {"a": ad, "b": bd, "mu": mud, "sd": sdd}
            td, _, _ = best_threshold([apply_logistic(cd, m) for m in m_train[sel]], list(labels[sel]))
            maps[d] = {"logistic": cd, "threshold": td}
    y_test = list(labels[te])
    p_test = [apply_logistic(maps.get(d, {}).get("logistic", cal), m) for d, m in zip(disciplines[te], feats["margin"])]
    t_test = [maps.get(d, {}).get("threshold", thr) for d in disciplines[te]]
    w = fit_probe(emb[train], labels[train])
    p_probe = probe_prob(w, emb[te])
    res = {
        "probe_heldout_auc": auc(list(p_probe), y_test),
        "probe_heldout_at_0.5": rates(list(p_probe), y_test, 0.5),
        "k": k, "split": {"heldout_frac": frac, "seed": seed, "train": int(train.sum()), "test": int(len(te))},
        "logistic": cal, "threshold": thr,
        "borderline": max(0.0, thr - 0.15),
        "train_loo_auc": auc(list(m_train[tr]), list(labels[tr])),
        "heldout_auc": auc(list(feats["margin"]), y_test),
        "heldout_vote_auc": auc(list(feats["vote"]), y_test),
        "heldout_at_threshold": rates_multi(p_test, y_test, t_test),
        "per_discipline": {},
    }
    for d in sorted(set(disciplines)):
        sel = disciplines[te] == d
        ys = [y for y, s in zip(y_test, sel) if s]
        ms = [m for m, s in zip(feats["margin"], sel) if s]
        entry = dict(maps.get(d, {}))
        if len(set(ys)) == 2:
            ps = [p for p, s_ in zip(p_test, sel) if s_]
            ts = [t for t, s_ in zip(t_test, sel) if s_]
            entry.update({"heldout_auc": auc(ms, ys), "n": len(ys), "slop": int(sum(ys)),
                          "heldout_at_threshold": rates_multi(ps, ys, ts)})
        if entry:
            res["per_discipline"][d] = entry
    return res


def rates_multi(probs, labels, thrs):
    """rates() with a threshold per item (per-discipline cuts)."""
    tp = sum(1 for p, y, t in zip(probs, labels, thrs) if p >= t and y == 1)
    fp = sum(1 for p, y, t in zip(probs, labels, thrs) if p >= t and y == 0)
    fn = sum(1 for p, y, t in zip(probs, labels, thrs) if p < t and y == 1)
    tn = sum(1 for p, y, t in zip(probs, labels, thrs) if p < t and y == 0)
    n = max(1, tp + fp + fn + tn)
    return {"accuracy": (tp + tn) / n, "tpr": tp / max(1, tp + fn), "fpr": fp / max(1, fp + tn),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def rates(probs, labels, thr):
    tp = sum(1 for p, y in zip(probs, labels) if p >= thr and y == 1)
    fp = sum(1 for p, y in zip(probs, labels) if p >= thr and y == 0)
    fn = sum(1 for p, y in zip(probs, labels) if p < thr and y == 1)
    tn = sum(1 for p, y in zip(probs, labels) if p < thr and y == 0)
    n = max(1, tp + fp + fn + tn)
    return {"accuracy": (tp + tn) / n, "tpr": tp / max(1, tp + fn), "fpr": fp / max(1, fp + tn),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def source_holdout(emb, labels, sources, k=K):
    """Leave-one-generator-out: can the bank spot slop from a model it has never seen? Each slop source is scored
    against a slop bank without that source (pro bank unchanged; pro items scored leave-one-out). Guards against
    the scorer learning one model's fingerprint instead of 'median'."""
    import numpy as np
    labels, sources = np.asarray(labels), np.asarray(sources)
    out = {}
    pro = np.where(labels == 0)[0]
    for src in sorted(set(sources[labels == 1])):
        keep_slop = np.where((labels == 1) & (sources != src))[0]
        held = np.where((labels == 1) & (sources == src))[0]
        if len(held) < 5 or len(keep_slop) < 5:
            continue
        f_s = knn_features(emb[held], emb[keep_slop], emb[pro], k)["margin"]
        sims = emb[pro] @ emb[pro].T
        np.fill_diagonal(sims, -9)
        s_pro = topk_mean(sims, k)
        s_slop = topk_mean(emb[pro] @ emb[keep_slop].T, k)
        out[src] = {"n": int(len(held)), "auc": auc(list(f_s) + list(s_slop - s_pro), [1] * len(held) + [0] * len(pro))}
    return out


def density_pct(q_sim_topk, bank_self_topk):
    """Percentile of a query's top-k slop similarity among the slop bank's own leave-one-out top-k sims."""
    if not len(bank_self_topk):
        return float("nan")
    below = sum(1 for v in bank_self_topk if v <= q_sim_topk)
    return below / len(bank_self_topk)


# ------------------------------------------------------------------------------------------- bank collection
def run(cmd, env=None):
    print("$ " + " ".join(cmd), flush=True)
    return subprocess.run(cmd, env=env).returncode


def script_cmd(name):
    """A sibling script with its own inline deps: through uv when present (inspo needs playwright), else python."""
    uv = shutil.which("uv")
    return [uv, "run", "-q", os.path.join(HERE, name)] if uv else [sys.executable, os.path.join(HERE, name)]


def pull_pro(args):
    rec = load_recipes()
    discs = [args.discipline] if args.discipline else list(DISCIPLINES)
    for d in discs:
        r = rec["pro"][d]
        out = raw_dir("pro", d)
        os.makedirs(out, exist_ok=True)
        for q in r["queries"]:
            run(script_cmd("inspo.py") + ["pull", "--query", q, "--site",
                 args.sites or r["sites"], "--limit", str(args.limit), "--out", out])
    return 0


def nvidia_env():
    """A copy of the environment for gen_image. NVIDIA_API_KEY comes from the environment ONLY: this script never
    reads another tool's .env or config file. Missing key -> a clear message on stderr; nvidia routes are skipped."""
    env = dict(os.environ)
    if not env.get("NVIDIA_API_KEY", "").strip():
        print("slop_score: NVIDIA_API_KEY is not set, so nvidia routes are skipped. Get a free key at "
              "build.nvidia.com and `export NVIDIA_API_KEY=...` in your shell (never paste it in chat).",
              file=sys.stderr)
    return env


def aspect_dims(aspect, long_side=1024, mult=64):
    """'3:1' -> (1024, 320)-ish: long side fixed, both sides multiples of 64 (what diffusion models want)."""
    w, h = (float(x) for x in aspect.split(":"))
    if w >= h:
        W, H = long_side, long_side * h / w
    else:
        W, H = long_side * w / h, long_side
    return int(round(W / mult) * mult) or mult, int(round(H / mult) * mult) or mult


def gen_mflux(route, prompt, aspect, n, out, name, start=0):
    """Local, free generation on Apple Silicon with a pre-quantised community checkpoint (no bf16 download).
    Writes provenance through provenance.py like gen_image does. Returns the number of images saved."""
    sys.path.insert(0, HERE)
    import provenance as prov
    exe = shutil.which(route["cmd"])
    if not exe:
        print(f"{route['cmd']} not found: `uv tool install mflux` (Apple Silicon only)", file=sys.stderr)
        return 0
    w, h = aspect_dims(aspect, route.get("long_side", 768))
    seeds = [int(hashlib.sha1(f"{prompt}|{route['model']}|{i}".encode()).hexdigest()[:6], 16)
             for i in range(start, start + n)]
    stem = os.path.join(out, name)
    cmd = [exe, "--model", route["model"], "--prompt", prompt, "--width", str(w), "--height", str(h),
           "--steps", str(route.get("steps", 8)), "--seed", *map(str, seeds), "--output", stem + ".png"]
    if route.get("base_model"):
        cmd += ["--base-model", route["base_model"]]
    rc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)  # one model load, n seeds
    saved = 0
    for seed in seeds:
        # mflux names one seed `<stem>.png` and several `<stem>_seed_<n>.png`
        path = next((c for c in (f"{stem}_seed_{seed}.png", stem + ".png") if os.path.exists(c)), None)
        if not path:
            continue
        final = f"{stem}-s{seed}.png"
        os.replace(path, final)
        prov.append(final, prov.make_entry(final, route["model"], "mflux", prompt, seed=seed, size=f"{w}x{h}",
                                           note="slop_score calibration bank (median prompt), never shipped"))
        saved += 1
        print(final, flush=True)
    if saved < n:
        print(f"mflux ({route['model']}): {saved}/{n} saved. {rc.stderr[-300:]}", file=sys.stderr)
    return saved


def gen_slop(args):
    rec = load_recipes()
    discs = [args.discipline] if args.discipline else list(DISCIPLINES)
    routes = rec["slop"]["routes"]
    if args.route:
        routes = [r for r in routes if args.route in (r["provider"], r["model"])]
    env = nvidia_env()
    fails = 0
    for d in discs:
        spec = rec["slop"][d]
        out = raw_dir("slop", d)
        os.makedirs(out, exist_ok=True)
        for pi, prompt in enumerate(spec["prompts"]):
            for r in routes:
                done = existing_prompts(out)
                have = done.get((prompt, r.get("ledger_model", r["model"])), 0)
                n = r.get("per_prompt", args.per_route)
                if args.route and not n:
                    n = args.per_route  # a route that is off by default runs when asked for by name
                if have >= n:
                    continue
                name = f"{d}-p{pi:02d}-{slug(r['model'].split('/')[-1])}"
                if r["provider"] == "nvidia" and not env.get("NVIDIA_API_KEY", "").strip():
                    continue  # nvidia_env() already said how to set the key
                if r["provider"] == "mflux":
                    fails += gen_mflux(r, prompt, spec["aspect"], n - have, out, name, start=have) < n - have
                    continue
                model = [] if r["provider"] == "agy" else ["--model", r["model"]]
                rc = run(script_cmd("gen_image.py") + ["--provider", r["provider"]] + model + [
                          "--prompt", prompt, "--aspect", spec["aspect"], "-n", str(n - have), "--out", out,
                          "--name", name], env=env)
                fails += rc != 0
    print(f"gen-slop done ({fails} failed calls; rerun to fill gaps, finished prompts are skipped)")
    return 0


def existing_prompts(out):
    seen = {}
    for e in read_ledger(out):
        key = (e.get("prompt"), e.get("model"))
        seen[key] = seen.get(key, 0) + 1
    return seen


def read_ledger(folder):
    p = os.path.join(folder, "provenance.json")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        data = json.load(fh)
    items = data.get("items", data.get("files", data)) if isinstance(data, dict) else data
    return [e for e in items if isinstance(e, dict)]


def slug(s, n=24):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:n]


def add_folder(args):
    out = raw_dir(args.bank, args.discipline)
    os.makedirs(out, exist_ok=True)
    manifest = os.path.join(out, "added.json")
    items = json.load(open(manifest, encoding="utf-8")) if os.path.exists(manifest) else []
    n = 0
    for p in sorted(list_images(args.folder)):
        fname = f"added-{slug(args.source)}-{hashlib.sha1(p.encode()).hexdigest()[:8]}{os.path.splitext(p)[1].lower()}"
        shutil.copy2(p, os.path.join(out, fname))
        items.append({"file": fname, "source": args.source, "origin": os.path.abspath(p), "added": str(date.today())})
        n += 1
    with open(manifest, "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2)
    print(f"added {n} images to {args.bank}/{args.discipline} (source {args.source}); run `bank build` next")
    return 0


BEHANCE_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")


def add_behance(args):
    """Look-only: every project-module image of the given public Behance galleries, logged out, 1 req/s, into the
    PRO bank (local only). One gallery = one group, so a logofolio's pages never vouch for each other in the
    held-out split. Needs playwright: uv run --with playwright==1.65.3 scripts/slop_score.py bank add-behance ..."""
    import io
    import time
    import urllib.request
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright missing: uv run -q --with playwright==1.65.3 scripts/slop_score.py bank add-behance ...",
              file=sys.stderr)
        return 2
    from PIL import Image
    out = raw_dir("pro", args.discipline)
    os.makedirs(out, exist_ok=True)
    manifest = os.path.join(out, "added.json")
    items = json.load(open(manifest, encoding="utf-8")) if os.path.exists(manifest) else []
    have = {e["file"] for e in items}
    total = 0
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        page = br.new_context(user_agent=BEHANCE_UA, viewport={"width": 1400, "height": 1000}).new_page()
        for gid in [g.strip() for g in args.ids.split(",") if g.strip()]:
            gid = re.sub(r".*gallery/", "", gid).split("/")[0]
            if not gid.isdigit():
                print(f"skip {gid[:40]!r}: a Behance gallery id is digits only", file=sys.stderr)
                continue
            url = f"https://www.behance.net/gallery/{gid}/x"  # bare /gallery/<id> 404s after the js challenge
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(3)
            for _ in range(12):
                page.mouse.wheel(0, 2500)
                time.sleep(0.6)
            title = page.title().replace(" :: Behance", "")
            srcs = page.evaluate("() => [...document.querySelectorAll('img')].map(i => i.currentSrc || i.src)"
                                 ".filter(s => s.includes('/project_modules/'))")
            n, seen = 0, set()
            for src in srcs:
                key = src.split("/")[-1]
                if key in seen:
                    continue
                seen.add(key)
                fname = safeio.safe_name(f"behance-{gid}-{key.split('.')[0][:16]}.jpg")
                if fname in have:
                    continue
                big = re.sub(r"/project_modules/[^/]+/", "/project_modules/1400/", src)
                data = None
                for u in (big, src):
                    try:
                        req = urllib.request.Request(u, headers={"User-Agent": BEHANCE_UA, "Referer": page.url})
                        with safeio.urlopen(req, timeout=30) as resp:
                            data = safeio.read_capped(resp, safeio.MAX_IMAGE_BYTES)
                        break
                    except Exception:
                        continue
                time.sleep(1.0)
                if not data:
                    continue
                im = Image.open(io.BytesIO(data))
                if max(im.size) < 400:
                    continue
                im = im.convert("RGBA").convert("RGB") if im.mode in ("P", "LA", "RGBA") else im.convert("RGB")
                im.thumbnail((1400, 1400))
                im.save(os.path.join(out, fname), quality=88)
                items.append({"file": fname, "source": args.source, "group": f"behance:{gid}", "credit": title,
                              "origin": page.url, "kind": "look-only", "licence": "look-only (all rights reserved)",
                              "added": str(date.today())})
                n += 1
            total += n
            print(f"{gid}: {n} images | {title}", flush=True)
        br.close()
    with open(manifest, "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2)
    print(f"added {total} look-only images to pro/{args.discipline}; run `bank build` next. Never commit or publish them.")
    return 0 if total else 1


def list_images(folder):
    out = []
    for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith(IMG_EXT):
                out.append(os.path.join(root, f))
    return out


def collect_items(root=None, max_per=None, seed=7):
    """Walk raw/<bank>/<discipline>/ and describe every image: bank, discipline, file, source, group, credit."""
    root = root or os.path.join(cache_root(), "banks", "raw")
    items = []
    for bank in BANKS:
        for d in DISCIPLINES:
            folder = os.path.join(root, bank, d)
            if not os.path.isdir(folder):
                continue
            meta = {}
            refs_p = os.path.join(folder, "refs.json")
            if os.path.exists(refs_p):
                for e in json.load(open(refs_p, encoding="utf-8")):
                    f = e.get("file") or e.get("path") or ""
                    meta[os.path.basename(f)] = {"source": (e.get("site") or e.get("source") or "pro").split(":")[0],
                                                 "group": e.get("url") or e.get("page") or f,
                                                 "credit": e.get("creator") or "", "url": e.get("url") or ""}
            for e in read_ledger(folder):
                f = os.path.basename(e.get("file", ""))
                meta[f] = {"source": e.get("model") or e.get("provider") or "gen",
                           "group": f"{d}:{e.get('prompt', f)}", "credit": e.get("provider", ""), "url": ""}
            added = os.path.join(folder, "added.json")
            if os.path.exists(added):
                for e in json.load(open(added, encoding="utf-8")):
                    meta[e["file"]] = {"source": e.get("source", "added"), "group": e.get("group", e["file"]),
                                       "credit": e.get("credit", ""), "url": e.get("origin", "")}
            # `_seed_` files are mflux outputs still being written/renamed by a running gen-slop
            files = sorted(f for f in os.listdir(folder) if f.lower().endswith(IMG_EXT) and "_seed_" not in f)
            rows = []
            for f in files:
                m = meta.get(f, {"source": bank, "group": f, "credit": "", "url": ""})
                rows.append({"bank": bank, "discipline": d, "path": os.path.join(folder, f), "file": f, **m})
            if max_per and len(rows) > max_per:
                # hand-added items (owner picks, template samples) always stay, on top of the sampled cap
                keep = [r for r in rows if r["file"].startswith(("added-", "behance-"))]
                rest = [r for r in rows if r not in keep]
                rows = keep + random.Random(seed).sample(rest, min(len(rest), max_per))
            items.extend(rows)
    return items


# ------------------------------------------------------------------------------------------- bank build / load
def build(args):
    import numpy as np
    items = collect_items(max_per=args.max_per)
    counts = count(items)
    if not items or any(counts.get(b, 0) < 10 for b in BANKS):
        print(f"not enough images to build ({counts}); run `bank pull-pro` and `bank gen-slop` first", file=sys.stderr)
        return 3
    out = built_dir(args.model)
    os.makedirs(os.path.join(out, "thumbs"), exist_ok=True)
    emb_model = get_embedder(args.model)
    good, paths, empty = [], [], 0
    for it in items:
        try:
            if ink_share(it["path"]) < MIN_INK:
                empty += 1
                continue
            good.append(it)
            paths.append(it["path"])
        except Exception as e:  # unreadable file: skip, say so
            print(f"skip {it['path']}: {e}", file=sys.stderr)
    if empty:
        print(f"skipped {empty} near-empty images (under {MIN_INK:.0%} ink: blank slides, tiny corner marks)")
    windows = [BANNER_WINDOW if it["discipline"] == "banner" else None for it in good]
    emb = embed_cached(emb_model, paths, os.path.join(out, "emb_cache.npz"), windows)
    for i, it in enumerate(good):
        tid = f"{i:04d}.jpg"
        prep_image(it["path"], THUMB).save(os.path.join(out, "thumbs", tid), quality=85)
        it["thumb"] = tid
        it.pop("path_abs", None)
    np.save(os.path.join(out, "emb.npy"), emb)
    with open(os.path.join(out, "items.json"), "w", encoding="utf-8") as fh:
        json.dump(good, fh, indent=1)
    cal = run_calibration(out, emb, good, args.k)
    print_cal(cal)
    return 0


def file_key(path, window=None):
    st = os.stat(path)
    return f"v2|w{window}|{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}"  # v2: tiled wide images


def embed_cached(emb_model, paths, cache_path, windows=None):
    """Re-use embeddings of unchanged files between builds (keyed on path, size, mtime)."""
    import numpy as np
    cache = {}
    if os.path.exists(cache_path):
        z = np.load(cache_path, allow_pickle=False)
        cache = dict(zip(z["keys"].tolist(), z["emb"]))
    windows = windows or [None] * len(paths)
    keys = [file_key(p, w) for p, w in zip(paths, windows)]
    todo = [i for i, k in enumerate(keys) if k not in cache]
    print(f"embedding {len(todo)} new images with {emb_model.name} ({len(paths) - len(todo)} cached) ...", flush=True)
    if todo:
        new = emb_model.embed([paths[i] for i in todo], [windows[i] for i in todo])
        for i, v in zip(todo, new):
            cache[keys[i]] = v
        np.savez(cache_path, keys=np.array(list(cache)), emb=np.stack(list(cache.values())))
    return normalise(np.stack([cache[k] for k in keys]))


def run_calibration(out, emb, items, k=K):
    import numpy as np
    labels = [1 if it["bank"] == "slop" else 0 for it in items]
    groups = [f"{it['bank']}:{it['group']}" for it in items]
    discs = [it["discipline"] for it in items]
    cal = calibrate(emb, labels, groups, discs, k)
    cal["by_generator_holdout"] = source_holdout(emb, labels, [it["source"] for it in items], k)
    # slop self-density reference (leave-group-out top-k slop sim of every slop item), per discipline
    lab = np.asarray(labels)
    for bank_label, key in ((1, "slop_self_topk"), (0, "pro_self_topk")):
        dens = {}
        for d in DISCIPLINES + ("all",):
            sel = (lab == bank_label) & ((np.asarray(discs) == d) if d != "all" else True)
            idx = np.where(sel)[0]
            if len(idx) < 6:
                continue
            sims = emb[idx] @ emb[idx].T
            g = np.asarray(groups)[idx]
            sims[g[:, None] == g[None, :]] = -9
            dens[d] = sorted(float(v) for v in topk_mean(sims, k))
        cal[key] = dens
    np.save(os.path.join(out, "probe.npy"), fit_probe(emb, labels))
    cal["counts"] = count(items)
    cal["built"] = str(date.today())
    with open(os.path.join(out, "calibration.json"), "w", encoding="utf-8") as fh:
        json.dump(cal, fh, indent=1, default=float)
    return cal


def count(items):
    c = {}
    for it in items:
        c[it["bank"]] = c.get(it["bank"], 0) + 1
        key = f"{it['bank']}/{it['discipline']}"
        c[key] = c.get(key, 0) + 1
    return c


def print_cal(cal):
    print(f"held-out AUC {cal['heldout_auc']:.3f} (vote AUC {cal['heldout_vote_auc']:.3f}; train leave-group-out "
          f"AUC {cal['train_loo_auc']:.3f}); threshold p>={cal['threshold']:.2f}; at threshold "
          f"{json.dumps(cal['heldout_at_threshold'])}")
    if "probe_heldout_auc" in cal:
        print(f"linear probe (second opinion): held-out AUC {cal['probe_heldout_auc']:.3f}; at p>=0.5 "
              f"{json.dumps(cal['probe_heldout_at_0.5'])}")
    for d, v in cal.get("per_discipline", {}).items():
        if "heldout_auc" not in v:
            continue
        cut = f", threshold {v['threshold']:.2f}" if "threshold" in v else " (global threshold)"
        at = v.get("heldout_at_threshold", {})
        print(f"  {d:7s} held-out AUC {v['heldout_auc']:.3f}  (n={v['n']}, slop={v['slop']}{cut}; "
              f"tpr {at.get('tpr', 0):.2f} fpr {at.get('fpr', 0):.2f})")
    for s, v in cal.get("by_generator_holdout", {}).items():
        print(f"  unseen generator {s}: AUC {v['auc']:.3f} (n={v['n']})")


def load_bank(model):
    import numpy as np
    out = built_dir(model)
    try:
        emb = np.load(os.path.join(out, "emb.npy"))
        items = json.load(open(os.path.join(out, "items.json"), encoding="utf-8"))
        cal = json.load(open(os.path.join(out, "calibration.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    pp = os.path.join(out, "probe.npy")
    if os.path.exists(pp):
        cal["_probe"] = np.load(pp)
    return emb, items, cal, out


def status(args):
    raw = collect_items()
    c = count(raw)
    print(f"cache: {os.path.join(cache_root(), 'banks')}")
    print("raw images: " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())) if c else "raw images: none")
    b = load_bank(args.model)
    if not b:
        print(f"built bank ({args.model}): none. Run `bank build`.")
        return 3
    emb, items, cal, out = b
    print(f"built bank ({args.model}, {cal.get('built')}): {len(items)} images, " +
          ", ".join(f"{k}={v}" for k, v in sorted(cal.get("counts", {}).items())))
    print_cal(cal)
    stale = len(raw) != len(items)
    if stale:
        print(f"note: raw has {len(raw)} images, built bank has {len(items)}; rerun `bank build` to include them")
    return 0


# ------------------------------------------------------------------------------------------- scoring
def guess_discipline(path):
    from PIL import Image
    n = os.path.basename(path).lower()
    for d, pat in (("logo", r"icon|logo|mark|favicon|lockup"), ("banner", r"banner|header|cover"),
                   ("poster", r"poster"), ("ui", r"screen|(?<![a-z])ui(?![a-z])|website|(?<![a-z])app(?![a-z])")):
        if re.search(pat, n):
            return d
    w, h = Image.open(path).size
    r = w / max(1, h)
    return "banner" if r >= 2 else "poster" if r < 0.9 else "ui" if r > 1.2 else "logo"


def score_images(paths, discipline, emb_model, bank, k=K, compare_source=""):
    """Score paths against a loaded bank. discipline: one of DISCIPLINES, 'all', or 'auto'."""
    import numpy as np
    emb, items, cal, _ = bank
    ds = [guess_discipline(p) if discipline == "auto" else discipline for p in paths]
    q = emb_model.embed(paths, [BANNER_WINDOW if d == "banner" else None for d in ds])
    labels = np.asarray([1 if it["bank"] == "slop" else 0 for it in items])
    discs = np.asarray([it["discipline"] for it in items])
    results = []
    for i, p in enumerate(paths):
        d = ds[i]
        sel = np.ones(len(items), bool) if d == "all" else discs == d
        if (labels[sel] == 1).sum() < k or (labels[sel] == 0).sum() < k:
            sel = np.ones(len(items), bool)  # thin discipline: fall back to the whole bank
            d_used = "all"
        else:
            d_used = d
        si, pi = np.where(sel & (labels == 1))[0], np.where(sel & (labels == 0))[0]
        f = knn_features(q[i:i + 1], emb[si], emb[pi], k)
        margin = float(f["margin"][0])
        dmap = cal.get("per_discipline", {}).get(d_used, {})
        prob = apply_logistic(dmap.get("logistic", cal["logistic"]), margin)
        thr = dmap.get("threshold", cal["threshold"])
        verdict = "generic" if prob >= thr else "borderline" if prob >= max(0.0, thr - 0.15) else "distinct"
        ss, sp = emb[si] @ q[i], emb[pi] @ q[i]
        nn_s = [dict(neighbour(items[si[j]]), sim=round(float(ss[j]), 3)) for j in np.argsort(-ss)[:5]]
        nn_p = [dict(neighbour(items[pi[j]]), sim=round(float(sp[j]), 3)) for j in np.argsort(-sp)[:5]]
        ref = cal.get("slop_self_topk", {}).get(d_used) or cal.get("slop_self_topk", {}).get("all", [])
        extra = {}
        if compare_source:
            ti = np.where(np.asarray([it.get("source") == compare_source for it in items]))[0]
            if len(ti):
                st = emb[ti] @ q[i]
                s_t = float(topk_mean(st[None], k)[0])
                extra = {"compare_source": compare_source, "sim_target": round(s_t, 4),
                         "margin_vs_target": round(float(f["s_slop"][0]) - s_t, 4),
                         "nearest_target": [dict(neighbour(items[ti[j]]), sim=round(float(st[j]), 3))
                                            for j in np.argsort(-st)[:5]]}
        med = density_pct(float(f["s_slop"][0]), ref)
        pref = cal.get("pro_self_topk", {}).get(d_used) or cal.get("pro_self_topk", {}).get("all", [])
        pro_typ = density_pct(float(f["s_pro"][0]), pref) if pref else 1.0
        if med < 0.10 and pro_typ < 0.10:
            # sparser than 90% of both banks' own neighbourhoods: kNN has nothing close to compare with
            verdict = "unclear (unlike both banks)"
        results.append({**extra,
            "image": p, "discipline": d_used, "slop_score": round(prob, 3), "verdict": verdict,
            "threshold": round(thr, 3), "margin": round(margin, 4), "sim_slop": round(float(f["s_slop"][0]), 4),
            "sim_pro": round(float(f["s_pro"][0]), 4), "vote": round(float(f["vote"][0]), 2),
            "median_ness": round(med, 2), "pro_typicality": round(pro_typ, 2),
            "probe": round(float(probe_prob(cal["_probe"], q[i])[0]), 3) if "_probe" in cal else None,
            "nearest_slop": nn_s, "nearest_pro": nn_p,
        })
    return results


def short_source(src):
    s = str(src).split("/")[-1].lower()
    for pat, name in (("z-image", "z-image"), ("klein", "flux2-klein"), ("agy", "gemini"), ("flux", "flux")):
        if pat in s:
            return name
    return s[:18]


def short_name(path):
    parts = os.path.abspath(path).split(os.sep)
    return "/".join(parts[-2:])


def neighbour(it):
    return {"bank": it["bank"], "discipline": it["discipline"], "source": it.get("source", ""),
            "credit": it.get("credit", ""), "url": it.get("url", ""), "file": it["file"], "thumb": it.get("thumb", "")}


def draw_sheet(results, bank_dir, out_path, cell=180):
    """One block per scored image: the image, then its 5 nearest SLOP (red rule) and 5 nearest PRO (green rule)."""
    from PIL import Image, ImageDraw, ImageFont
    pad, label_h = 10, 34
    row_w = pad + cell + pad * 2 + 5 * (cell + pad)
    block_h = 2 * (cell + label_h + pad) + 34
    sheet = Image.new("RGB", (row_w, pad + len(results) * block_h), (24, 24, 24))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=13)
        big = ImageFont.load_default(size=16)
    except TypeError:  # Pillow < 10.1
        font = big = ImageFont.load_default()
    y = pad
    for r in results:
        probe = f"  probe {r['probe']:.2f}" if r.get("probe") is not None else ""
        head = (f"{short_name(r['image'])}  [{r['discipline']}]  slop {r['slop_score']:.2f} ({r['verdict']}, "
                f"thr {r['threshold']:.2f})  margin {r['margin']:+.3f}  vote {r['vote']:.0%}  median-ness {r['median_ness']:.0%}{probe}")
        dr.text((pad, y + 6), head, fill=(240, 240, 240), font=big)
        y += 30
        q = prep_image(r["image"], cell)
        sheet.paste(q, (pad, y + (cell + label_h + pad) // 2))
        for row, (key, col, name) in enumerate((("nearest_slop", (220, 60, 50), "SLOP"),
                                                ("nearest_pro", (60, 190, 90), "PRO"))):
            yy = y + row * (cell + label_h + pad)
            x = pad + cell + pad * 2
            dr.text((x - pad - 2, yy), name[0], fill=col, font=font)
            for nb in r[key]:
                tp = os.path.join(bank_dir, "thumbs", nb["thumb"])
                if os.path.exists(tp):
                    sheet.paste(Image.open(tp).convert("RGB").resize((cell, cell)), (x, yy))
                dr.rectangle([x, yy + cell, x + cell, yy + cell + 3], fill=col)
                cap = f"{nb['sim']:.3f} {short_source(nb['source'])}"[:28]
                dr.text((x + 2, yy + cell + 6), cap, fill=(220, 220, 220), font=font)
                if nb.get("credit") and nb["bank"] == "pro":
                    dr.text((x + 2, yy + cell + 19), str(nb["credit"])[:26], fill=(150, 150, 150), font=font)
                x += cell + pad
        y += block_h - 30
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path, quality=88)
    return out_path


def score_cmd(args):
    bank = load_bank(args.model)
    if not bank:
        print(f"no built bank for {args.model} under {os.path.join(cache_root(), 'banks')}. Build it: "
              "`slop_score.py bank pull-pro`, `bank gen-slop`, `bank build`.", file=sys.stderr)
        return 3
    paths = []
    for p in args.images:
        if os.path.isdir(p):
            paths.extend(sorted(list_images(p)))
        elif os.path.exists(p):
            paths.append(p)
        else:
            print(f"not found: {p}", file=sys.stderr)
            return 2
    if not paths:
        print("no images given", file=sys.stderr)
        return 2
    res = score_images(paths, args.discipline, get_embedder(args.model), bank, args.k, args.compare_source)
    cal = {k: v for k, v in bank[2].items() if k != "_probe"}
    for r in res:
        top_s = ", ".join(f"{short_source(n['source'])}:{n['sim']:.2f}" for n in r["nearest_slop"][:3])
        top_p = ", ".join(f"{short_source(n['source'])}:{n['sim']:.2f}" for n in r["nearest_pro"][:3])
        probe = f" probe {r['probe']:.2f}" if r.get("probe") is not None else ""
        print(f"{r['slop_score']:.2f} {r['verdict']:10s} [{r['discipline']}] {short_name(r['image'])}  margin "
              f"{r['margin']:+.3f} vote {r['vote']:.0%} median-ness {r['median_ness']:.0%}{probe}  | slop nn {top_s} "
              f"| pro nn {top_p}")
        if "sim_target" in r:
            print(f"     vs {r['compare_source']}: sim {r['sim_target']:.3f} (slop {r['sim_slop']:.3f}, "
                  f"slop minus target {r['margin_vs_target']:+.3f})")
    print(f"(bank {args.model}, held-out AUC {cal['heldout_auc']:.3f}, threshold {cal['threshold']:.2f}; "
          "a score is evidence, not a crit: open the sheet)")
    if args.sheet:
        print("sheet: " + draw_sheet(res, bank[3], args.sheet))
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"tool": "slop_score", "model": args.model, "date": str(date.today()),
                       "heldout_auc": cal["heldout_auc"], "threshold": cal["threshold"], "results": res}, fh, indent=1,
                      default=float)
        print("json: " + args.json)
    if args.fail_on_generic and any(r["verdict"] == "generic" for r in res):
        return 1
    return 0


# ------------------------------------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=os.environ.get("SLOP_SCORE_MODEL", DEFAULT_MODEL), choices=list(MODELS))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="score images against the banks")
    s.add_argument("images", nargs="+")
    s.add_argument("--discipline", default="auto", choices=list(DISCIPLINES) + ["all", "auto"])
    s.add_argument("--k", type=int, default=K)
    s.add_argument("--sheet", help="write a nearest-neighbour contact sheet here (.jpg)")
    s.add_argument("--json", help="write results here")
    s.add_argument("--compare-source", default="", help="also report similarity to one bank source, e.g. owner-pick")
    s.add_argument("--fail-on-generic", action="store_true", help="exit 1 if any image is 'generic'")
    b = sub.add_parser("bank", help="build and inspect the local calibration banks")
    bs = b.add_subparsers(dest="bank_cmd", required=True)
    bs.add_parser("status")
    p = bs.add_parser("pull-pro", help="look-only pro refs via inspo.py (recipes in data/slop_score_banks.json)")
    p.add_argument("--discipline", choices=DISCIPLINES)
    p.add_argument("--sites", default="")
    p.add_argument("--limit", type=int, default=12)
    g = bs.add_parser("gen-slop", help="median-prompt images via gen_image.py (free routes only)")
    g.add_argument("--discipline", choices=DISCIPLINES)
    g.add_argument("--per-route", type=int, default=2)
    g.add_argument("--route", default="", help="only this provider or model")
    a = bs.add_parser("add", help="add a folder of your own samples (e.g. obvious AI templates) to a bank")
    a.add_argument("folder")
    a.add_argument("--bank", required=True, choices=BANKS)
    a.add_argument("--discipline", required=True, choices=DISCIPLINES)
    a.add_argument("--source", default="added")
    ab = bs.add_parser("add-behance", help="look-only: images of public Behance galleries (e.g. the owner's "
                       "target logofolios) into the PRO bank; needs --with playwright==1.65.3")
    ab.add_argument("ids", help="comma list of gallery ids or URLs")
    ab.add_argument("--discipline", default="logo", choices=DISCIPLINES)
    ab.add_argument("--source", default="behance-pick")
    bb = bs.add_parser("build", help="embed both banks and calibrate (held-out AUC, threshold)")
    bb.add_argument("--max-per", type=int, default=150, help="cap per bank x discipline, plus hand-added items")
    bb.add_argument("--k", type=int, default=K)
    args = ap.parse_args(argv)
    if args.cmd == "score":
        return score_cmd(args)
    return {"status": status, "pull-pro": pull_pro, "gen-slop": gen_slop, "add": add_folder, "add-behance": add_behance,
            "build": build}[args.bank_cmd](args)


if __name__ == "__main__":
    sys.exit(main())
