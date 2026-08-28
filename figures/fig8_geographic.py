#!/usr/bin/env python
"""Figure 8: per-source anchor density with Natural Earth coastlines overlaid.

Adds the coastline reference requested by two reviewers.  Land is given a very
light fill so that empty land is distinguishable from unsampled water; the
per-panel 1st-99th percentile axis windows are unchanged from the submitted
version so the figure remains directly comparable.
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle                                    # noqa: F401  (registers fonts)
from figstyle import INK, INK2, WIDTH
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, LinearSegmentedColormap
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch

from shapefile_min import read_shapes

DATA = "/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets"
HERE = os.path.dirname(os.path.abspath(__file__))
NE = os.path.join(os.path.dirname(HERE), "assets", "naturalearth")
OUT = os.path.join(os.path.dirname(HERE), "figures_out")
os.makedirs(OUT, exist_ok=True)

REL = "multi_type_mini_bench_build/standard_track_v1"
SRC = {"DMA": "DMA_ship_trajectory_datasets", "NOAA": "NOAA_ship_trajectory_datasets",
       "Piraeus": "Piraeus_ship_trajectory_datasets", "Norway": "norway_ship_trajectory_datasets"}
ORDER = ["DMA", "NOAA", "Piraeus", "Norway"]
REGION = {"DMA": "Danish waters", "NOAA": "U.S. coastal waters",
          "Piraeus": "Piraeus / Saronic Gulf", "Norway": "Norwegian coast"}

ocean = LinearSegmentedColormap.from_list(
    "ocean", ["#dcecf8", "#a9d1ec", "#6fb0dd", "#3f8aca", "#215fa6", "#123f73", "#0a2850"])

hists = {}
for n in ORDER:
    a = pd.read_csv(os.path.join(DATA, SRC[n], REL,
                                 "context_v1/environment/anchors/all_anchors.csv"),
                    usecols=["anchor_lat", "anchor_lon"])
    lon, lat = a.anchor_lon.values, a.anchor_lat.values
    lo_lon, hi_lon = np.percentile(lon, [1, 99])
    lo_lat, hi_lat = np.percentile(lat, [1, 99])
    m = (lon >= lo_lon) & (lon <= hi_lon) & (lat >= lo_lat) & (lat <= hi_lat)
    H, xe, ye = np.histogram2d(lon[m], lat[m], bins=75)
    hists[n] = (H, xe, ye)
vmax = max(h[0].max() for h in hists.values())

fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 5.15))
for ax, n in zip(axes.flat, ORDER):
    H, xe, ye = hists[n]
    bbox = (xe[0], ye[0], xe[-1], ye[-1])
    pad = (0.06 * (xe[-1] - xe[0]), 0.06 * (ye[-1] - ye[0]))
    qbox = (bbox[0] - pad[0], bbox[1] - pad[1], bbox[2] + pad[0], bbox[3] + pad[1])

    ax.set_facecolor("#f3f8fc")
    # light land fill, drawn first so it reads as background
    for poly in read_shapes(os.path.join(NE, "ne_10m_land.shp"), qbox):
        ax.add_patch(PathPatch(MplPath(poly), facecolor="#f0ece4", edgecolor="none",
                               zorder=0.5, rasterized=True))
    # coastline reference, still beneath the density layer
    for line in read_shapes(os.path.join(NE, "ne_10m_coastline.shp"), qbox):
        ax.plot(line[:, 0], line[:, 1], lw=0.45, color="#8f8f8a", zorder=0.9,
                solid_capstyle="round", rasterized=True)

    Hm = np.ma.masked_where(H.T <= 0, H.T)
    im = ax.imshow(Hm, extent=[xe[0], xe[-1], ye[0], ye[-1]], origin="lower",
                   aspect="auto", cmap=ocean, norm=LogNorm(vmin=1, vmax=vmax),
                   interpolation="nearest", zorder=2)
    ax.set_xlim(xe[0], xe[-1])
    ax.set_ylim(ye[0], ye[-1])
    ax.set_title(f"{n} — {REGION[n]}", fontsize=9.5, weight="bold", color=INK, pad=4)
    ax.set_xlabel("longitude (°E)", fontsize=8.5)
    ax.set_ylabel("latitude (°N)", fontsize=8.5)
    ax.tick_params(length=2, color=INK2, labelsize=8)
    for sp in ax.spines.values():
        sp.set_edgecolor("#b8c4d0")

fig.subplots_adjust(left=0.075, right=0.885, top=0.95, bottom=0.085, wspace=0.24, hspace=0.34)
cax = fig.add_axes([0.905, 0.20, 0.016, 0.60])
cb = fig.colorbar(im, cax=cax)
cb.set_label("anchors per cell (log scale)", fontsize=8.5)
cb.ax.tick_params(labelsize=7.5)
fig.savefig(os.path.join(OUT, "fig8_geographic.pdf"))
print("wrote", os.path.join(OUT, "fig8_geographic.pdf"))
