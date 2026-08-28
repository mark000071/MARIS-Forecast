# MARIS-Forecast — Data license and per-file license mapping

> This file covers the **dataset** (the trajectory tables and context artefacts
> distributed on Zenodo, DOI 10.5281/zenodo.21224008, and mirrored on the
> Hugging Face Hub). The **source code** in this GitHub repository is separate
> and is released under the [MIT License](LICENSE).

**MARIS-Forecast is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
with one exception: the OpenStreetMap-derived vector geometry under
`context_v1*/environment/vectors/` is extracted database content and remains
under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), including its
share-alike obligation (Section 3).** The release is built from several upstream
sources whose attribution requirements are listed in Section 1 and fulfilled in
[`NOTICE.md`](NOTICE.md); preserve those notices when you redistribute all or
part of the data.

---

## 1. Upstream AIS source licences (trajectory / kinematic content)

The vessel-trajectory tables (per-split `part-000.csv.gz`), the social-context
records and the `trajectories_v1/` segments are derived **only** from the AIS
feed of their region. They are released under CC BY 4.0; the upstream terms
below permit this redistribution and set the attribution to preserve:

| Region | Directory prefix | Source & terms |
|---|---|---|
| **Denmark (DMA)** | `*dma*` | **Danish public-sector information** — released by the Danish Maritime Authority under the Danish *Act no. 596 of 24 June 2005 on the further use of public-sector information (the PSI Act)*. Free to download and reuse, **with no warranty** ("The Danish Maritime Authority does not guarantee the correctness of the AIS data … and is not liable for any damages"), and on the condition that the data are **not combined so as to identify persons without a permit**. **This is *not* a Creative Commons licence.** Source: <https://www.dma.dk/safety-at-sea/navigational-information/ais-data> |
| **United States (NOAA)** | `*noaa*` | **U.S. Government work in the public domain** (no copyright). NOAA/BOEM MarineCadastre. Source: <https://marinecadastre.gov/ais/> |
| **Greece (Piraeus)** | `*piraeus*` | **CC BY 4.0** — Tritsarolis, Kontoulis & Theodoridis (2022), Zenodo DOI 10.5281/zenodo.6323416. |
| **Norway (Kystverket)** | `*norway*` | **NLOD 2.0** (Norwegian Licence for Open Government Data). Kystverket / Kystdatahuset, <https://kystdatahuset.no/>. |

## 2. Reanalysis-derived columns (weather & sea state)

The fifteen anchor-time context scalars include six weather columns (`met_*`)
and four sea-state columns (`sea_*`). These are derived from the **ERA5**
reanalysis (Copernicus Climate Change Service / ECMWF) and the **ECMWF WAM**
wave model, obtained via the **Open-Meteo** archive. They are governed by the
[Copernicus licence](https://apps.ecmwf.int/datasets/licences/copernicus/) /
ECMWF terms and Open-Meteo's terms (attribution to Copernicus/ECMWF and
Open-Meteo). "Contains modified Copernicus Climate Change Service information."

## 3. Licence of the release, and the OpenStreetMap-derived content

**The processed dataset is released under CC BY 4.0, with one exception:**
`context_v1/environment/vectors/<split>/vectors.jsonl.gz` (and the Piraeus
`context_v1_2019osm/` counterpart) contains OpenStreetMap geometry — clipped
shoreline, waterway, pier, quay, breakwater and port polylines — extracted from
the OSM database. Under the Open Database License this is a *Derivative
Database* and remains under **ODbL 1.0**, © OpenStreetMap contributors,
including its share-alike obligation. We have no right to relicense it.

All other OSM-informed artefacts — the six-channel rasters (`masks.npz`), the
signed-distance fields (`signed_dist_shore.npy`, `signed_dist_nav.npy`), the
scene descriptors (`environment_descriptors.csv`), the port/fairway/TSS columns
and the Stage-17 consistency flags — are *Produced Works* computed from that
database rather than extracts of it, and are released under **CC BY 4.0** on
the terms ODbL sets for Produced Works: they carry the attribution "Map data ©
OpenStreetMap contributors, ODbL" and this notice states that the underlying
extracted geometry is available under ODbL in `vectors/` and from
openstreetmap.org. Historical extracts (e.g. `greece-200101.osm.pbf`) are
courtesy of Geofabrik and remain ODbL; they are inputs, not part of this
release.

## 4. Summary by component

| Component | Licence |
|---|---|
| Trajectory tables, quality labels, splits (all four regions) | **CC BY 4.0** (attribution to the upstream AIS providers in Section 1 preserved via `NOTICE.md`) |
| `trajectories_v1/` segments, window-to-segment mapping, segment index | **CC BY 4.0** |
| Weather (`met_*`) and sea-state (`sea_*`) columns | **CC BY 4.0**, with the Copernicus/ECMWF and Open-Meteo attributions preserved |
| Rasters, SDFs, scene descriptors, port/fairway/TSS columns, Stage-17 flags | **CC BY 4.0** as ODbL Produced Works, "Map data © OpenStreetMap contributors, ODbL" |
| `context_v1*/environment/vectors/` | **ODbL 1.0** (share-alike; © OpenStreetMap contributors) |

If you redistribute the vectors, or a database that incorporates them, that
database must be offered under ODbL. If you use only the other components,
CC BY 4.0 governs: credit MARIS-Forecast, keep the notices in `NOTICE.md`.

## 5. Attribution

Regardless of which subset you use, preserve the attribution notices in
[`NOTICE.md`](NOTICE.md) and cite MARIS-Forecast ([`CITATION.cff`](CITATION.cff)).
Map data © OpenStreetMap contributors, ODbL. Contains modified Copernicus
Climate Change Service information (ERA5) and ECMWF data via Open-Meteo.

---

## 6. Trajectory-level product (`trajectories_v1/`)

The region-level `trajectories_v1/` directory added in v1.1 contains the cleaned,
20-s-resampled continuous trajectory segments, the window-to-segment mapping and the
segment index. These records are derived **only** from the AIS feed of their region
and carry no OpenStreetMap-derived content, so **Section 1 governs them and ODbL does
not attach**: `trajectories_v1/dma/*` follows the Danish PSI Act, `trajectories_v1/noaa/*`
is U.S. public domain, `trajectories_v1/piraeus/*` is CC BY 4.0 with attribution to
Tritsarolis et al. (2022), and `trajectories_v1/norway/*` follows NLOD 2.0.

`trajectories_v1/norway_ship_class_label_provenance.csv` records, per MMSI, whether the
released `ship_class` token for a Norwegian vessel derives from an AIS static message or
from the public vessel-type lookup described in the Data Descriptor's Methods. Only the
coarse eight-way class token is retained; no third-party record, text or image is
redistributed. Users requiring a fully open provenance chain for the class label can use
this table to exclude the affected vessels (224 of 687 in Track A, 40 of 120 in Track B).
