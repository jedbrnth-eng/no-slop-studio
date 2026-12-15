#!/usr/bin/env python3
"""safeio: small guards shared by every script that fetches remote data or saves files named from it.

Not a CLI. Import it from a sibling script (`import safeio`): the scripts directory is on sys.path when a
script runs, and tests add it explicitly.

  safe_name(s)            one path component from untrusted text: no separators, no dots-only, no leading dash
  confine(root, rel)      join root + rel and refuse anything that resolves outside root (realpath, symlinks too)
  check_url(url)          http(s) only: urllib also opens file://, ftp:// and data: URLs, which a scraped page
                          could hand us to read local files
  urlopen(req, timeout)   check_url on the request, then urllib with a mandatory timeout and a scheme-checked
                          redirect handler
  read_capped(resp, cap)  read a response body, raising when it passes `cap` bytes
  image_kind(data)        'jpg' | 'png' | 'gif' | 'webp' | 'avif' | 'heic' | 'svg' | None from magic bytes
  redact(text)            mask API keys and bearer tokens in a string before it is printed or written
"""
import os
import re
import urllib.error
import urllib.parse
import urllib.request

MAX_IMAGE_BYTES = 40 * 1024 * 1024      # a reference image or generated frame
MAX_PAGE_BYTES = 15 * 1024 * 1024       # an HTML or JSON page
MAX_ASSET_BYTES = 4 * 1024 * 1024 * 1024  # a texture zip or 3D model (Poly Haven 8k sets are large)
SCHEMES = ("http", "https")


class UnsafeError(ValueError):
    """A remote value tried to leave the output folder, use a non-http scheme, or overflow a size cap."""


def safe_name(s, default="file", maxlen=120):
    """One filesystem-safe path component from untrusted text. Keeps letters, digits, dot, dash, underscore,
    space and brackets; drops separators and control characters; never '.', '..', hidden or dash-leading."""
    s = os.path.basename(str(s or "").replace("\\", "/"))
    s = re.sub(r"[^\w.\- \[\]()]+", "_", s, flags=re.UNICODE).strip(" .")
    s = s.lstrip("-.") or default
    if len(s) > maxlen:
        stem, ext = os.path.splitext(s)
        s = stem[:maxlen - len(ext[:12])] + ext[:12]
    return s


def confine(root, rel):
    """root/rel as a real path, raising UnsafeError if it lands outside root (absolute rel, '..', symlink)."""
    if rel is None or str(rel) == "" or "\x00" in str(rel):
        raise UnsafeError("empty or NUL path from remote data")
    base = os.path.realpath(root)
    p = os.path.realpath(os.path.join(base, str(rel).replace("\\", "/")))
    if p != base and not p.startswith(base + os.sep):
        raise UnsafeError("path escapes the output folder: %r" % (rel,))
    return p


def check_url(url):
    """Return url when it is http(s) with a host; raise UnsafeError otherwise."""
    p = urllib.parse.urlsplit(str(url or "").strip())
    if p.scheme.lower() not in SCHEMES or not p.netloc:
        raise UnsafeError("refusing non-http(s) URL: %r" % (redact(str(url))[:120],))
    return url


def urlopen(req, timeout):
    """urllib.request.urlopen with an http(s)-only check and a required timeout. urllib itself only follows
    redirects to http/https/ftp; the final URL is checked again so an ftp hop is refused before reading."""
    url = req.full_url if isinstance(req, urllib.request.Request) else req
    check_url(url)
    if not timeout:
        raise ValueError("timeout is required")
    r = urllib.request.urlopen(req, timeout=timeout)  # looked up at call time so tests can patch it
    final = getattr(r, "geturl", lambda: url)() or url
    if isinstance(final, str) and final != url:
        try:
            check_url(final)
        except UnsafeError:
            r.close()
            raise
    return r


def read_capped(resp, cap=MAX_PAGE_BYTES):
    """Body of an open response, refusing a declared or actual size over cap bytes."""
    try:
        declared = int(resp.headers.get("Content-Length") or 0)
    except (TypeError, ValueError, AttributeError):
        declared = 0
    if declared > cap:
        raise UnsafeError("response is %d bytes, over the %d-byte cap" % (declared, cap))
    try:
        data = resp.read(cap + 1)
    except TypeError:  # file-like stand-ins whose read() takes no size
        data = resp.read()
    if len(data) > cap:
        raise UnsafeError("response passed the %d-byte cap" % cap)
    return data


def copy_capped(resp, fh, cap=MAX_ASSET_BYTES, chunk=1 << 16, on_chunk=None):
    """Stream a response into an open file, raising UnsafeError past cap bytes. Returns bytes written."""
    n = 0
    while True:
        try:
            c = resp.read(chunk)
        except TypeError:
            c = resp.read() if n == 0 else b""
        if not c:
            return n
        n += len(c)
        if n > cap:
            raise UnsafeError("download passed the %d-byte cap" % cap)
        if on_chunk:
            on_chunk(c)
        fh.write(c)


def image_kind(data):
    """Image type from magic bytes, or None (HTML error pages, scripts, archives are None)."""
    b = bytes(data[:64])
    if b.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[4:8] == b"ftyp" and b[8:12] in (b"avif", b"avis"):
        return "avif"
    if b[4:8] == b"ftyp" and b[8:12] in (b"heic", b"heix", b"mif1", b"msf1"):
        return "heic"
    head = bytes(data[:512]).lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return "svg"
    return None


_SECRET_RES = [
    (re.compile(r"(?i)\b(bearer|key|token)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 <redacted>"),
    (re.compile(r"(?i)([?&](?:api[_-]?key|key|token|access_token|auth|sig|signature|x-amz-signature)=)[^&#\s]+"),
     r"\1<redacted>"),
    (re.compile(r"\b(nvapi-|sk-|hf_|msy_|AIza)[A-Za-z0-9_-]{8,}"), r"\1<redacted>"),
]


def redact(text):
    """Mask bearer tokens, key=... query params and well-known key prefixes in a string."""
    s = str(text)
    for rx, rep in _SECRET_RES:
        s = rx.sub(rep, s)
    return s
