# =============================================================================
#  Arkansas geology: 1993 vs 1976 difference check
#  Single-cell ArcGIS Pro notebook script.  arcpy only, Basic licence.
#
#  Answers one question: are these two statewide datasets actually different,
#  and if so, where does the difference live -- polygon counts, attribute
#  schema, or the set of geologic units themselves.
#
#  Read-only.  Nothing is modified.  Three reports are written to OUT_DIR.
#
#  Brian Culpepper, CAST, University of Arkansas
# =============================================================================

import os, csv, datetime, arcpy

# ----------------------------------------------------------------- CONFIG ---
GPKG_A      = r"C:\temp\Arkansas_Geology_WGS84.gpkg"   # 1993, verified
GPKG_B      = r"C:\temp\GEOLOGY_AAS_1976.gpkg"         # 1976
LABEL_A     = "SGMC_LABEL"   # set to None to auto-detect
LABEL_B     = None           # unknown -- auto-detect
LAYER_A     = None           # None = pick the polygon layer with most features
LAYER_B     = None
OUT_DIR     = r"C:\temp"
EQUAL_AREA  = 102039         # USA Contiguous Albers Equal Area Conic (USGS)
SQM_PER_SQMI = 2589988.110336
# -----------------------------------------------------------------------------

arcpy.env.overwriteOutput = True
SR_EA = arcpy.SpatialReference(EQUAL_AREA)
STAMP = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
LINES = []


def say(s=""):
    print(s)
    LINES.append(s)


def rule(title):
    say("")
    say("=" * 78)
    say(title)
    say("=" * 78)


# --- discovery ---------------------------------------------------------------

def polygon_layers(gpkg):
    """Every polygon feature class in a GeoPackage, with its feature count."""
    prev = arcpy.env.workspace
    arcpy.env.workspace = gpkg
    found = []
    try:
        for fc in (arcpy.ListFeatureClasses() or []):
            try:
                d = arcpy.Describe(fc)
                if d.shapeType == "Polygon":
                    n = int(arcpy.management.GetCount(fc)[0])
                    found.append((fc, n))
            except Exception:
                pass
    finally:
        arcpy.env.workspace = prev
    return sorted(found, key=lambda t: -t[1])


def inventory(gpkg, tag):
    """Print every layer and table in the GeoPackage."""
    prev = arcpy.env.workspace
    arcpy.env.workspace = gpkg
    say("")
    say("%s  %s" % (tag, gpkg))
    if not os.path.exists(gpkg):
        say("   !! FILE NOT FOUND")
        arcpy.env.workspace = prev
        return
    say("   size: %.1f MB" % (os.path.getsize(gpkg) / 1048576.0))
    try:
        fcs = arcpy.ListFeatureClasses() or []
        tbls = arcpy.ListTables() or []
        if not fcs:
            say("   (no feature classes found)")
        for fc in fcs:
            d = arcpy.Describe(fc)
            n = int(arcpy.management.GetCount(fc)[0])
            sr = d.spatialReference
            say("   layer  %-28s %-9s %7d features   %s (%s)"
                % (fc, d.shapeType, n, sr.name, sr.factoryCode))
        for t in tbls:
            n = int(arcpy.management.GetCount(t)[0])
            say("   table  %-28s %-9s %7d rows" % (t, "", n))
    finally:
        arcpy.env.workspace = prev


def field_list(gpkg, layer):
    prev = arcpy.env.workspace
    arcpy.env.workspace = gpkg
    try:
        out = []
        for f in arcpy.ListFields(layer):
            if f.type in ("Geometry", "OID", "Blob", "Raster"):
                continue
            out.append((f.name, f.type, f.length))
        return out
    finally:
        arcpy.env.workspace = prev


CANDIDATES = ["SGMC_LABEL", "ORIG_LABEL", "UNIT_LINK", "MAP_UNIT", "MAPUNIT",
              "GEOL_UNIT", "ROCKUNIT", "ROCK_UNIT", "FORMATION", "UNIT",
              "SYMBOL", "LABEL", "PTYPE", "GEOL", "CODE", "LITH", "NAME"]


def pick_label(gpkg, layer, override):
    """Choose the field that carries the geologic unit symbol or name."""
    names = [n for n, t, L in field_list(gpkg, layer)]
    if override and override in names:
        return override, "set in CONFIG"
    upper = {n.upper(): n for n in names}
    for c in CANDIDATES:
        if c in upper:
            return upper[c], "matched candidate '%s'" % c
    # fall back: the text field with the most plausible unit cardinality
    best, best_n = None, -1
    for n, t, L in field_list(gpkg, layer):
        if t != "String":
            continue
        vals = set()
        with arcpy.da.SearchCursor(gpkg + os.sep + layer, [n]) as cur:
            for (v,) in cur:
                if v not in (None, ""):
                    vals.add(v)
                if len(vals) > 400:
                    break
        if 2 <= len(vals) <= 400 and len(vals) > best_n:
            best, best_n = n, len(vals)
    if best:
        return best, "guessed: %d distinct values" % best_n
    return None, "no suitable field found"


def norm(code):
    """Strip the SGMC ';n' province suffix, trim, fold case.

    1993 SGMC_LABEL values look like 'Qt;0'.  A 1976 coverage will not carry
    that suffix, and case conventions drift between vintages ('PZi' / 'Pzi').
    Comparing raw strings would report zero units in common when the two files
    in fact describe the same units.
    """
    s = "" if code is None else str(code)
    return s.split(";")[0].strip().upper()


def unit_stats(gpkg, layer, field):
    """Polygon count and equal-area sq mi per unit, raw and normalized."""
    counts, areas = {}, {}
    ncounts, nareas, nseen = {}, {}, {}
    path = gpkg + os.sep + layer
    with arcpy.da.SearchCursor(path, [field, "SHAPE@AREA"],
                               spatial_reference=SR_EA) as cur:
        for val, a in cur:
            k = "" if val is None else str(val).strip()
            sqmi = (a or 0.0) / SQM_PER_SQMI
            counts[k] = counts.get(k, 0) + 1
            areas[k] = areas.get(k, 0.0) + sqmi
            nk = norm(k)
            ncounts[nk] = ncounts.get(nk, 0) + 1
            nareas[nk] = nareas.get(nk, 0.0) + sqmi
            nseen.setdefault(nk, set()).add(k)
    return counts, areas, ncounts, nareas, nseen


# --- run ---------------------------------------------------------------------

rule("ARKANSAS GEOLOGY  --  1993 vs 1976 difference check")
say("run: %s" % STAMP)
say("areas computed in ESRI:%d, equal area, so projection differences between"
    % EQUAL_AREA)
say("the two files do not affect the comparison")

rule("1.  FILE INVENTORY")
inventory(GPKG_A, "[1993]")
inventory(GPKG_B, "[1976]")

missing = [p for p in (GPKG_A, GPKG_B) if not os.path.exists(p)]
if missing:
    say("")
    say("STOPPING -- file(s) not found: %s" % ", ".join(missing))
    raise SystemExit

if LAYER_A is None:
    la = polygon_layers(GPKG_A)
    LAYER_A = la[0][0] if la else None
if LAYER_B is None:
    lb = polygon_layers(GPKG_B)
    LAYER_B = lb[0][0] if lb else None

if not LAYER_A or not LAYER_B:
    say("")
    say("STOPPING -- no polygon layer found in one of the files.")
    say("Set LAYER_A / LAYER_B in CONFIG from the inventory above.")
    raise SystemExit

say("")
say("comparing polygon layers:")
say("   1993 -> %s" % LAYER_A)
say("   1976 -> %s" % LAYER_B)

n_a = int(arcpy.management.GetCount(GPKG_A + os.sep + LAYER_A)[0])
n_b = int(arcpy.management.GetCount(GPKG_B + os.sep + LAYER_B)[0])

rule("2.  POLYGON COUNTS")
say("   1993 : %7d polygons" % n_a)
say("   1976 : %7d polygons" % n_b)
say("   diff : %+7d  (%s)" % (n_b - n_a,
    "identical" if n_a == n_b else "DIFFERENT"))

rule("3.  ATTRIBUTE SCHEMA")
fa = field_list(GPKG_A, LAYER_A)
fb = field_list(GPKG_B, LAYER_B)
da = {n.upper(): (n, t, L) for n, t, L in fa}
db = {n.upper(): (n, t, L) for n, t, L in fb}
both = sorted(set(da) & set(db))
only_a = sorted(set(da) - set(db))
only_b = sorted(set(db) - set(da))

say("   1993 has %d attribute fields, 1976 has %d" % (len(fa), len(fb)))
say("")
say("   in BOTH (%d):" % len(both))
for k in both:
    ta, tb = da[k][1], db[k][1]
    flag = "" if ta == tb else "   <- type differs (%s vs %s)" % (ta, tb)
    say("      %-24s %s%s" % (da[k][0], ta, flag))
say("")
say("   only in 1993 (%d):" % len(only_a))
for k in only_a:
    say("      %-24s %s" % (da[k][0], da[k][1]))
say("")
say("   only in 1976 (%d):" % len(only_b))
for k in only_b:
    say("      %-24s %s" % (db[k][0], db[k][1]))

rule("4.  UNIT FIELD DETECTION")
LABEL_A, why_a = pick_label(GPKG_A, LAYER_A, LABEL_A)
LABEL_B, why_b = pick_label(GPKG_B, LAYER_B, LABEL_B)
say("   1993 -> %s   (%s)" % (LABEL_A, why_a))
say("   1976 -> %s   (%s)" % (LABEL_B, why_b))
if not LABEL_A or not LABEL_B:
    say("")
    say("STOPPING -- set LABEL_A / LABEL_B in CONFIG from the schema above.")
    raise SystemExit

rule("5.  MAP UNITS AND AREA")
ca, aa, nca, naa, nsa = unit_stats(GPKG_A, LAYER_A, LABEL_A)
cb, ab, ncb, nab, nsb = unit_stats(GPKG_B, LAYER_B, LABEL_B)
tot_a, tot_b = sum(aa.values()), sum(ab.values())

say("   1993 : %3d distinct codes, %10.1f sq mi total" % (len(ca), tot_a))
say("   1976 : %3d distinct codes, %10.1f sq mi total" % (len(cb), tot_b))
say("   total area difference: %+.1f sq mi (%+.2f%%)"
    % (tot_b - tot_a, 100.0 * (tot_b - tot_a) / tot_a if tot_a else 0))

raw_shared = set(ca) & set(cb)
say("")
say("   raw string match      : %d codes in both" % len(raw_shared))

ka, kb = set(nca), set(ncb)
shared = sorted(ka & kb)
say("   normalized match      : %d codes in both"
    % len(shared))
say("   (normalized = ';n' province suffix dropped, trimmed, case folded)")
if len(shared) > len(raw_shared):
    say("   -> %d unit(s) match only after normalizing. The two vintages use"
        % (len(shared) - len(raw_shared)))
    say("      different label conventions; do not join these on the raw string.")

say("")
say("   units in both        : %d" % len(shared))
say("   units only in 1993   : %d" % len(ka - kb))
say("   units only in 1976   : %d" % len(kb - ka))

if shared:
    say("")
    say("   %-14s %8s %11s %8s %11s %11s"
        % ("unit", "n_1993", "sqmi_1993", "n_1976", "sqmi_1976", "delta"))
    for k in shared:
        say("   %-14s %8d %11.1f %8d %11.1f %11.1f"
            % (k[:14], nca[k], naa[k], ncb[k], nab[k], nab[k] - naa[k]))

for tag, miss, cnt, ar, seen in (
        ("only in 1993", sorted(ka - kb), nca, naa, nsa),
        ("only in 1976", sorted(kb - ka), ncb, nab, nsb)):
    if miss:
        say("")
        say("   %s (%d):" % (tag, len(miss)))
        for k in miss:
            raws = ", ".join(sorted(seen[k]))
            say("      %-14s %6d polys %11.1f sq mi   as written: %s"
                % (k[:14], cnt[k], ar[k], raws))

rule("6.  VERDICT")
diffs = []
if n_a != n_b:
    diffs.append("polygon counts differ (%d vs %d)" % (n_a, n_b))
if only_a or only_b:
    diffs.append("attribute schemas differ (%d fields unique to 1993, "
                 "%d to 1976)" % (len(only_a), len(only_b)))
if len(nca) != len(ncb):
    diffs.append("unit counts differ (%d vs %d, normalized)"
                 % (len(nca), len(ncb)))
if (ka - kb) or (kb - ka):
    diffs.append("unit sets differ (%d only in 1993, %d only in 1976, "
                 "normalized)" % (len(ka - kb), len(kb - ka)))
if len(raw_shared) < len(ka & kb):
    diffs.append("label conventions differ -- %d unit(s) match only after "
                 "normalizing" % (len(ka & kb) - len(raw_shared)))
if tot_a and abs(tot_b - tot_a) / tot_a > 0.001:
    diffs.append("total mapped area differs by %.1f sq mi" % (tot_b - tot_a))

if diffs:
    say("   THESE ARE DIFFERENT DATASETS.")
    for d in diffs:
        say("     - %s" % d)
else:
    say("   No differences found in counts, schema, unit codes or total area.")
    say("   That does not prove the geometry is identical, only that these")
    say("   measures agree.")

# --- write reports -----------------------------------------------------------

rpt = os.path.join(OUT_DIR, "geology_1993_vs_1976_report.txt")
with open(rpt, "w") as fh:
    fh.write("\n".join(LINES) + "\n")

csv_u = os.path.join(OUT_DIR, "geology_1993_vs_1976_units.csv")
with open(csv_u, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["unit_normalized", "as_written_1993", "as_written_1976",
                "in_1993", "in_1976", "n_1993", "n_1976",
                "sqmi_1993", "sqmi_1976", "sqmi_delta"])
    for k in sorted(ka | kb):
        w.writerow([k,
                    "|".join(sorted(nsa.get(k, []))),
                    "|".join(sorted(nsb.get(k, []))),
                    int(k in nca), int(k in ncb),
                    nca.get(k, 0), ncb.get(k, 0),
                    round(naa.get(k, 0.0), 4), round(nab.get(k, 0.0), 4),
                    round(nab.get(k, 0.0) - naa.get(k, 0.0), 4)])

csv_s = os.path.join(OUT_DIR, "geology_1993_vs_1976_schema.csv")
with open(csv_s, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["field", "in_1993", "type_1993", "in_1976", "type_1976"])
    for k in sorted(set(da) | set(db)):
        w.writerow([da.get(k, db.get(k))[0],
                    int(k in da), da.get(k, ("", "", ""))[1],
                    int(k in db), db.get(k, ("", "", ""))[1]])

print("")
print("written:")
for p in (rpt, csv_u, csv_s):
    print("   " + p)
