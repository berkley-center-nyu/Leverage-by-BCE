#!/usr/bin/env python3
"""postkit (Launch): exact platform sizes, contrast, the chosen look's parts, and a QR code writer.

Carried from the Smoke Test skill's postkit.py (Leverage by BCE) as Launch's own code. Launch keeps to the Python
standard library, so it does not carry postkit's Pillow drawing canvas: launch_page.py turns the sizes below into
drawing plans, and launch.html draws them in the browser, where the student saves each one as a PNG.

    python3 postkit.py sizes            the sizes Launch draws, with where each one comes from
    python3 postkit.py qr <address>     prints the QR code for an address as text, to check it by eye

Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi.
"""
import json
import sys

# Exact sizes in pixels, as the platforms recommend them (checked 2026-11-20).
SIZES = {
    "linkedin-logo": (400, 400),        # LinkedIn Page logo
    "linkedin-cover": (1128, 191),      # LinkedIn Page cover image
    "instagram-profile": (320, 320),    # Instagram profile picture (shown in a circle)
    "instagram-post": (1080, 1350),     # Instagram feed post, 4:5
    "wordmark": (1200, 400),            # the brand's wordmark, for the guide and the deck
}
SIZE_SOURCES = {
    "linkedin-logo": "https://www.figma.com/resource-library/linkedin-size-guide/",
    "linkedin-cover": "https://www.figma.com/resource-library/linkedin-size-guide/",
    "instagram-profile": "https://metricool.com/instagram-limits/",
    "instagram-post": "https://metricool.com/instagram-limits/",
    "wordmark": "",
}
# Text limits the platforms set (checked 2026-11-20).
LIMITS = {"instagram_bio": 150, "instagram_handle": 30, "instagram_caption": 2200,
          "linkedin_tagline": 120, "linkedin_about": 2000}


def _rgb(c):
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def contrast(fg, bg):
    """WCAG contrast ratio between two hex colours."""
    def lum(c):
        vals = []
        for v in _rgb(c):
            v /= 255
            vals.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        r, g, b = vals
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def look_parts(look):
    """(background, text, [accents], [supports], [typefaces]) from a look (a dict or a look.json path),
    in the order the look lists them, so a drawing never types a colour by hand."""
    if isinstance(look, str):
        with open(look, encoding="utf-8") as f:
            look = json.load(f)
    by = {}
    for c in look.get("colours", []):
        by.setdefault(c.get("role"), []).append(c["hex"])
    return (by.get("background", ["#FFFFFF"])[0], by.get("text", ["#000000"])[0],
            by.get("accent", []), by.get("support", []), [k["family"] for k in look.get("type", [])])


# ---- QR codes ----
# Why it is built in: print pieces need a code that opens the page, and the chats students use can't count on a QR
# library being installed. This writes the standard (ISO/IEC 18004) code itself: byte mode, error correction M,
# versions 1 to 9, which holds an address of up to 180 bytes. tests/test_qr.py reads every size back with OpenCV.
QR_MAX_BYTES = 180
_QR_M = {  # version: (error-correction codewords per block, [(blocks, data codewords in each), ...])
    1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]), 5: (24, [(2, 43)]),
    6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]), 9: (22, [(3, 36), (2, 37)]),
}
_QR_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46]}
_GF_EXP, _GF_LOG = [0] * 512, [0] * 256
_v = 1
for _i in range(255):
    _GF_EXP[_i], _GF_LOG[_v] = _v, _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a, b):
    return 0 if a == 0 or b == 0 else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_ec(data, n):
    """The n Reed-Solomon error-correction codewords for a block of data codewords."""
    gen = [1]
    for i in range(n):
        nxt = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, _GF_EXP[i])
        gen = nxt
    rem = [0] * n
    for d in data:
        f = d ^ rem[0]
        rem = rem[1:] + [0]
        for j in range(n):
            rem[j] ^= _gf_mul(gen[j + 1], f)
    return rem


def _qr_format_bits(mask):
    data = mask                       # error correction M is 00, so the five data bits are just the mask number
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def _qr_version_bits(version):
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return (version << 12) | rem


_QR_MASKS = [
    lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0, lambda i, j: (i + j) % 3 == 0,
    lambda i, j: (i // 2 + j // 3) % 2 == 0, lambda i, j: (i * j) % 2 + (i * j) % 3 == 0,
    lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0, lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0,
]


def _qr_penalty(m):
    size, score = len(m), 0
    lines = [row for row in m] + [[m[r][c] for r in range(size)] for c in range(size)]
    for line in lines:
        run = 1
        for k in range(1, size):
            if line[k] == line[k - 1]:
                run += 1
            else:
                if run >= 5:
                    score += run - 2
                run = 1
        if run >= 5:
            score += run - 2
        bits = "".join("1" if b else "0" for b in line)
        score += 40 * (bits.count("10111010000") + bits.count("00001011101"))
    for r in range(size - 1):
        for c in range(size - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    dark = sum(sum(1 for b in row if b) for row in m)
    score += 10 * int(abs(dark * 100 / (size * size) - 50) // 5)
    return score


def qr_matrix(text):
    """The QR code for text as rows of True (dark) and False (light), without the quiet zone around it."""
    data = text.encode("utf-8")
    if len(data) > QR_MAX_BYTES:
        raise ValueError(f"too long for the QR code: {len(data)} bytes, {QR_MAX_BYTES} at most")
    version = next(v for v in sorted(_QR_M) if sum(n * d for n, d in _QR_M[v][1]) - 2 >= len(data))
    ec_len, groups = _QR_M[version]
    total = sum(n * d for n, d in groups)
    bits = [0, 1, 0, 0] + [(len(data) >> k) & 1 for k in range(7, -1, -1)]
    for byte in data:
        bits += [(byte >> k) & 1 for k in range(7, -1, -1)]
    bits += [0] * min(4, total * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    words = [int("".join(map(str, bits[k:k + 8])), 2) for k in range(0, len(bits), 8)]
    pad = 0
    while len(words) < total:
        words.append((0xEC, 0x11)[pad % 2])
        pad += 1
    blocks, at = [], 0
    for n, d in groups:
        for _ in range(n):
            blocks.append(words[at:at + d])
            at += d
    ecs = [_rs_ec(b, ec_len) for b in blocks]
    stream = [b[k] for k in range(max(len(b) for b in blocks)) for b in blocks if k < len(b)]
    stream += [e[k] for k in range(ec_len) for e in ecs]
    stream_bits = [(w >> k) & 1 for w in stream for k in range(7, -1, -1)]

    size = 17 + 4 * version
    m = [[False] * size for _ in range(size)]
    fixed = [[False] * size for _ in range(size)]

    def put(row, col, dark):
        if 0 <= row < size and 0 <= col < size:
            m[row][col], fixed[row][col] = bool(dark), True

    for k in range(size):                                   # timing lines
        put(6, k, k % 2 == 0)
        put(k, 6, k % 2 == 0)
    for cr, cc in ((3, 3), (3, size - 4), (size - 4, 3)):    # the three corner squares, with their light border
        for dr in range(-4, 5):
            for dc in range(-4, 5):
                put(cr + dr, cc + dc, max(abs(dr), abs(dc)) not in (2, 4))
    centres = _QR_ALIGN[version]
    for a in centres:                                        # the small alignment squares
        for b in centres:
            if (a, b) in ((6, 6), (6, centres[-1]), (centres[-1], 6)):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    put(a + dr, b + dc, max(abs(dr), abs(dc)) != 1)

    def format_cells(mask):
        """Where the 15 format bits go (two copies), as (row, col, dark), plus the one module that is always dark."""
        f = _qr_format_bits(mask)
        bit = lambda k: (f >> k) & 1
        out = [(k, 8, bit(k)) for k in range(6)] + [(7, 8, bit(6)), (8, 8, bit(7)), (8, 7, bit(8))]
        out += [(8, 14 - k, bit(k)) for k in range(9, 15)]
        out += [(8, size - 1 - k, bit(k)) for k in range(8)]
        out += [(size - 15 + k, 8, bit(k)) for k in range(8, 15)]
        return out + [(size - 8, 8, 1)]

    for row, c, dark in format_cells(0):                     # reserves the format cells; the real bits go in below
        put(row, c, dark)
    if version >= 7:
        vb = _qr_version_bits(version)
        for k in range(18):
            a, b = size - 11 + k % 3, k // 3
            put(b, a, (vb >> k) & 1)
            put(a, b, (vb >> k) & 1)

    cells, col, upward = [], size - 1, True                  # the data path: two columns at a time, zigzag from bottom right
    while col > 0:
        if col == 6:
            col -= 1
        for row in (range(size - 1, -1, -1) if upward else range(size)):
            for c in (col, col - 1):
                if not fixed[row][c]:
                    cells.append((row, c))
        upward = not upward
        col -= 2
    for k, (row, c) in enumerate(cells):
        m[row][c] = bool(stream_bits[k]) if k < len(stream_bits) else False

    best = None
    for mask, rule in enumerate(_QR_MASKS):
        trial = [row[:] for row in m]
        for row, c in cells:
            if rule(row, c):
                trial[row][c] = not trial[row][c]
        for row, c, dark in format_cells(mask):
            trial[row][c] = bool(dark)
        score = _qr_penalty(trial)
        if best is None or score < best[0]:
            best = (score, trial)
    return best[1]


def qr_svg(text, size=240, dark="#000000", light="#FFFFFF"):
    """The QR code as an SVG element, with the standard 4-module quiet zone, in the look's own dark and light."""
    m = qr_matrix(text)
    n = len(m) + 8
    cells = "".join(f"M{c + 4} {r + 4}h1v1h-1z" for r, row in enumerate(m) for c, dark_cell in enumerate(row) if dark_cell)
    return (f'<svg class="qr" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{size}" height="{size}" '
            f'shape-rendering="crispEdges" role="img" aria-label="QR code for {text}">'
            f'<rect width="{n}" height="{n}" fill="{light}"/><path d="{cells}" fill="{dark}"/></svg>')


def main():
    args = sys.argv[1:]
    if args[:1] == ["sizes"]:
        for name, (w, h) in SIZES.items():
            print(f"{name}: {w} x {h} px  {SIZE_SOURCES[name]}")
    elif args[:1] == ["qr"] and len(args) == 2:
        for row in qr_matrix(args[1]):
            print("".join("##" if b else "  " for b in row))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
