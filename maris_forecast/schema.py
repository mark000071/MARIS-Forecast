"""Schema constants for the MARIS-Forecast release.

These describe the on-disk layout of the dataset as published on Zenodo
(DOI 10.5281/zenodo.21224009) and mirrored on the Hugging Face Hub
(``mark000071/envship_v2_datasets``).  Nothing here reads the filesystem;
the values are documentation-as-code used by :mod:`maris_forecast.loader`.
"""

# ---------------------------------------------------------------- tracks
REGIONS = ("dma", "noaa", "piraeus", "norway")

# Track roots as they appear at the top level of the release.
TRACK_A_ROOT = "track_a_short-term_Cross-domain_Datasets"
TRACK_B_ROOT = "track_b_medium-term_Cross-domain_Datasets"

# Relative leaf directory for a given (track, region).
#   Track A : <ROOT>/<region>_track_v1/
#   Track B : <ROOT>/<region>/standard_track_v1/
def leaf_relpath(track, region):
    region = region.lower()
    if region not in REGIONS:
        raise ValueError(f"unknown region {region!r}; expected one of {REGIONS}")
    if track.lower() in ("a", "track_a", "short", "short-term"):
        return f"{TRACK_A_ROOT}/{region}_track_v1"
    if track.lower() in ("b", "track_b", "long", "long-horizon", "medium"):
        return f"{TRACK_B_ROOT}/{region}/standard_track_v1"
    raise ValueError(f"unknown track {track!r}; expected 'A' or 'B'")

# Window geometry (points at a 20-second sampling interval).
WINDOW = {
    "A": {"hist": 30, "fut": 30, "dt_s": 20},   # 10 min -> 10 min
    "B": {"hist": 90, "fut": 180, "dt_s": 20},  # 30 min -> 60 min
}

# ---------------------------------------------------------------- columns
# Local-metre geometry columns (JSON arrays of floats, x=east, y=north).
GEOMETRY_COLS = ("hist_x_json", "hist_y_json", "fut_x_json", "fut_y_json")
KINEMATIC_COLS = ("hist_sog_json", "hist_cog_sin_json", "hist_cog_cos_json",
                  "hist_heading_sin_json", "hist_heading_cos_json")

# Four inline Stage-17 OSM-temporal-consistency flags.
CONSISTENCY_COLS = ("osm_temporal_consistent", "osm_max_inland_depth_m",
                    "osm_n_inland_points", "osm_max_consec_inland_run")

# Fifteen anchor-time context scalars.
METEO_COLS = ("met_wind_speed_mps", "met_wind_dir_deg", "met_wind_rel_heading_deg",
              "met_temperature_c", "met_pressure_hpa", "met_cloud_cover_pct")
SEASTATE_COLS = ("sea_wave_height_m", "sea_wave_dir_deg", "sea_wave_period_s",
                 "sea_swell_wave_height_m")
PORT_COLS = ("port_nearest_dist_km", "port_nearest_name")
TRAFFIC_COLS = ("in_fairway", "dist_to_fairway_m", "in_tss")
CONTEXT_SCALAR_COLS = METEO_COLS + SEASTATE_COLS + PORT_COLS + TRAFFIC_COLS

# Six raster channels (order matters).
RASTER_CHANNELS = ("land", "water", "navigable", "natural_boundary",
                   "manmade_boundary", "barrier")

# Canonical eight-way ship-class taxonomy.
SHIP_CLASSES = ("cargo", "tanker", "passenger", "fishing", "tug",
                "service", "sailing_leisure", "unknown")

# Scene tiers.
SCENE_TIERS = ("open_water", "nearshore", "constrained", "harbor")

# ---------------------------------------------------------------- context files
# Paths are relative to a leaf directory.
def env_raster_dir(split):  return f"context_v1/environment/rasters/{split}"
def env_features(split):    return f"context_v1/environment/features/{split}/environment_descriptors.csv"
def env_vectors(split):     return f"context_v1/environment/vectors/{split}/vectors.jsonl.gz"
def social_features(split): return f"context_v1/social/features/{split}/social_features.csv"
def qc_flags(split):        return f"osm_temporal_consistency/{split}_flags.csv"

# Piraeus historical-OSM (2019) context tree.
CONTEXT_2019OSM = "context_v1_2019osm"
