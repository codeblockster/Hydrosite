import json
import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from nepal_data.model_adapter import require_training_labels, TARGET_NAMES
from .common import OUT, WORK, CHECKPOINT, reaches, write_json, atomic
from .train import load_graphs, checkpoint

def metrics(observed,predicted):
    valid=np.isfinite(observed)&np.isfinite(predicted)
    y,p=observed[valid],predicted[valid]
    if not len(y):return {"n":0}
    err=p-y
    return dict(n=len(y),mae=float(abs(err).mean()),rmse=float(np.sqrt((err**2).mean())),
        r2=float(1-(err**2).sum()/((y-y.mean())**2).sum()) if len(y)>1 and y.std()>0 else None,
        spearman=float(spearmanr(y,p).statistic) if len(np.unique(y))>1 and len(np.unique(p))>1 else None)

def evaluate(reviewed=False):
    path = WORK/"reviewed.pt" if reviewed else CHECKPOINT
    output = WORK if reviewed else OUT
    if not path.exists():
        report=dict(status="awaiting_checkpoint_and_held_out_labels",metrics=None)
    else:
        data,m=load_graphs(reviewed=reviewed)
        require_training_labels(data)
        model,meta=checkpoint(path)
        m={k:m[k+"_basins"] for k in ("train","val","test")}
        if any(set(m[k])!=set(meta[k+"_basins"]) for k in ("train","val","test")):raise ValueError("Checkpoint split differs")
        r=reaches(["source_segment_id","basin_id","HYBAS_L12","terrain_mean_m","geometry"]).set_index("source_segment_id").loc[data.source_segment_id.numpy()]
        sets=[set(r.loc[r.basin_id.isin(m[k]),"HYBAS_L12"]) for k in ("train","val","test")]
        if any(sets[i]&sets[j] for i,j in [(0,1),(0,2),(1,2)]):raise ValueError("Shared catchment leakage")
        with torch.no_grad():pred=model(data,data.terrain).numpy()*meta["target_scales"]
        y=data.y.numpy()
        test=data.test_mask.numpy()
        val=data.val_mask.numpy()
        # Empirical validation residual bands; coverage is measured on test basins.
        report=dict(status="evaluated",shared_catchments=0,targets={})
        regions=pd.cut(r.terrain_mean_m,[-np.inf,500,3000,np.inf],labels=["below_500m","500_to_3000m","above_3000m"])
        for i,key in enumerate(TARGET_NAMES if y.shape[1]==5 else ["head_m","power_kw","feasibility"]):
            actual,p=y[:,i],pred[:,i]
            calc=lambda mask:metrics(actual[mask],p[mask])
            stats=calc(test)
            for group,values in [("basin",r.basin_id),("elevation_band",regions)]:
                stats[group]={str(v):calc(test & (values==v).to_numpy()) for v in values[test].dropna().unique()}
            residual=np.abs(actual[val]-p[val])
            valid=test & np.isfinite(actual)
            if np.isfinite(residual).any() and valid.any():
                width=float(np.nanquantile(residual,.9))
                stats.update(empirical_90pct_half_width=width,test_coverage=float((abs(actual[valid]-p[valid])<=width).mean()),mean_prediction_bias=float((p[valid]-actual[valid]).mean()))
            report["targets"][key]=stats
        b=pd.read_parquet(OUT/"baseline_screening.parquet").set_index("source_segment_id").reindex(r.index)
        report["baseline_head_proxy"]=metrics(y[test,0],b.gross_head_proxy_m.to_numpy()[test])
        report["baseline_screening_vs_feasibility"]=metrics(y[test,-1],b.screening_score.to_numpy()[test])
        report["baseline_power"]="No installed-capacity baseline"
    write_json(output/"evaluation_report.json",report)
    with atomic(output/"EVALUATION_REPORT.md") as tmp:
        tmp.write_text("# Held-out basin evaluation\n\n"+report["status"].replace("_"," ")+"\n\n```json\n"+json.dumps(report,indent=2)+"\n```\n",encoding="utf8")
    return report

if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewed", action="store_true")
    print(evaluate(parser.parse_args().reviewed))
