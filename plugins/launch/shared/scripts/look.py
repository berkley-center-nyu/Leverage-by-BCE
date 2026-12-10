#!/usr/bin/env python3
"""The look check and the typeface files, carried from the Smoke Test skill (smoke.py look and fonts, 0.2.2).

    python3 look.py look --in launch-work/look-A.json [--page some-page.html ...]
    python3 look.py fonts --in launch-work/look-A.json --to <a page's folder>

Why: in class tests, designs for different products came out looking alike. So a look is written down first, from
the student's own words and their customers' world, and checked here before anyone sees it: no AI-default look
unless the student asked for it, readable text, an accent that stands out, bundled typefaces only.

launch_page.py runs the same check on every look in launch.json, so a look that fails never reaches the page.
Python standard library only. Built for the Berkley Center for Entrepreneurship by Nayan Kanaparthi.
"""
import argparse
import colorsys
import json
import os
import re
import shutil
import sys

FONT_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts"))
LOOK_ROLES = ["background", "text", "accent", "support"]
HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")
PAGE_HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
PAGE_FUNC = re.compile(r"\b(rgba?|hsla?)\(([^)]*)\)", re.I)
PAGE_FONT = re.compile(r"font-family\s*:\s*([^;}]+)", re.I)
PAGE_VAR = re.compile(r"(--[\w-]+)\s*:\s*([^;}]+)")
FONT_STYLES = {"Regular": (400, "normal"), "Bold": (700, "normal"), "Italic": (400, "italic"), "BoldItalic": (700, "italic")}


def bundled_fonts():
    try:
        return sorted({f[:-4].partition("-")[0] for f in os.listdir(FONT_DIR) if f.endswith(".ttf")})
    except OSError:
        return []


def font_files(family):
    """The bundled files of one typeface, as (file name, CSS weight, CSS style)."""
    return [(f"{family}-{style}.ttf", weight, slant) for style, (weight, slant) in FONT_STYLES.items()
            if os.path.exists(os.path.join(FONT_DIR, f"{family}-{style}.ttf"))]


# ---- line spacing from the typeface's own shapes ----
# Why: a fixed line height fits some typefaces and not others. Boldonse's letters stand about 1.6 em tall from the top
# of a capital to the foot of a "y", so at a line height of 1.06 one line's descenders ran into the next line's
# capitals. So the spacing is read from the font file itself: how far its letters reach above and below the baseline
# (the glyphs' own boxes), and where a browser puts the baseline in a line (the hhea and Windows metrics).
INK_BASE = "".join(chr(c) for c in range(33, 127))      # every letter, digit and sign on a keyboard
INK_GAP = 0.08                                          # clear space between one line's lowest ink and the next line's highest, in em
INK_SLACK = 0.03                                        # room for the browser's rounding at the top and foot of a block, in em
_INK = {}


def _u16(b, at):
    return int.from_bytes(b[at:at + 2], "big")


def _s16(b, at):
    v = _u16(b, at)
    return v - 65536 if v >= 32768 else v


def _font_file(family, weight):
    for style in (("Bold", "Regular") if weight >= 700 else ("Regular", "Bold")):
        p = os.path.join(FONT_DIR, f"{family}-{style}.ttf")
        if os.path.exists(p):
            return p
    return ""


def _glyph_boxes(path):
    """Every character the font maps (basic plane), with its glyph's top and bottom in font units, and the font's
    units per em, hhea ascent and descent, and the ascent and descent Windows uses."""
    with open(path, "rb") as f:
        b = f.read()
    tables = {b[12 + 16 * i:16 + 16 * i].decode("latin-1"): int.from_bytes(b[20 + 16 * i:24 + 16 * i], "big")
              for i in range(_u16(b, 4))}
    head, hhea, os2, cmap, loca, glyf = (tables.get(t) for t in ("head", "hhea", "OS/2", "cmap", "loca", "glyf"))
    upm, long_loca = _u16(b, head + 18), _s16(b, head + 50) == 1
    asc, desc = _s16(b, hhea + 4), -_s16(b, hhea + 6)
    win = (asc, desc)
    if os2 is not None:     # Windows places the baseline by the typo metrics when the font asks for them, else by its own pair
        win = (_s16(b, os2 + 68), -_s16(b, os2 + 70)) if (_u16(b, os2 + 62) >> 7) & 1 else (_u16(b, os2 + 74), _u16(b, os2 + 76))
    sub = None
    for i in range(_u16(b, cmap + 2)):
        pid, eid, off = _u16(b, cmap + 4 + 8 * i), _u16(b, cmap + 6 + 8 * i), int.from_bytes(b[cmap + 8 + 8 * i:cmap + 12 + 8 * i], "big")
        if _u16(b, cmap + off) == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4), (0, 1), (0, 0)):
            sub = cmap + off
            break
    boxes = {}
    if sub is None or loca is None or glyf is None:
        return upm, asc, desc, win, boxes
    seg = _u16(b, sub + 6) // 2
    ends, starts = sub + 14, sub + 16 + 2 * seg
    deltas, ranges = starts + 2 * seg, starts + 4 * seg

    def glyph(gid):
        at = loca + (4 * gid if long_loca else 2 * gid)
        s, e = ((int.from_bytes(b[at:at + 4], "big"), int.from_bytes(b[at + 4:at + 8], "big")) if long_loca
                else (2 * _u16(b, at), 2 * _u16(b, at + 2)))
        return None if e <= s else (_s16(b, glyf + s + 8), _s16(b, glyf + s + 4))   # (yMax, yMin)

    for i in range(seg):
        start, end = _u16(b, starts + 2 * i), _u16(b, ends + 2 * i)
        delta, ro = _s16(b, deltas + 2 * i), _u16(b, ranges + 2 * i)
        for ch in range(start, min(end, 0xFFFE) + 1):
            if ro:
                gid = _u16(b, ranges + 2 * i + ro + 2 * (ch - start))
                gid = (gid + delta) & 0xFFFF if gid else 0
            else:
                gid = (ch + delta) & 0xFFFF
            box = glyph(gid) if gid else None
            if box:
                boxes[chr(ch)] = box
    return upm, asc, desc, win, boxes


def ink_metrics(family, weight=400, chars=""):
    """How far the letters reach, in em: (ink above the baseline, ink below it, the hhea ascent and descent, the Windows
    ascent and descent), over every keyboard character and the characters in chars."""
    path = _font_file(family, weight)
    if not path:
        return None
    if path not in _INK:
        _INK[path] = _glyph_boxes(path)
    upm, asc, desc, win, boxes = _INK[path]
    want = [boxes[c] for c in set(INK_BASE) | set(chars or "") if c in boxes]
    top = max([y1 for y1, _ in want] or [asc])
    low = min([y0 for _, y0 in want] or [-desc])
    return top / upm, -low / upm, asc / upm, desc / upm, win[0] / upm, win[1] / upm


def line_fit(family, weight=400, chars="", design=1.1):
    """A line height (in em) at which no line's ink touches the next line's, and the padding above and below (in em)
    that keeps the first and last lines' ink inside the element, so it never runs into what sits around it."""
    m = ink_metrics(family, weight, chars)
    if not m:
        return design, 0.0, 0.0
    top, low, asc, desc, wasc, wdesc = m
    lh = max(design, round(top + low + INK_GAP, 3))
    pad_top = pad_bottom = -INK_SLACK
    for a, dsc in ((asc, desc), (wasc, wdesc)):         # where the baseline sits: hhea on most systems, the Windows metrics on Windows
        half = (lh - a - dsc) / 2
        pad_top = max(pad_top, top - (half + a))
        pad_bottom = max(pad_bottom, (half + a + low) - lh)
    # Browsers round the ascent and descent to whole pixels, which can move a baseline by half a pixel: INK_SLACK covers it.
    return lh, round(max(0.0, pad_top + INK_SLACK), 3), round(max(0.0, pad_bottom + INK_SLACK), 3)


def norm_hex(c):
    c = c.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return "#" + c.upper()


def rgb01(c):
    c = norm_hex(c)
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


def hue_sat_light(c):
    r, g, b = rgb01(c)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, l


def contrast_ratio(fg, bg):
    """WCAG contrast ratio, the same sum postkit uses."""
    def lum(c):
        vals = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb01(c)]
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def default_look(background, others):
    """The two AI-default looks that colour alone can show (frontend-design's calibration list), or None."""
    r, g, b = rgb01(background)
    h, s, l = hue_sat_light(background)
    chroma = max(r, g, b) - min(r, g, b)
    if l >= 0.85 and 20 <= h <= 65 and chroma >= 0.015:
        for a in others:
            ah, as_, al = hue_sat_light(a)
            if (ah <= 30 or ah >= 345) and as_ >= 0.35 and 0.25 <= al <= 0.65:
                return "a cream background with a rust, terracotta or brick-red accent"
    coloured = [a for a in others if hue_sat_light(a)[1] >= 0.25 and 0.20 <= hue_sat_light(a)[2] <= 0.85]
    if l <= 0.12 and len(coloured) == 1:
        _, as_, al = hue_sat_light(coloured[0])
        if as_ >= 0.75 and 0.40 <= al <= 0.70:
            return "a near-black background with one bright accent"
    return None


def check_look(look):
    """(problems, lines): each problem is a plain sentence with its way out; lines describe a look that passed."""
    if not isinstance(look, dict):
        return ["the look must be one JSON object."], []
    words = look.get("student_words")
    if not isinstance(words, str) or not words.strip():
        return ["student_words is empty. Ask the student how it should feel and which colours (or \"pick for me\"), "
                "and write their answer here in their words."], []
    drawn = look.get("drawn_from")
    things = [d.strip() for d in drawn if isinstance(d, str) and len(d.split()) >= 3] if isinstance(drawn, list) else []
    if len(things) < 2:
        return ["drawn_from needs at least 2 real things from the customers' world or the product's world, each named "
                "in 3 words or more (an object, a document or a place they would know at a glance). One-word qualities "
                "(\"modern\", \"clean\") aren't things. A look from nowhere in particular fits every product."], []
    colours = look.get("colours")
    if not isinstance(colours, list) or not 4 <= len(colours) <= 8:
        return ["colours needs 4 to 8 entries, each {\"name\", \"hex\", \"role\"}."], []
    seen = {}
    for c in colours:
        if not isinstance(c, dict) or not isinstance(c.get("name"), str) or not c["name"].strip():
            return ["every colour needs a name in plain words."], []
        if not isinstance(c.get("hex"), str) or not HEX.match(c["hex"].strip()):
            return [f"colour \"{c.get('name')}\" needs a hex value like #1F4D3A."], []
        if c.get("role") not in LOOK_ROLES:
            return [f"colour \"{c['name']}\" needs a role: background, text, accent or support."], []
        key = norm_hex(c["hex"])
        if key in seen:
            return [f"\"{c['name']}\" and \"{seen[key]}\" are the same colour."], []
        seen[key] = c["name"]
    by_role = {r: [norm_hex(c["hex"]) for c in colours if c["role"] == r] for r in LOOK_ROLES}
    if len(by_role["background"]) != 1 or len(by_role["text"]) != 1 or not by_role["accent"]:
        return ["the look needs exactly one background colour, exactly one text colour and at least one accent."], []
    bg, ink = by_role["background"][0], by_role["text"][0]
    common = default_look(bg, by_role["accent"] + by_role["support"])
    problems, lines = [], []
    if common:
        asked = look.get("student_confirmed_default") is True and words.strip().lower() != "pick for me"
        if not asked:
            problems.append(f"this is {common}: the look AI tools produce for any product. Choose colours from "
                            "drawn_from instead. Only if the student asked for these colours in their own words: tell them "
                            "it is a very common AI look, ask if they still want it, and on a yes set "
                            "\"student_confirmed_default\": true.")
        else:
            lines.append(f"NOTE: this is {common}, a very common AI look. Kept because the student asked and confirmed.")
    text_ratio = contrast_ratio(ink, bg)
    if text_ratio < 4.5:
        problems.append(f"the text colour on the background has a contrast of {text_ratio:.1f}; it needs 4.5 to be "
                        "readable. Darken or lighten one of them. If the student asked for these colours, keep them as "
                        "accents and tell the student why.")
    best_accent = max(contrast_ratio(x, bg) for x in by_role["accent"])
    if best_accent < 3:
        problems.append(f"no accent stands out from the background (best contrast {best_accent:.1f}, needs 3), so a "
                        "button in it would be hard to see.")
    kinds = look.get("type")
    families = bundled_fonts()
    if not isinstance(kinds, list) or not 1 <= len(kinds) <= 2:
        problems.append("type needs 1 or 2 typefaces, each {\"family\", \"role\"}.")
        kinds = []
    names = []
    for k in kinds:
        fam = k.get("family") if isinstance(k, dict) else None
        if families and fam not in families:
            problems.append(f"\"{fam}\" isn't one of the bundled typefaces. Pick from: {', '.join(families)}.")
        elif not isinstance(k.get("role"), str) or not k["role"].strip():
            problems.append(f"say what \"{fam}\" is used for (for example \"headlines\").")
        names.append(fam)
    if len(set(names)) != len(names):
        problems.append("the two typefaces are the same one. Use one, or pick two that are clearly different.")
    if not isinstance(look.get("memorable"), str) or not look["memorable"].strip():
        problems.append("memorable is empty. Name the one memorable element, taken from the product's own world.")
    if not problems:
        lines.append(f"LOOK OK. {look.get('name') or 'The look'}: {len(colours)} colours, {' and '.join(names)}.")
        drawn = "Drawn from: " + "; ".join(things)
        lines.append(drawn if re.search(r"[.!?]$", drawn) else drawn + ".")      # one full stop, never two
        lines.append(f"Text on background contrast {text_ratio:.1f} (needs 4.5). Best accent on background "
                     f"{best_accent:.1f} (needs 3).")
    return problems, lines


def page_off_look(look, text):
    """Colours and typefaces a page uses that aren't in the look (hex and rgb/hsl colours, first font-family names)."""
    allowed = {norm_hex(c["hex"]) for c in look.get("colours", [])}
    found = {norm_hex(m) for m in PAGE_HEX.findall(text)}
    for kind, body in PAGE_FUNC.findall(text):
        parts = [x for x in re.split(r"[\s,/]+", body.strip()) if x]
        try:
            if kind.lower().startswith("rgb"):
                r, g, b = (max(0, min(255, round(float(v[:-1]) * 2.55 if v.endswith("%") else float(v)))) for v in parts[:3])
                found.add("#%02X%02X%02X" % (r, g, b))
        except (ValueError, IndexError):
            found.add(f"{kind}({body})")
    variables = dict(PAGE_VAR.findall(text))
    look_fonts = [k["family"].lower() for k in look.get("type", [])]
    fonts = set()
    for value in PAGE_FONT.findall(text):
        first = value.split(",")[0].strip()
        named = re.match(r"var\(\s*(--[\w-]+)", first, re.I)
        if named:
            first = variables.get(named.group(1), "").split(",")[0].strip()
        first = first.strip("\"'").strip()
        if first and not first.lower().startswith("var(") and first.lower() not in ("inherit", "initial", "unset"):
            if not any(first.lower().replace(" ", "").startswith(n) for n in look_fonts):
                fonts.add(first)
    return sorted(found - allowed), sorted(fonts)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"REFUSED: can't read {path}: {e}. Way out: write the look as one JSON object and run this again.")


def cmd_look(a):
    look = load(a.input)
    problems, lines = check_look(look)
    for path in a.page or []:
        with open(path, encoding="utf-8") as f:
            stray, fonts = page_off_look(look, f.read())
        if stray or fonts:
            problems.append(f"{os.path.basename(path)} uses {', '.join(stray + fonts)}, which aren't in the look. Use the "
                            "look's colours and typefaces, or add the colour to the look (8 at most) and run this again.")
    if problems:
        print("REFUSED: the look can't be shown yet.")
        for p in problems:
            print("- " + p)
        print("Way out: fix what is named above in the look file and run this again. Only a look that prints LOOK OK "
              "is shown to the student.")
        sys.exit(1)
    for line in lines:
        print(line)
    if a.page:
        print(f"{len(a.page)} page file(s) use only the look's colours and typefaces.")


def cmd_fonts(a):
    look = load(a.input)
    kinds = look.get("type") if isinstance(look, dict) else None
    names = [k.get("family") for k in kinds if isinstance(k, dict)] if isinstance(kinds, list) else []
    if not names or any(n not in bundled_fonts() for n in names):
        sys.exit(f"REFUSED: the look's typefaces aren't set yet. Way out: run python3 look.py look --in {a.input} first.")
    dest = os.path.join(a.to, "fonts")
    os.makedirs(dest, exist_ok=True)
    copied = 0
    for fam in names:
        for name, _, _ in font_files(fam):
            shutil.copyfile(os.path.join(FONT_DIR, name), os.path.join(dest, name))
            copied += 1
        licence = os.path.join(FONT_DIR, fam + "-OFL.txt")
        if os.path.exists(licence):
            shutil.copyfile(licence, os.path.join(dest, fam + "-OFL.txt"))
    print(f"FONTS OK. {copied} typeface files are in {dest}, with their licence files. Publish that folder with the page.")
    print("Paste these lines at the top of the page's <style>:")
    for fam in names:
        for name, weight, slant in font_files(fam):
            print(f'@font-face {{ font-family: "{fam}"; src: url("fonts/{name}") format("truetype"); '
                  f'font-weight: {weight}; font-style: {slant}; font-display: swap; }}')


def main():
    ap = argparse.ArgumentParser(description="Launch look check")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("look")
    lk.add_argument("--in", dest="input", required=True)
    lk.add_argument("--page", action="append", help="an HTML or CSS file that must use only the look's colours")
    fo = sub.add_parser("fonts")
    fo.add_argument("--in", dest="input", required=True)
    fo.add_argument("--to", required=True, help="the page's folder; the files go in its fonts/ folder")
    a = ap.parse_args()
    {"look": cmd_look, "fonts": cmd_fonts}[a.cmd](a)


if __name__ == "__main__":
    main()
