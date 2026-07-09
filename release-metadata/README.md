# Release metadata — corrected license files for the Zenodo / Hugging Face data release

The dataset is distributed on **Zenodo** (DOI 10.5281/zenodo.21224009) and mirrored
on the **Hugging Face Hub** (`mark000071/envship_v2_datasets`). The license files
originally shipped inside the data release described the Danish (DMA) feed as
CC BY 4.0 and used a vague "composite" statement for the OpenStreetMap-derived
content. Both are inaccurate:

- **DMA AIS is *not* CC BY 4.0.** It is Danish public-sector information under the
  Danish PSI Act (act no. 596 of 24 June 2005): free reuse, no warranty, and no
  combination that identifies persons without a permit.
- **OSM-derived artefacts are ODbL with share-alike**, which must be stated
  per file, not folded into "composite licensing".

The two files in this folder are the corrected, drop-in replacements for the
**top level** of the data release:

| File | Replaces (data-release top level) |
|------|-----------------------------------|
| [`LICENSE`](LICENSE) | the old composite `LICENSE` |
| [`NOTICE.md`](NOTICE.md) | the old `NOTICE.md` |

They are identical in substance to the code repo's
[`../LICENSE-DATA.md`](../LICENSE-DATA.md) and [`../NOTICE.md`](../NOTICE.md).

## What to update

### Hugging Face (`mark000071/envship_v2_datasets`)
1. Replace top-level `LICENSE` and `NOTICE.md` with the files here.
2. In `DATA_CARD.md`, correct the DMA row to "Danish PSI Act" and the OSM rows to
   "ODbL (share-alike)".
3. In the dataset-card YAML front-matter, the single `license:` tag cannot express
   a composite; set `license: other`, add `license_name: composite-see-LICENSE`
   and `license_link: LICENSE` (and keep `extra_gated_prompt`/attribution as is).

### Zenodo (record 21224009)
The published record's `license` field is `cc-by-4.0`, which is wrong for a
composite release. Zenodo files/metadata on a published record are edited by
creating a **new version** (e.g. 1.0.1). In that new version:
1. Set the license to **"Other (open)"** and paste/point to this `LICENSE`
   (a single CC BY 4.0 tag misrepresents the DMA-PSI and OSM-ODbL parts).
2. Upload the corrected `LICENSE` and `NOTICE.md` (they sit inside
   `docs_scripts_checkpoints.tar`; repack that archive, or add them as loose
   top-level files).
3. Add **related identifiers**: the GitHub code repo
   (`https://github.com/mark000071/MARIS-Forecast`, relation *isSupplementedBy*)
   and, once available, the Scientific Data article DOI (*isReferencedBy*).
4. Consider listing all dataset authors (the record currently lists only
   "Ma, Kun"; the paper has ten authors) and adding affiliation/ORCID.
