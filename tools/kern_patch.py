"""Add the kerning pairs Bodoni Moda's 11pt cut lacks for capitals followed by
lower case (W-a, P-a, F-a ...). Those pairs look loose at contents size.

Usage: python3 tools/kern_patch.py src/bodoni-moda-*.woff2   (patches in place;
       running it twice is safe: a patched font is marked and skipped)
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.otlLib.builder import buildPairPosGlyphsSubtable, buildLookup
from fontTools.ttLib.tables import otTables as ot

LOWER = "aceosuimnrpqgdy"
# value in font units (2000 per em); negative pulls the pair together
PAIRS = {
    "W": (-150, "acegmnopqrsuy"), "V": (-150, "acegmnopqrsuy"),
    "Y": (-180, "acegmnopqrsuy"), "T": (-130, "acegmnopqrsuy"),
    "P": (-70, "aceos"), "F": (-60, "aceos"), "K": (-40, "aceo"),
}
MARK = "kern_patch"

def patch(path):
    f = TTFont(path)
    if any(r.toUnicode() == MARK for r in f["name"].names if r.nameID == 256):
        print("already patched:", path); return
    cmap = f.getBestCmap(); upm = f["head"].unitsPerEm
    scale = upm / 2000
    pairs = {}
    for cap, (v, lowers) in PAIRS.items():
        if ord(cap) not in cmap: continue
        for ch in lowers:
            if ord(ch) in cmap:
                vr = ot.ValueRecord(); vr.XAdvance = round(v * scale)
                pairs[(cmap[ord(cap)], cmap[ord(ch)])] = (vr, None)
    gpos = f["GPOS"].table
    sub = buildPairPosGlyphsSubtable(pairs, f.getReverseGlyphMap())
    lookup = buildLookup([sub])
    lookups = gpos.LookupList.Lookup
    lookups.append(lookup)
    new_index = len(lookups) - 1
    gpos.LookupList.LookupCount = len(lookups)
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "kern":
            fr.Feature.LookupListIndex.append(new_index)
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    # mark the font so a second run is a no-op
    f["name"].setName(MARK, 256, 3, 1, 0x409)
    f.save(path); print("patched", path, len(pairs), "pairs")

if __name__ == "__main__":
    for p in sys.argv[1:]: patch(p)
