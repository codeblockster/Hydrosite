import argparse
import geopandas as gpd
import pandas as pd
import torch
from nepal_data.model_adapter import export_physical_predictions
from .common import OUT, CHECKPOINT, reaches, write_table, write_json, atomic
from .train import checkpoint, load_graphs
from .baseline import build

def export(fmt="parquet"):
    baseline=OUT/"baseline_screening.parquet"
    if not baseline.exists(): build()
    r=reaches(["source_segment_id","geometry"])
    use_ml=False
    if CHECKPOINT.exists():
        model,meta=checkpoint()
        use_ml=meta.get("independently_validated") is True
    if use_ml:
        data,_=load_graphs()
        ids=pd.DataFrame({"source_segment_id":data.source_segment_id.numpy()})
        with torch.no_grad():
            scores=export_physical_predictions(ids,model(data,data.terrain).numpy(),meta)
        source="validated_gatv2"
        disclaimer="See held-out evaluation"
    else:
        scores=pd.read_parquet(baseline)
        source="physical_screening_baseline"
        disclaimer="Not a trained model prediction"
    if set(r.source_segment_id)!=set(scores.source_segment_id):raise ValueError("Reach IDs differ")
    merged=r.merge(scores,on="source_segment_id",validate="one_to_one")
    info=dict(is_ml_prediction=use_ml,source=source,disclaimer=disclaimer)
    for k,v in info.items():merged[k]=v
    path=OUT/("predictions."+fmt)
    if fmt=="parquet":write_table(path,merged)
    else:
        with atomic(path) as tmp:merged.to_file(tmp,driver="GeoJSON")
    write_json(path.with_suffix(".metadata.json"),info)
    return info

if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--format",choices=["geojson","parquet"],default="parquet")
    print(export(args.parse_args().format))
