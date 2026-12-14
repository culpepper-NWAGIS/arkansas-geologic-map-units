# =====================================================================
# Arkansas geologic nomenclature review - single-cell version
# Paste this whole block into ONE ArcGIS Pro notebook cell and run it.
#
# Source : USGS Open-File Report 2005-1351 (Arkansas), compiled from
#          Haley and others, 1993, Geologic Map of Arkansas, 1:500,000
# Output : a NEW GeoPackage + an audit CSV in WORK_DIR.
#          The input GeoPackage is never modified.
#
# BEFORE RUNNING: remove the input and output layers from your map.
# A layer open in the Contents pane holds a schema lock and will make
# AddField / Delete fail (error 000464 or 000601).
#
# Flags concern strings published by USGS and are recorded as
# observations for review. Source attributes are copied through
# unaltered.
# =====================================================================

import os
import csv
import json
import datetime

import arcpy

# ------------------------------ CONFIG -------------------------------
WORK_DIR     = r"C:\temp"
IN_GPKG      = "Arkansas_Geology_WGS84.gpkg"   # file name inside WORK_DIR
IN_LAYER     = "ar_geology_polygons"           # "" = auto-detect first polygon layer
OUT_GPKG     = "Arkansas_Geology_reviewed.gpkg"
AUDIT_CSV    = "AR_geology_nomenclature_audit.csv"

LABEL_FIELD  = "SGMC_LABEL"   # falls back to ORIG_LABEL if absent
CHECK_ONLINE = False          # True = also query the Macrostrat API
HTTP_TIMEOUT = 20             # seconds per request
OVERWRITE    = True
# ====================================================================


# --- Nomenclature table ---------------------------------------------------
# Key: ORIG_LABEL as it appears in the coverage. Pennsylvanian symbols use the
# "&" prefix in ORIG_LABEL and "PA" in SGMC_LABEL; both are handled below.
#
# published : verbatim Enumerated_Domain_Value_Definition, OFR 2005-1351
#             Arkansas FGDC metadata (metadata date 2004-10-29)
# reviewed  : name used in UNIT_NAME
# note      : populated only where review found something worth recording

UNITS = {
    "Qcm":  ("Alluvium", "Alluvium", ""),
    "Qso":  ("Alluvial deposits", "Alluvial deposits", ""),
    "Qt":   ("Terrace deposits", "Terrace deposits", ""),
    "Qds":  ("Dune Sand", "Dune sand",
             'SYMBOL MISMATCH: FGDC Enumerated_Domain lists "Qd"; coverage carries "Qds".'),
    "Qss":  ("Silt and sand", "Silt and sand", ""),
    "Ql":   ("Loess", "Loess", ""),
    "Qsg":  ("Sand and gravel", "Sand and gravel", ""),
    "Qal":  ("Alluvium", "Alluvium", ""),
    "Qat":  ("Alluvium and terrace deposits", "Alluvium and terrace deposits", ""),
    "Tg":   ("Gravel", "Gravel", ""),
    "Tj":   ("Jackson Group", "Jackson Group", ""),
    "Tc":   ("Claiborne Group", "Claiborne Group", ""),
    "Tw":   ("Wilcox Group", "Wilcox Group", ""),
    "Tm":   ("Midway Group", "Midway Group", ""),
    "Ksc":  ("Sand and clay", "Sand and clay", ""),
    "Kr":   ("Cretaceous rocks", "Cretaceous rocks", ""),
    "Kad":  ("Arkadelphia Marl", "Arkadelphia Marl", ""),
    "Kn":   ("Nacatoch Sand", "Nacatoch Sand", ""),
    "Ks":   ("Saratoga Chalk", "Saratoga Chalk", ""),
    "Km":   ("Marlbrook Marl", "Marlbrook Marl", ""),
    "Ka":   ("Annona Chalk", "Annona Chalk", ""),
    "Ko":   ("Ozan Fm", "Ozan Formation", ""),
    "Kb":   ("Brownstown Marl", "Brownstown Marl", ""),
    "Kto":  ("Tokio Fm", "Tokio Formation", ""),
    "Kw":   ("Woodbine Fm", "Woodbine Formation", ""),
    "Kkg":  ("Kiamichi Fm and Goodland Ls", "Kiamichi Formation and Goodland Limestone",
             'SYMBOL MISMATCH: FGDC Enumerated_Domain lists "Klg"; coverage carries "Kkg".'),
    "Kt":   ("Trinity Group", "Trinity Group", ""),
    "Kde":  ("De Queen Ls", "De Queen Limestone",
             'SYMBOL MISMATCH: FGDC Enumerated_Domain lists "Kls"; coverage carries "Kde".'),
    "Kdi":  ("Dierks Ls", "Dierks Limestone", ""),
    "Ki":   ("Igneous rocks", "Igneous rocks", ""),
    "Pzi":  ("Olistoliths of Metagabbro and Soapstone-Serpentine",
             "Olistoliths of metagabbro and soapstone-serpentine", ""),
    "&a":   ("Atoka Fm, undivided", "Atoka Formation, undivided", ""),
    "&bh":  ("Bloyd Sh and Prairie Grove Mbr of Hale Fm",
             "Bloyd Shale and Prairie Grove Member of Hale Formation", ""),
    "&hc":  ("Cane Hill Mbr of Hale Fm", "Cane Hill Member of Hale Formation", ""),
    "&by":  ("Boggy Fm", "Boggy Formation", ""),
    "&sv":  ("Savanna Fm", "Savanna Formation", ""),
    "&ma":  ("McAlester Fm", "McAlester Formation", ""),
    "&hs":  ("Hartshorne Ss", "Hartshorne Sandstone", ""),
    "&au":  ("Atoka Fm, upper part", "Atoka Formation, upper part", ""),
    "&am":  ("Atoka Fm, middle part", "Atoka Formation, middle part", ""),
    "&al":  ("Atoka Fm, lower part", "Atoka Formation, lower part", ""),
    "&jv":  ("Johns Valley Sh", "Johns Valley Shale", ""),
    "&j":   ("Jackfork Ss", "Jackfork Sandstone", ""),
    "Mpfb": ("Pitkin Ls, Fayetteville Sh, and Batesville Ss",
             "Pitkin Limestone, Fayetteville Shale and Batesville Sandstone", ""),
    "Mr":   ("Ruddell Sh", "Ruddell Shale", ""),
    "Mm":   ("Moorefield Fm", "Moorefield Formation", ""),
    "Mb":   ("Boone Fm", "Boone Formation", ""),
    "Ms":   ("Stanley Sh", "Stanley Shale", ""),
    "MDa":  ("Arkansas Novaculite", "Arkansas Novaculite", ""),
    "MDcp": ("Chattanooga Sh, Clifty Ls, and Penters Chert",
             "Chattanooga Shale, Clifty Limestone and Penters Chert", ""),
    "Slsb": ("Lafferty, St. Clair, and Brassfield Lms",
             "Lafferty, St. Clair and Brassfield Limestones", ""),
    "Smb":  ("Missouri Mountain Sh and Blaylock Ss",
             "Missouri Mountain Shale and Blaylock Sandstone",
             'NO CHANGE. OFR 2005-1351 is correct. Flagged because current USGS SGMC '
             'unit ARSmb;0 reads "Baylock Sandstone" - a name-based join to SGMC will miss.'),
    "Ocj":  ("Carson Sh, Fernvale Ls, Kimmswick Ls, and Joachim Dm",
             "Cason Shale, Fernvale Limestone, Kimmswick Limestone, "
             "Plattin Limestone and Joachim Dolomite",
             'CORRECTED: OFR reads "Carson Sh"; Cason Shale per USGS SGMC AROcj;0 and '
             'Arkansas Geological Survey. Plattin Limestone added - present in SGMC '
             'AROcj;0, absent from the 2005 coding scheme.'),
    "Ose":  ("St. Peter Ss and Everton Fm", "St. Peter Sandstone and Everton Formation", ""),
    "Op":   ("Powell Dolomite", "Powell Dolomite", ""),
    "Ocjc": ("Cotter and Jefferson City Dm", "Cotter and Jefferson City Dolomites", ""),
    "Opb":  ("Polk Creek Sh and Bigfoot Chert", "Polk Creek Shale and Bigfork Chert",
             'CORRECTED: OFR reads "Bigfoot Chert"; Bigfork Chert per Arkansas Geological '
             'Survey. CAUTION: USGS SGMC AROpb;0 fixes Bigfork but reads "Pole Creek Shale"; '
             'Polk Creek is correct. Each USGS release carries a different error.'),
    "Ow":   ("Womble Sh", "Womble Shale", ""),
    "Ob":   ("Blakely Ss", "Blakely Sandstone", ""),
    "Om":   ("Mazarn Sh", "Mazarn Shale", ""),
    "Ocm":  ("Crystal Mountain Ss", "Crystal Mountain Sandstone", ""),
    "Oc":   ("Collier Sh", "Collier Shale", ""),
    "H2O":  ("Water", "Water", ""),
}

# SGMC_LABEL renders Pennsylvanian "&x" as "PAx"; map both forms to one key.
ALIASES = {}
for _k in list(UNITS):
    if _k.startswith("&"):
        ALIASES["PA" + _k[1:]] = _k
ALIASES["water"] = "H2O"          # SGMC_LABEL uses "water;0" where ORIG_LABEL is "H2O"

# Case differs between the two label fields for at least one unit: ORIG_LABEL
# "Pzi" is rendered "PZi" in SGMC_LABEL. Keep a case-folded index as a fallback.
_CI = {}
for _k in list(UNITS):
    _CI[_k.lower()] = _k
for _a, _t in list(ALIASES.items()):
    _CI[_a.lower()] = _t

MACROSTRAT_URL = "https://macrostrat.org/api/v2/defs/strat_names?strat_name_like={}"


# --- helpers --------------------------------------------------------------

def log(msg):
    print(msg)
    try:
        arcpy.AddMessage(msg)
    except Exception:
        pass


def bare(label):
    """'Ocj;0' -> 'Ocj'   '&a' -> '&a'"""
    return (label or "").split(";")[0].strip()


def lookup(label):
    """Resolve a SGMC_LABEL or ORIG_LABEL to its UNITS entry."""
    k = bare(label)
    if k in UNITS:
        return k, UNITS[k]
    if k in ALIASES:
        a = ALIASES[k]
        return a, UNITS[a]
    a = _CI.get(k.lower())            # case-insensitive fallback (PZi vs Pzi)
    if a:
        return a, UNITS[a]
    return None, None


def find_layer(gpkg_path, wanted):
    """Return the full arcpy path to the polygon layer inside the GeoPackage."""
    old = arcpy.env.workspace
    try:
        arcpy.env.workspace = gpkg_path
        names = list(arcpy.ListFeatureClasses() or [])
    finally:
        arcpy.env.workspace = old

    if not names:
        raise RuntimeError("No feature classes found in {}".format(gpkg_path))
    log("  layers present: {}".format(", ".join(names)))

    if wanted:
        for n in names:
            # GeoPackage layers are listed as "main.layername"
            if n == wanted or n.split(".")[-1] == wanted:
                return os.path.join(gpkg_path, n)
        raise RuntimeError('Layer "{}" not found. Set IN_LAYER to one of the '
                           'names listed above.'.format(wanted))

    for n in names:
        if arcpy.Describe(os.path.join(gpkg_path, n)).shapeType == "Polygon":
            log("  auto-selected polygon layer: {}".format(n))
            return os.path.join(gpkg_path, n)
    raise RuntimeError("No polygon layer found in {}".format(gpkg_path))


def add_text_field(fc, name, length, alias):
    if name not in [f.name for f in arcpy.ListFields(fc)]:
        arcpy.management.AddField(fc, name, "TEXT", field_length=length,
                                  field_alias=alias)


def macrostrat_check(name):
    """Query Macrostrat for a unit name. Returns a short status string."""
    import urllib.request
    import urllib.parse
    probe = name.split(",")[0].split(" and ")[0]
    for suffix in (" Shale", " Limestone", " Sandstone", " Formation",
                   " Chert", " Dolomite", " Group", " Marl", " Chalk",
                   " Novaculite", " Sand"):
        if probe.endswith(suffix):
            probe = probe[: -len(suffix)]
            break
    probe = probe.strip()
    if not probe or probe.lower() in ("water", "alluvium", "loess", "gravel"):
        return "skipped"
    try:
        url = MACROSTRAT_URL.format(urllib.parse.quote(probe))
        with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
        hits = data.get("success", {}).get("data", [])
        if not hits:
            return "no match for '{}'".format(probe)
        names = sorted({h.get("strat_name", "") for h in hits[:8] if h.get("strat_name")})
        return "match: " + "; ".join(names[:4])
    except Exception as exc:
        return "lookup failed ({})".format(type(exc).__name__)


# --- main -----------------------------------------------------------------

def main():
    started = datetime.datetime.now()
    arcpy.env.overwriteOutput = OVERWRITE

    in_gpkg  = os.path.join(WORK_DIR, IN_GPKG)
    out_gpkg = os.path.join(WORK_DIR, OUT_GPKG)
    audit    = os.path.join(WORK_DIR, AUDIT_CSV)

    if not os.path.exists(in_gpkg):
        raise RuntimeError("Input GeoPackage not found: {}".format(in_gpkg))

    log("=" * 68)
    log("Arkansas geologic nomenclature review")
    log("  input : {}".format(in_gpkg))
    src = find_layer(in_gpkg, IN_LAYER)
    log("  source layer: {}".format(src))

    # --- copy to a new GeoPackage; the input is never touched -------------
    if arcpy.Exists(out_gpkg):
        if not OVERWRITE:
            raise RuntimeError("Output already exists: {}".format(out_gpkg))
        arcpy.management.Delete(out_gpkg)
    arcpy.management.CreateSQLiteDatabase(out_gpkg, "GEOPACKAGE")

    out_name = os.path.basename(src).split(".")[-1] + "_reviewed"
    dst = os.path.join(out_gpkg, "main." + out_name)
    arcpy.conversion.FeatureClassToFeatureClass(src, out_gpkg, out_name)
    log("  output: {}".format(dst))

    # --- which field holds the label? -------------------------------------
    present = [f.name for f in arcpy.ListFields(dst)]
    label_f = LABEL_FIELD if LABEL_FIELD in present else None
    if label_f is None:
        for cand in ("SGMC_LABEL", "ORIG_LABEL", "sgmc_label", "orig_label"):
            if cand in present:
                label_f = cand
                break
    if label_f is None:
        raise RuntimeError("No label field found. Fields present: {}".format(present))
    log("  label field: {}".format(label_f))

    # --- add the review fields --------------------------------------------
    add_text_field(dst, "UNIT_NAME",     120, "Reviewed unit name")
    add_text_field(dst, "UNIT_NAME_PUB", 120, "Unit name as published (OFR 2005-1351)")
    add_text_field(dst, "NOMEN_NOTE",    400, "Nomenclature note")
    add_text_field(dst, "NAME_SRC",       60, "Unit name source")
    if CHECK_ONLINE:
        add_text_field(dst, "MACROSTRAT_CHK", 250, "Macrostrat cross-check")

    # --- populate ----------------------------------------------------------
    fields = [label_f, "UNIT_NAME", "UNIT_NAME_PUB", "NOMEN_NOTE", "NAME_SRC"]
    if CHECK_ONLINE:
        fields.append("MACROSTRAT_CHK")

    seen, unmatched, online_cache = {}, {}, {}
    n = 0
    with arcpy.da.UpdateCursor(dst, fields) as cur:
        for row in cur:
            label = row[0]
            key, ent = lookup(label)
            if ent is None:
                unmatched[bare(label)] = unmatched.get(bare(label), 0) + 1
                row[1] = None
                row[2] = None
                row[3] = "NOT IN REVIEW TABLE - symbol not recognized"
                row[4] = "unmatched"
            else:
                pub, rev, note = ent
                row[1] = rev
                row[2] = pub
                row[3] = note or None
                row[4] = "corrected" if note.startswith("CORRECTED") else (
                         "flagged"   if note else "published (expanded)")
                if CHECK_ONLINE:
                    if rev not in online_cache:
                        online_cache[rev] = macrostrat_check(rev)
                    row[5] = online_cache[rev]
                rec = seen.setdefault(key, {"label": bare(label), "pub": pub,
                                            "rev": rev, "note": note, "n": 0,
                                            "src": row[4]})
                rec["n"] += 1
                if CHECK_ONLINE:
                    rec["ms"] = online_cache[rev]
            cur.updateRow(row)
            n += 1

    log("  updated {:,} features across {} distinct units".format(n, len(seen)))

    # --- audit CSV ---------------------------------------------------------
    cols = ["symbol", "unit_name_reviewed", "unit_name_as_published",
            "name_source", "polygons", "nomenclature_note"]
    if CHECK_ONLINE:
        cols.insert(5, "macrostrat_check")

    with open(audit, "w", newline="", encoding="utf-8") as fh:
        fh.write("# Arkansas geologic nomenclature review\n")
        fh.write("# generated {}\n".format(started.strftime("%Y-%m-%d %H:%M")))
        fh.write("# source     {}\n".format(src))
        fh.write("# output     {}\n".format(dst))
        fh.write("# reference  USGS OFR 2005-1351 (Arkansas); Haley and others, 1993,\n")
        fh.write("#            Geologic Map of Arkansas, 1:500,000\n")
        fh.write("# Flags concern strings published by USGS and are recorded as\n")
        fh.write("# observations for review. Source attributes are unaltered.\n")
        w = csv.writer(fh)
        w.writerow(cols)
        for rec in sorted(seen.values(), key=lambda r: -r["n"]):
            out = [rec["label"], rec["rev"], rec["pub"], rec["src"], rec["n"]]
            if CHECK_ONLINE:
                out.append(rec.get("ms", ""))
            out.append(rec["note"])
            w.writerow(out)
        for sym, cnt in sorted(unmatched.items()):
            out = [sym, "", "", "unmatched", cnt]
            if CHECK_ONLINE:
                out.append("")
            out.append("Symbol not present in the review table - check the input layer.")
            w.writerow(out)

    log("  audit : {}".format(audit))

    # --- summary -----------------------------------------------------------
    flagged = [r for r in seen.values() if r["note"]]
    log("-" * 68)
    log("FLAGGED UNITS ({}):".format(len(flagged)))
    for r in sorted(flagged, key=lambda r: r["label"]):
        log("  {:<6} {}".format(r["label"], r["note"]))
    if unmatched:
        log("UNMATCHED SYMBOLS ({}): {}".format(
            len(unmatched), ", ".join(sorted(unmatched))))
    else:
        log("All symbols matched the review table.")
    log("Done in {:.1f}s".format((datetime.datetime.now() - started).total_seconds()))
    log("=" * 68)


# --- preflight ------------------------------------------------------------
def preflight():
    in_gpkg  = os.path.join(WORK_DIR, IN_GPKG)
    out_gpkg = os.path.join(WORK_DIR, OUT_GPKG)
    ok = True

    print('input :', in_gpkg)
    if not os.path.exists(in_gpkg):
        print('  MISSING - check WORK_DIR and IN_GPKG'); return False
    print('  found, {:,} bytes'.format(os.path.getsize(in_gpkg)))

    old = arcpy.env.workspace
    try:
        arcpy.env.workspace = in_gpkg
        names = list(arcpy.ListFeatureClasses() or [])
    finally:
        arcpy.env.workspace = old
    print('  layers:', ', '.join(names) if names else '(none)')
    if IN_LAYER and not any(n == IN_LAYER or n.split('.')[-1] == IN_LAYER for n in names):
        print('  IN_LAYER "{}" not in that list'.format(IN_LAYER)); ok = False

    print('output:', out_gpkg)
    if os.path.exists(out_gpkg):
        print('  exists - will be deleted and rebuilt' if OVERWRITE
              else '  exists and OVERWRITE is False - will stop')
        if not OVERWRITE: ok = False

    # anything from either GeoPackage sitting in the map will hold a lock
    try:
        aprx = arcpy.mp.ArcGISProject('CURRENT')
        hits = []
        for m in aprx.listMaps():
            for lyr in m.listLayers():
                try:
                    src = lyr.dataSource if lyr.supports('DATASOURCE') else ''
                except Exception:
                    src = ''
                if src and (IN_GPKG.lower() in src.lower() or OUT_GPKG.lower() in src.lower()):
                    hits.append('{} / {}'.format(m.name, lyr.name))
        if hits:
            print('  LOCK RISK - remove these layers from the map first:')
            for h in hits: print('     ', h)
            ok = False
        else:
            print('  no conflicting layers in the project')
    except Exception as exc:
        print('  (project check skipped: {})'.format(exc))

    print('\nPREFLIGHT', 'PASSED' if ok else 'FAILED')
    return ok


# --- run ------------------------------------------------------------------

if preflight():
    print()
    main()
    print("\nOpen the audit CSV for the full table:")
    print("  " + os.path.join(WORK_DIR, AUDIT_CSV))
else:
    print("\nPreflight failed - nothing was written. Fix the items above and re-run.")
