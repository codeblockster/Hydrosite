import json
from functools import lru_cache
from operator import attrgetter

import geopandas as gpd
import numpy as np
import pandas as pd

from backend.app.config import CHECKPOINT, OUT, ROOT
from model_integration.common import inventory

artifact_cache = {}
_file_version = attrgetter("st_ino", "st_mtime_ns", "st_size")


@lru_cache
def basins():
    shapes = gpd.read_file(OUT / "basins.gpkg")[["basin_id", "geometry"]]
    # Include inventory groups without independent polygons as null geometry.
    columns = ["basin_id", "basin_name", "tier", "nepal_reaches", "nepal_area_km2"]
    records = inventory()[columns].merge(shapes, how="left", on="basin_id")
    polygons = gpd.GeoDataFrame(records, geometry="geometry", crs=4326)
    polygons.geometry = polygons.geometry.simplify(.001, preserve_topology=True)
    return json.loads(polygons.to_json(drop_id=True))


@lru_cache
def rivers():
    columns = [
        "source_segment_id", "basin_id", "ORD_STRA", "drainage_area_km2",
        "terrain_min_m", "terrain_max_m", "terrain_mean_m", "terrain_std_m",
        "dem_sample_fraction", "for_pc_cse", "pac_pc_cse", "rdd_mk_cav", "geometry",
    ]
    reaches = gpd.read_file(OUT / "nepal_reaches.gpkg", columns=columns)
    baseline = pd.read_parquet(
        OUT / "baseline_screening.parquet",
        columns=["source_segment_id", "screening_score", "is_head_uncertain"],
    )
    return reaches.merge(baseline, on="source_segment_id", validate="one_to_one").merge(
        inventory()[["basin_id", "tier"]], on="basin_id", validate="many_to_one"
    )


def status():
    schema_path = OUT / "graphs/schema.json"
    quality_path = ROOT / "research/multibasin/QUALITY_REPORT.json"
    observed = OUT / "observed_daily_discharge.parquet"
    audit = OUT / "gauge_audit/stations.csv"
    comparison = audit.with_name("glofas_metrics.csv")
    graphs = sorted((OUT / "graphs").glob("*.npz"))
    files = [schema_path, quality_path, *graphs]
    files.extend(path for path in (CHECKPOINT, observed, audit, comparison) if path.exists())
    version = [(path, _file_version(path.stat())) for path in files]
    cached = artifact_cache.get("status")
    if cached is not None and cached[0] == version:
        return cached[1]

    schema = json.loads(schema_path.read_text())
    quality = json.loads(quality_path.read_text())
    trained = valid = False
    if CHECKPOINT in files:
        from model_integration.train import checkpoint

        _, metadata = checkpoint(CHECKPOINT)
        trained = True
        valid = metadata["independently_validated"] is True

    # Graph masks include proxy labels.
    labels = 0
    for path in graphs:
        with np.load(path, allow_pickle=False) as graph:
            labels += int(graph["label_mask"].sum())

    count = 0
    if observed in files:
        records = pd.read_parquet(observed, columns=["qc_flag"])
        count = int(records.qc_flag.eq("accepted").sum())

    summaries = pd.read_csv(audit).to_dict("records") if audit in files else []
    if comparison in files and audit in files and comparison.stat().st_mtime_ns >= audit.stat().st_mtime_ns:
        results = pd.read_csv(comparison).set_index("station_id").to_dict("index")
        for summary in summaries:
            result = results.get(summary["station_id"])
            if result and result["days"] == summary["days"]:
                summary["glofas"] = result
    if observed not in files:
        count = sum(s["days"] for s in summaries)
    result = dict(
        trained=trained,
        independently_validated=valid,
        labels=labels,
        supervised_targets=labels,
        schema=schema,
        observed_discharge_records=count,
        gauge_audit=summaries,
        tier_counts=quality["tier_counts"],
    )
    artifact_cache["status"] = (version, result)
    return result


def predictions():
    path = OUT / "predictions.parquet"
    try:
        model_stat = CHECKPOINT.stat()
        export_stat = path.stat()
    except FileNotFoundError:
        return None
    if export_stat.st_mtime_ns < model_stat.st_mtime_ns:
        return None

    # The exporter replaces artifacts atomically. Cache both approved and rejected pairs.
    version = (CHECKPOINT, _file_version(model_stat), path, _file_version(export_stat))
    cached = artifact_cache.get("predictions")
    if cached is not None and cached[0] == version:
        return cached[1]

    from model_integration.train import checkpoint
    from nepal_data.model_adapter import SCHEMA, SCHEMA_V1, TARGET_NAMES

    _, metadata = checkpoint(CHECKPOINT)
    scores = None
    if metadata["independently_validated"] is True:
        targets = {
            SCHEMA_V1: ["head_m", "power_kw", "feasibility"],
            SCHEMA: TARGET_NAMES,
        }[metadata["schema"]]
        table = pd.read_parquet(path)
        required = {"source_segment_id", "is_ml_prediction", *targets}
        if (
            required.issubset(table.columns)
            and table.is_ml_prediction.eq(True).fillna(False).all()
            and table.source_segment_id.is_unique
            and table.source_segment_id.notna().all()
        ):
            scores = table.set_index("source_segment_id")[targets]

    # Avoid serving a mixed pair if an artifact changed during loading.
    try:
        current = (CHECKPOINT, _file_version(CHECKPOINT.stat()), path, _file_version(path.stat()))
        if version != current:
            return None
    except FileNotFoundError:
        return None

    artifact_cache["predictions"] = (version, scores)
    return scores

EXPERIMENT_NOTE = "Experimental proxy estimates include training rows. Scores are not feasibility probabilities. Power assumes mean modeled flow without losses."


def experimental_scores():
    path = OUT / "phase3/phase3a/experimental.parquet"
    if not path.is_file():
        return None
    terrain = OUT / "phase4/reach_comparison.csv"
    samples = OUT / "phase4/samples.npz"
    version = (path, _file_version(path.stat()), *(_file_version(p.stat()) if p.exists() else None for p in (terrain,samples)))
    cached = artifact_cache.get("experimental")
    if cached and cached[0] == version:
        return cached[1]
    columns = ["source_segment_id", "proxy_score", "proxy_head_m", "proxy_power_kw",
               "model_spread", "nepal_rank", "split", "experimental", "proxy_positive"]
    frame = pd.read_parquet(path, columns=columns).dropna(subset=["nepal_rank"])
    if (not frame.experimental.eq(True).all() or not frame.source_segment_id.is_unique
            or not frame.proxy_score.between(0,1).all() or not frame.nepal_rank.is_unique):
        return None
    scores = frame.set_index("source_segment_id").sort_values("nepal_rank")
    profile_table = None
    if terrain.is_file() and samples.is_file():
        table = pd.read_csv(terrain,index_col="source_segment_id").reindex(scores.index)
        fields = ["edsr_head_m","edsr_power_kw","edsr_rank","edsr_score","tile_edge",
                  "original_drop_m","edsr_drop_m"]
        if (table.edsr_rank.is_unique and table.edsr_score.between(0,1).all()
                and np.isfinite(table[fields].to_numpy(dtype=float)).all()
                and all(np.allclose(scores["proxy_"+k],table["original_"+k]) for k in ("score","head_m","power_kw"))
                and np.array_equal(scores.nepal_rank,table.nepal_rank)):
            with np.load(samples,allow_pickle=False) as bundle:
                ids = pd.Index(bundle["ids"])
                z = bundle["z"][:,:,[0,2]]
            if ids.is_unique and scores.index.difference(ids).empty and np.isfinite(z).all():
                profiles = z[ids.get_indexer(scores.index)]
                if np.allclose(profiles[:,0]-profiles[:,-1],table[["original_drop_m","edsr_drop_m"]]):
                    scores = scores.join(table[fields])
                    profile_table = profiles
    artifact_cache["experimental"] = (version, scores, profile_table)
    return scores
