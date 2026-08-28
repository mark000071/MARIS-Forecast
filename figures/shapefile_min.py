"""Minimal ESRI shapefile reader for PolyLine (3) and Polygon (5) geometries.

Written so that the figure scripts have no geospatial dependency beyond numpy.
Returns each shape as a list of parts, each part an (N, 2) array of lon/lat.
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np


def read_shapes(path: str | Path, bbox: tuple[float, float, float, float] | None = None):
    """Yield the parts of every PolyLine/Polygon record, optionally bbox-filtered.

    bbox is (lon_min, lat_min, lon_max, lat_max) in the shapefile's own CRS
    (WGS84 for the Natural Earth physical layers).
    """
    data = Path(path).read_bytes()
    n = len(data)
    pos = 100  # skip the 100-byte header
    out = []
    while pos + 8 <= n:
        _, clen = struct.unpack(">ii", data[pos:pos + 8])
        pos += 8
        rec = data[pos:pos + clen * 2]
        pos += clen * 2
        if len(rec) < 4:
            continue
        stype = struct.unpack("<i", rec[:4])[0]
        if stype not in (3, 5):
            continue
        xmin, ymin, xmax, ymax = struct.unpack("<4d", rec[4:36])
        if bbox is not None and (xmax < bbox[0] or xmin > bbox[2]
                                 or ymax < bbox[1] or ymin > bbox[3]):
            continue
        nparts, npoints = struct.unpack("<ii", rec[36:44])
        parts = np.frombuffer(rec[44:44 + 4 * nparts], dtype="<i4")
        off = 44 + 4 * nparts
        pts = np.frombuffer(rec[off:off + 16 * npoints], dtype="<f8").reshape(-1, 2)
        bounds = list(parts) + [npoints]
        for i in range(nparts):
            seg = pts[bounds[i]:bounds[i + 1]]
            if seg.shape[0] >= 2:
                out.append(seg)
    return out
