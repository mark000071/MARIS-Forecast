MARIS-Forecast Dataset — Composite License
==========================================================

This directory aggregates four AIS sub-datasets and a derived processing
pipeline (segmentation, resampling, sliding windows, environmental and
social context, sample selection). Each sub-dataset retains its own
upstream license; the processed benchmark windows derived inside each
sub-directory inherit the upstream license of the raw source they were
built from. The cross-domain integration code, configuration, and
documentation that is unique to this directory is released under
Creative Commons Attribution 4.0 International (CC BY 4.0).

Sub-dataset licenses
--------------------
DMA       Creative Commons Attribution 4.0 (CC BY 4.0)
          See DMA_ship_trajectory_datasets/LICENSE (symlinked from upstream).
          Raw source: Danish Maritime Authority, https://www.dma.dk
NOAA      United States public-domain government work (no copyright).
          See NOAA_ship_trajectory_datasets/README.md and NOTICE.md.
          Raw source: NOAA / MarineCadastre, https://marinecadastre.gov
Piraeus   Creative Commons Attribution 4.0 (CC BY 4.0)
          See Piraeus_ship_trajectory_datasets/LICENSE.
          Raw source: Zenodo 10.5281/zenodo.6323416 (Tritsarolis et al., 2022)
Norway    Norwegian Licence for Open Government Data 2.0 (NLOD-2.0)
          See norway_ship_trajectory_datasets/LICENSE.
          Raw source: Kystverket / Kystdatahuset, https://kystdatahuset.no

Composite use
-------------
A researcher publishing results that combine multiple sub-datasets MUST
attribute every sub-dataset they used, following the strictest of the
applicable upstream licenses. All four upstream licenses listed above
permit commercial and non-commercial research use; all four require
attribution.

Pipeline code
-------------
The 14-stage AIS processing pipeline plus stages 15 (standard track), 16
(env-SDF + social context), and 17 (OSM temporal consistency) are
released under CC BY 4.0. Source files live under each sub-dataset's
`scripts/` and the shared `scripts/extras/`.

Cartographic data
-----------------
Environmental rasters and signed-distance fields are derived from
OpenStreetMap data and remain subject to the Open Database License (ODbL).
Map data &copy; OpenStreetMap contributors.
See: https://www.openstreetmap.org/copyright

The Geofabrik historical extracts that ship inside this repository's
`*/data_raw/historical_osm/` directories are likewise derived from
OpenStreetMap under ODbL.
