# Arkansas Geologic Area Summary and Nomenclature Review

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25215489.svg)](https://doi.org/10.5281/zenodo.25215489)

Surface area of every geologic map unit in Arkansas, computed in an equal-area
projection, with a unit-name review recorded alongside.

**Live map and report:** https://culpepper-nwagis.github.io/arkansas-geologic-map-units/
**Compact version, for embedding:** https://culpepper-nwagis.github.io/arkansas-geologic-map-units/embed.html
**Interactive SVG map:** https://culpepper-nwagis.github.io/arkansas-geologic-map-units/Arkansas_geology_interactive.svg

Compiled and verified by **Brian Culpepper**, Center for Advanced Spatial
Technologies (CAST), University of Arkansas, 2026.

---

## What this is

The USGS publishes a standardized digital version of the Arkansas state
geologic map. This repository reports, for each of its 63 map units (62
geologic units plus open water):

- surface area in square miles, square kilometres and acres
- share of the state, by total mapped area and by land only
- the unit's name as published, the name used here, and why they differ
- a cross-check of each unit name against the Macrostrat API
- a link to that unit's page in the USGS State Geologic Map Compilation

Total mapped area comes to **53,189.2 sq mi** against Arkansas's official
53,179 sq mi — a 0.02 % difference, consistent with 1:500,000 linework fitted
to a 1:100,000 state boundary.

## Contents

| Path | What it is |
| --- | --- |
| `index.html` | **Arkansas Geologic area summary** — interactive report: zoomable map, geologic column, sortable table of all 63 units. Self-contained, no build step. |
| `embed.html` | The same map and table in a compact layout for embedding: five-column table that fits without horizontal scroll, source and method notes moved onto tabs. Built for an ArcGIS StoryMap iframe. |
| `Arkansas_geology_interactive.svg` | Standalone interactive map: map tips, pan/zoom, clickable units, geologic column. Opens in any browser. |
| `data/AR_geology_unit_areas_102039.csv` | The full table, with a provenance header describing source, method, fields and findings. |
| `data/AR_geology_unit_areas_102039_data_only.csv` | The same rows with no comment header, for tools that cannot skip comments (ogr2ogr, ArcGIS table import). |
| `scripts/review_ar_geology_nomenclature.ipynb` | ArcGIS Pro (arcpy) notebook that performs the nomenclature review and writes the audit. |
| `scripts/review_ar_geology_nomenclature.py` | The same routine as a script. |
| `scripts/review_ar_geology_onecell.py` | Single-cell version for pasting into one Pro notebook cell. |
| `scripts/compare_ar_geology_1993_vs_1976.py` | Single-cell Pro notebook script that checks this 1993 dataset against another vintage — polygon counts, attribute schema, unit sets and equal-area totals. Read-only; normalizes the `;n` province suffix so differing label conventions do not read as differing content. |

## Data sources

**Original map**
Haley, B.R., assisted by Glick, E.E., Bush, W.V., Clardy, B.F., Stone, C.G.,
Woodward, M.B., and Zachry, D.L., 1993, *Geologic Map of Arkansas*, 1:500,000:
U.S. Geological Survey Special Geologic Map.

**Digital source and download**
Stoeser, D.B., Green, G.N., Morath, L.C., Heran, W.D., Wilson, A.B., Moore,
D.W., and Van Gosen, B.S., 2005, *Preliminary Integrated Geologic Map Databases
for the United States — Central States … The State of Arkansas*, version 1.0:
U.S. Geological Survey Open-File Report 2005-1351.
<https://pubs.usgs.gov/of/2005/1351/#AR>

**Hosted feature service** — *Arkansas Geology Data 1993*, published by CAST,
University of Arkansas
<https://services6.arcgis.com/LhLoEHpKCLq0Db4Z/arcgis/rest/services/Arkansas_Geology_WGS84/FeatureServer>

**Age ranges** follow the ICS International Chronostratigraphic Chart v2024/12.

## Lineage and method

```
ARgeol_dd.zip  (USGS OFR 2005-1351 download)
  -> argeol_dd_polygon.shp              4,781 polygons, NAD27 geographic (EPSG:4267)
  -> Arkansas_Geology_WGS84.gpkg        EPSG:4326, NAD27->WGS84 via the NOAA NADCON
                                        CONUS grid (~5 m, not the ~20 m gridless default)
  -> hosted feature service             served in EPSG:3857
```

Areas were computed from that polygon geometry reprojected to
**ESRI:102039** (USA Contiguous Albers Equal Area Conic, USGS version).
Measuring from the NAD27 shapefile and from the WGS84 GeoPackage was checked
and gives identical results — 53,189.171 sq mi both ways, largest per-unit
difference 0.00000 sq mi — because both reach ESRI:102039 through the same
datum transformation.

> The feature service carries the same geometry but is **served** in Web
> Mercator (EPSG:3857), which is conformal rather than equal area. Reproject to
> ESRI:102039 before computing area from the service.

## Nomenclature review

Six items are flagged. Items 2–5 concern strings published by USGS and are
recorded as observations for review, not as corrections to the source data.
Source attributes are reproduced unaltered.

1. **Symbol mismatches.** The FGDC `Enumerated_Domain` for `orig_label` lists
   three symbols absent from the shipped coverage. The coverage values govern:
   `Qd`→`Qds` (Dune sand), `Klg`→`Kkg` (Kiamichi Fm and Goodland Ls),
   `Kls`→`Kde` (De Queen Ls).
2. **`Ocj` — "Carson Sh" read as Cason Shale.** Current SGMC unit `AROcj;0`
   titles it Cason Shale, and the Arkansas Geological Survey uses Cason Shale
   throughout. Macrostrat returns "Cason Shale". Plattin Limestone has also
   been added: present in SGMC `AROcj;0`, absent from the 2005 coding scheme.
3. **`Opb` — "Bigfoot Chert" read as Bigfork Chert.** The Arkansas Geological
   Survey lists the Bigfork Chert (Middle–Late Ordovician), conformably
   overlying the Womble Shale and overlain by the Polk Creek Shale.
4. **`Opb` — caution for downstream joins.** Current SGMC unit `AROpb;0`
   corrects Bigfoot to Bigfork but renders the companion unit as "Pole Creek
   Shale". Polk Creek Shale is correct. Each USGS release of this unit carries
   one error, and they are different errors.
5. **`Smb` — no change made, flagged for awareness.** OFR 2005-1351 reads
   "Missouri Mountain Sh and Blaylock Ss", which is correct. SGMC unit
   `ARSmb;0` reads "Baylock Sandstone". A join to SGMC on unit name rather
   than `UNIT_LINK` will miss.
6. All remaining names differ from the published strings only by expanding
   source abbreviations (Fm, Sh, Ls, Ss, Dm, Mbr). No stratigraphic content
   was changed.

USGS **GEOLEX**, the National Geologic Map Lexicon maintained by the National
Geologic Map Database (NGMDB), is the authority of record for United States
stratigraphic nomenclature. Macrostrat is an independent academic compilation
used here only as a cross-check, not as an authority.

## Reproducing the review

The notebook runs in ArcGIS Pro (arcpy, Basic licence is sufficient; no
third-party packages). It never modifies the input: it copies the source layer
into a new GeoPackage, adds `UNIT_NAME`, `UNIT_NAME_PUB`, `NOMEN_NOTE` and
`NAME_SRC` to the copy, optionally queries Macrostrat once per unique unit
name, and writes an audit CSV.

1. Put the source GeoPackage in `C:\temp`.
2. Open `scripts/review_ar_geology_nomenclature.ipynb` in ArcGIS Pro.
3. Edit the **Configuration** cell.
4. **Remove the input and output layers from your map** — a layer open in the
   Contents pane holds a schema lock and will make `AddField` and `Delete` fail
   (error 000464 / 000601). The notebook's preflight cell checks for this.
5. Run the cells in order.

The published run reported 63 units over 4,781 polygons with no unmatched
symbols, reconciled independently against the area computation with
unit-by-unit agreement.

## Use constraints

From the source metadata: this database is not meant to be used or displayed
at any scale other than 1:500,000. Hardcopies shall clearly indicate their
source; modifications must be described. Do not misrepresent the data or imply
that changes were approved by the USGS. The source report is preliminary and
has not been reviewed for conformity with USGS editorial standards nor with
the North American stratigraphic codes.

Water bodies are coded as water in the source coverage and the geologic units
beneath them are **not** included, so `pct_of_land` describes mapped bedrock
and surficial units rather than a reconstruction of concealed units.

Map outlines in `index.html` and the SVG are dissolved by unit and generalized
to about 80 m for display. **Every area and percentage was computed from the
full-resolution polygons**, never from the drawn shapes.

## Citing this work

> Culpepper, B., 2026, *Arkansas Geologic Area Summary and Nomenclature
> Review* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25215489

That is the concept DOI: it always resolves to the most recent version.
To cite a specific release instead, use that version's own DOI, listed in
the Versions panel of the Zenodo record.

`CITATION.cff` drives GitHub's "Cite this repository" button;
`.zenodo.json` drives the Zenodo record.

## License

Documentation, derived tables and code in this repository: **CC BY 4.0**
(see `LICENSE`). The underlying USGS source data are a work of the United
States Government and are in the public domain, subject to the use constraints
quoted above.
