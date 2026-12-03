#!/usr/bin/env python3
"""
Build the self-hosted CJK webfont used for Chinese text in posts.

Why this exists
---------------
The body font is IBM Plex Mono, which has no CJK glyphs, so Chinese falls through
to whatever face the reader's machine offers. That used to land on a Song (serif)
face -- high stroke contrast, clashing with the monospaced sans Latin beside it.
This script vendors Noto Sans SC (SIL OFL 1.1), a Hei/sans whose even stroke
weight matches Plex Mono, and sizes it to match Plex Mono's metrics.

Why a content-derived subset
----------------------------
Noto Sans SC covers 20,976 Han characters (17.7 MB). Google Fonts' own
unicode-range slices are partitioned by character frequency, which only pays off
for pages dense in common characters. This blog's Chinese is sparse and inline, so
its characters scatter across many slices: the posts' 37 distinct characters pulled
11 slices per weight -- 1.27 MB to render 37 glyphs. Subsetting to the characters
actually written brings that to a few tens of KB.

The trade-off is that the subset must be rebuilt when new Chinese is written, so
`npm run build` and `npm run server` both invoke this first. If it ever does go
stale, the "CJK Sans" fallback in font.styl catches the missing characters with a
system Hei -- still a sans, still size-adjusted -- so the failure mode is a slight
style shift, never tofu.

Usage:  python3 tools/build-cjk-font.py [--force]
Writes: themes/Chic/source/fonts/noto-sans-sc/NotoSansSC-{400,600}-subset.woff2
        themes/Chic/source/css/_cjk-noto.styl   (generated; do not hand-edit)

Requires: pip install fonttools brotli
"""
import re
import sys
import shutil
import pathlib
import urllib.request

HAVE_DEPS = True
try:
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools.subset import Subsetter, Options
    import brotli  # noqa: F401  (needed by fontTools for woff2 output)
except ImportError as _e:
    HAVE_DEPS = False
    MISSING = _e.name

REPO = pathlib.Path(__file__).resolve().parent.parent
SRC = REPO / "themes" / "Chic" / "source"
FONT_DIR = SRC / "fonts" / "noto-sans-sc"
STYL = SRC / "css" / "_cjk-noto.styl"
CACHE = REPO / ".cache" / "NotoSansSC-var.ttf"

UPSTREAM = "https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf"
LICENSE_URL = "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE"

# 400 for body text, 600 to pair with IBM Plex Mono SemiBold (the theme's "bold").
WEIGHTS = (400, 600)

# METRICS -- measured, not guessed. Han ink height in Noto Sans SC is 0.893em
# (averaged over dense glyphs such as 中/的; a stroke-sparse glyph like 一 is only
# 0.033em tall and is not representative) against IBM Plex Mono's 0.698em cap
# height. 88% puts the Han body at ~1.12x Plex Mono's caps, the usual ratio for
# mixed CN/EN running text. The ascent/descent overrides pin the CJK inline box to
# Plex Mono's own 1.025/0.275 so a Chinese character mid-sentence cannot shift the
# line box. Re-measure these if the Latin font ever changes.
SIZE_ADJUST = "88%"
ASCENT, DESCENT = "102.5%", "27.5%"

# Always included regardless of content, so punctuation stays consistent even for
# text written after the last rebuild. These blocks are only a few hundred glyphs.
ALWAYS = [
    (0x3000, 0x303F),   # CJK symbols and punctuation  、。《》「」
    (0xFF01, 0xFF60),   # fullwidth forms              ，！？（）
    (0xFE10, 0xFE19),   # vertical punctuation forms
    (0x2018, 0x201F),   # curly quotes used in Chinese text
    (0x2026, 0x2026),   # ellipsis
    (0x00B7, 0x00B7),   # middle dot
]

# Codepoints to harvest from prose. Anything outside these is Latin's job.
HARVEST = [
    (0x2E80, 0x2EFF), (0x3000, 0x303F), (0x3040, 0x30FF), (0x3100, 0x312F),
    (0x31C0, 0x31EF), (0x3200, 0x32FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF), (0xFE10, 0xFE4F), (0xFF00, 0xFFEF), (0x20000, 0x2FA1F),
]

# unicode-range on the @font-face, so Latin text can never be pulled from this
# face even if IBM Plex Mono fails to load.
CSS_RANGE = ("U+00B7, U+2018-201F, U+2026, U+2E80-2EFF, U+3000-303F, U+3040-30FF, "
             "U+3100-312F, U+31C0-31EF, U+3200-32FF, U+3400-4DBF, U+4E00-9FFF, "
             "U+F900-FAFF, U+FE10-FE4F, U+FF00-FFEF, U+20000-2FA1F")


def in_ranges(cp, ranges):
    return any(a <= cp <= z for a, z in ranges)


def harvest():
    """Collect every CJK codepoint written anywhere in the site's own content."""
    cps, files = set(), 0
    roots = [REPO / "source", SRC / ".." / "languages"]
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in (".md", ".markdown", ".yml", ".ejs", ".html"):
                continue
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            found = {ord(c) for c in text if in_ranges(ord(c), HARVEST)}
            if found:
                files += 1
                cps |= found
    for a, z in ALWAYS:
        cps.update(range(a, z + 1))
    return cps, files


def fetch_upstream():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    if not CACHE.exists():
        print(f"downloading Noto Sans SC variable font -> {CACHE.relative_to(REPO)}")
        req = urllib.request.Request(UPSTREAM, headers={"User-Agent": "Mozilla/5.0"})
        CACHE.write_bytes(urllib.request.urlopen(req, timeout=180).read())
    return CACHE


def build_weight(src_ttf, weight, cps):
    font = instancer.instantiateVariableFont(TTFont(src_ttf), {"wght": weight})
    opts = Options()
    opts.flavor = "woff2"
    opts.desubroutinize = True
    opts.drop_tables += ["DSIG"]
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.notdef_outline = True
    sub = Subsetter(options=opts)
    sub.populate(unicodes=cps)
    sub.subset(font)
    out = FONT_DIR / f"NotoSansSC-{weight}-subset.woff2"
    font.flavor = "woff2"
    font.save(out)
    font.close()
    return out


def write_styl(built, cps, files):
    faces = []
    for weight, path in built:
        faces.append(
            "@font-face {\n"
            '    font-family: "Noto Sans SC";\n'
            "    font-style: normal;\n"
            f"    font-weight: {weight};\n"
            "    font-display: swap;\n"
            f'    src: url("../fonts/noto-sans-sc/{path.name}") format("woff2");\n'
            f"    size-adjust: {SIZE_ADJUST};\n"
            f"    ascent-override: {ASCENT};\n"
            f"    descent-override: {DESCENT};\n"
            "    line-gap-override: 0%;\n"
            f"    unicode-range: {CSS_RANGE};\n"
            "}"
        )
    header = f"""\
// ============================================================
// Noto Sans SC - self-hosted. GENERATED FILE, DO NOT HAND-EDIT
// ============================================================
// Noto Sans SC (SIL Open Font License 1.1), subset to the {len(cps)} CJK codepoints
// this site actually uses ({files} content files scanned) plus the CJK punctuation
// blocks. Self-hosted rather than linked from fonts.googleapis.com, which is
// unreachable from mainland China -- where readers of the Chinese text are.
//
// size-adjust {SIZE_ADJUST}: Han ink height here is 0.893em (dense glyphs) against IBM
// Plex Mono's 0.698em cap height, so {SIZE_ADJUST} puts the Han body at ~1.12x Plex Mono's
// caps -- the usual ratio for mixed CN/EN running text. The ascent/descent overrides
// pin the inline box to Plex Mono's own {ASCENT}/{DESCENT}, so a Chinese character
// mid-sentence cannot shift the line box.
//
// Rebuilt automatically by `npm run build` / `npm run server`.
// Manually: python3 tools/build-cjk-font.py
"""
    STYL.write_text(header + "\n" + "\n".join(faces) + "\n", encoding="utf-8")


def main():
    force = "--force" in sys.argv
    already_built = (STYL.exists()
                     and all((FONT_DIR / f"NotoSansSC-{w}-subset.woff2").exists()
                             for w in WEIGHTS))
    if not HAVE_DEPS:
        # Don't break `npm run build` over a missing optional build dep. If the
        # subset already exists the site renders fine; it just won't pick up CJK
        # characters added since the last rebuild (font.styl's system-Hei fallback
        # covers those). With nothing built at all, this is fatal.
        msg = (f"WARNING: cannot rebuild the CJK subset -- missing '{MISSING}'.\n"
               f"         Install it with: pip3 install fonttools brotli")
        if already_built:
            print(msg + "\n         Using the existing subset; new Chinese "
                        "characters may fall back to a system font.")
            return
        sys.exit(msg + "\n         No subset exists yet, so this is required.")

    cps, files = harvest()
    FONT_DIR.mkdir(parents=True, exist_ok=True)

    stamp = FONT_DIR / ".subset-stamp"
    key = f"{sorted(cps)}"
    if not force and stamp.exists() and stamp.read_text() == key \
            and all((FONT_DIR / f"NotoSansSC-{w}-subset.woff2").exists() for w in WEIGHTS):
        print(f"CJK subset up to date ({len(cps)} codepoints)")
        return

    src = fetch_upstream()
    built, total = [], 0
    for w in WEIGHTS:
        out = build_weight(src, w, cps)
        built.append((w, out))
        total += out.stat().st_size
        print(f"  {out.name}  {out.stat().st_size / 1024:.0f} KB")

    lic = FONT_DIR / "LICENSE.txt"
    if not lic.exists():
        try:
            lic.write_bytes(urllib.request.urlopen(LICENSE_URL, timeout=30).read())
        except OSError:
            print("  warning: could not fetch OFL license text")

    write_styl(built, cps, files)
    stamp.write_text(key)
    print(f"{len(cps)} codepoints, {total / 1024:.0f} KB total -> "
          f"{FONT_DIR.relative_to(REPO)}  +  {STYL.relative_to(REPO)}")


if __name__ == "__main__":
    main()
