# NOTICE — MARIS-Forecast attributions

This directory packages four jurisdictional AIS sub-datasets plus a derived
processing pipeline. Each upstream provider must be credited when their data
is used. The following attribution lines are recommended for any paper,
release, or product that builds on this benchmark.

## Required attributions

### DMA — Danish Maritime Authority
> Contains AIS data from the Danish Maritime Authority (DMA), aisdk-2025-09,
> released under Creative Commons Attribution 4.0 (CC BY 4.0). Source:
> https://www.dma.dk/safety-at-sea/navigational-information/ais-data

### NOAA — National Oceanic and Atmospheric Administration / MarineCadastre
> Contains AIS data from the U.S. National Oceanic and Atmospheric
> Administration (NOAA), MarineCadastre AIS, March 2025. This is a U.S.
> government work in the public domain. Source: https://marinecadastre.gov

### Piraeus — University of Piraeus / Tritsarolis et al.
> Contains the Piraeus AIS Dataset for Large-scale Maritime Data Analytics by
> Tritsarolis, Kontoulis & Theodoridis (2022). DOI:
> 10.5281/zenodo.6323416. Released under CC BY 4.0.

### Norway — Kystverket (Norwegian Coastal Administration)
> Contains data under the Norwegian Licence for Open Government Data (NLOD 2.0)
> distributed by Kystverket (Kystdatahuset). https://kystdatahuset.no/

### OpenStreetMap (environmental rasters and signed-distance fields)
> Map data &copy; OpenStreetMap contributors, available under the Open
> Database License (ODbL). https://www.openstreetmap.org/copyright

### Geofabrik historical extracts
> Historical OSM data (e.g. `greece-200101.osm.pbf`) is sourced from
> Geofabrik's archive of OpenStreetMap snapshots and remains subject to
> ODbL.

## Citations to use in research papers

Cite MARIS-Forecast plus the upstream sub-datasets that were used. A
BibTeX block is provided in `CITATION.cff` and `Piraeus_ship_trajectory_datasets/LICENSE`.

## Provenance summary

| Subset  | Raw year(s)       | Provider            | Upstream license |
|---------|-------------------|---------------------|------------------|
| DMA     | 2025-09           | Danish Maritime Authority | CC BY 4.0  |
| NOAA    | 2025-03           | NOAA / MarineCadastre     | Public domain |
| Piraeus | 2019-01..2019-12  | Tritsarolis et al. (Zenodo) | CC BY 4.0 |
| Norway  | 2025-08..2025-09  | Kystverket                | NLOD 2.0    |

All four entries are verified from the raw filenames and the
first-row timestamps of `standard_track_v1/train/part-000.csv.gz`.
