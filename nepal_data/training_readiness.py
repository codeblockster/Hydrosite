"""Audit existing artifacts without fitting models or modifying source data."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from nepal_data.acquire import ROOT, DATA, digest
from model_integration.common import write_json


def audit():
    out = DATA / "processed"
    graphs = sorted((out / "graphs").glob("*.npz"))
    ids, labels, finite_targets, errors = [], 0, 0, []
    for path in graphs:
        with np.load(path, allow_pickle=False) as graph:
            reach_ids = graph["source_segment_id"]
            ids.extend(reach_ids.tolist())
            labels += int(graph["label_mask"].sum())
            finite_targets += int(np.isfinite(graph["y"]).sum())
            if len(graph["y"]) != len(reach_ids):
                errors.append(f"{path.name}: target alignment")
            if not np.isfinite(graph["x"]).all():
                errors.append(f"{path.name}: nonfinite features")
    if len(ids) != len(set(ids)):
        errors.append("Duplicate reach IDs across graphs")
    observed = out / "observed_daily_discharge.parquet"
    plants = out / "verified_plants.parquet"
    counts = {
        "graphs": len(graphs), "rows": len(ids), "labeled_graph_rows": labels,
        "finite_target_values": finite_targets,
        "observed_discharge_rows": len(pd.read_parquet(observed)) if observed.exists() else 0,
        "verified_plant_rows": len(pd.read_parquet(plants)) if plants.exists() else 0,
    }
    manifest = json.loads((DATA / "acquisition_manifest.json").read_text())
    source_checks = []
    for key, entry in manifest["files"].items():
        path = ROOT / entry["path"]
        ok = path.exists() and digest(path) == entry["sha256"]
        source_checks.append({"key": key, "checksum_matches": ok})
    split = json.loads((out / "split_manifest.json").read_text())
    # File presence alone never establishes scientific readiness.
    report = {
        "counts": counts, "graph_errors": errors, "source_checks": source_checks,
        "source_integrity_pass": all(x["checksum_matches"] for x in source_checks),
        "split_status": split, "training_executed": False,
        "ready_for_training": False,
        "decision": "Manual scientific review required; do not infer readiness from counts",
        "blockers": [
            "Independent target semantics and per-target geographic coverage require review",
            "Validated head/design-flow references and measured discharge are required for physics validation",
            "Imagery labels and independent width references are required for CV evaluation",
        ],
        "graph_hashes": {p.name: digest(p) for p in graphs},
    }
    write_json(ROOT / "research/training_handoff/readiness.json", report)
    print(json.dumps({k: report[k] for k in ("counts", "graph_errors", "source_integrity_pass", "ready_for_training")}, indent=2))
    return report


if __name__ == "__main__":
    audit()
