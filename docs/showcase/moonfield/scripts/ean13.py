"""EAN-13 as SVG (mm units). Standard module 0.33 mm (100 %), bars 22.85 mm, quiet zones 11X left, 7X right."""
L = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]
G = ["0100111", "0110011", "0011011", "0100001", "0011101", "0111001", "0000101", "0010001", "0001001", "0010111"]
R = ["1110010", "1100110", "1101100", "1000010", "1011100", "1001110", "1010000", "1000100", "1001000", "1110100"]
PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def check_digit(d12):
    s = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(d12))
    return str((10 - s % 10) % 10)


def modules(code):
    p = PARITY[int(code[0])]
    bits = "101"
    for i, c in enumerate(code[1:7]):
        bits += (L if p[i] == "L" else G)[int(c)]
    bits += "01010"
    for c in code[7:]:
        bits += R[int(c)]
    bits += "101"
    return bits


def svg(d12, x=0.0, y=0.0, X=0.33, bar_h=22.85, colour="#000", font="Barlow Semi Condensed"):
    """Returns (svg fragment, total width mm, total height mm). Origin = top-left of the left quiet zone."""
    code = d12 + check_digit(d12)
    bits = modules(code)
    qz_l, qz_r = 11 * X, 7 * X
    guard = {0, 1, 2, 45, 46, 47, 48, 49, 92, 93, 94}
    out = []
    i = 0
    while i < len(bits):
        if bits[i] == "1":
            j = i
            while j < len(bits) and bits[j] == "1":
                j += 1
            h = bar_h + (5 * X if i in guard else 0)
            out.append(f'<rect x="{x + qz_l + i * X:.3f}" y="{y:.3f}" width="{(j - i) * X:.3f}" height="{h:.3f}" fill="{colour}"/>')
            i = j
        else:
            i += 1
    fs = 8 * X * 1.05  # digits ~ 2.77 mm
    ty = y + bar_h + fs * 0.92
    t = f'font-family="{font}" font-size="{fs:.2f}" fill="{colour}" font-weight="500"'
    out.append(f'<text x="{x + qz_l - 1.2:.2f}" y="{ty:.2f}" {t} text-anchor="end">{code[0]}</text>')
    out.append(f'<text x="{x + qz_l + 24 * X:.2f}" y="{ty:.2f}" {t} text-anchor="middle" letter-spacing="0.55">{code[1:7]}</text>')
    out.append(f'<text x="{x + qz_l + 71 * X:.2f}" y="{ty:.2f}" {t} text-anchor="middle" letter-spacing="0.55">{code[7:]}</text>')
    w = qz_l + 95 * X + qz_r
    return "\n".join(out), w, bar_h + fs * 1.05, code
