"""Export experimental predictions separately from approved application predictions."""
from .phase3a import (DEST, WORK, FEATURES, RiverNet, dataset, torch, np, pd,
                     hashlib, joblib, json)
from .common import OUT, write_table


def infer():
    torch.set_num_threads(4)
    d, edges = dataset()
    meta = json.loads((DEST/"selection.json").read_text())
    if meta["split_sha256"] != hashlib.sha256((WORK/"proposed_proxy_split.csv").read_bytes()).hexdigest():
        raise ValueError("Split changed since training")
    med, scaler = joblib.load(DEST/"preprocess.joblib")
    x = scaler.transform(np.log1p(d[FEATURES].clip(lower=0)).fillna(med))
    offset = np.log1p(3*d.terrain_std_m.fillna(0).to_numpy())
    result = d[["source_segment_id","basin_id","split"]].copy()
    saved = pd.read_parquet(DEST/"predictions.parquet").set_index("source_segment_id")
    scored = d.split.ne("train")
    if set(saved.index) != set(d.source_segment_id[scored]):
        raise ValueError("Benchmark coverage changed")
    expected = saved.loc[d.source_segment_id[scored]]
    for name in meta["thresholds"]:
        if name.startswith("GAT"):
            ck = torch.load(DEST/("gat_"+name.split("_")[1]+".pt"),map_location="cpu",weights_only=True)
            net = RiverNet(ck["width"])
            net.load_state_dict(ck["weights"])
            with torch.inference_mode():
                pred = net.eval()(torch.tensor(x,dtype=torch.float32),torch.tensor(edges))
                delta, score = pred[:,0].numpy(),pred[:,1].sigmoid().numpy()
        else:
            reg, clf = joblib.load(DEST/f"{name}.joblib")
            delta, score = reg.predict(x),clf.predict_proba(x)[:,1]
        head = np.maximum(0,np.expm1(offset+delta))
        for key,value in [("score",score),("head",head),("power",head*d.discharge_mean_m3s*9.81)]:
            column = name+"_"+key
            np.testing.assert_allclose(value[scored],expected[column],rtol=1e-4,atol=.001)
            if not np.isfinite(value).all():
                raise ValueError(column)
            result[column] = value
    selected = meta["selected"]
    result["proxy_score"] = result[selected["class"]+"_score"]
    result["proxy_head_m"] = result[selected["head"]+"_head"]
    result["proxy_power_kw"] = result[selected["power"]+"_power"]
    result["model_spread"] = result[[k+"_score" for k in meta["thresholds"]]].std(axis=1)
    result["in_nepal"] = d.source_segment_id.map(pd.read_parquet(OUT/"reaches.parquet",
        columns=["source_segment_id","in_nepal"]).set_index("source_segment_id").in_nepal)
    result["experimental"] = True
    result["proxy_positive"] = result.proxy_score >= meta["thresholds"][selected["class"]]
    result["terrain_missing"] = d.terrain_std_m.isna()
    result = result.sort_values(["proxy_score","source_segment_id"],ascending=[False,True])
    eligible = result.in_nepal & ~result.terrain_missing
    result.loc[eligible,"nepal_rank"] = np.arange(1,eligible.sum()+1)
    local = result[eligible]
    local.to_csv(DEST/"nepal_experimental.csv",index=False)
    local.head(100).to_csv(DEST/"top100.csv",index=False)
    local.groupby("basin_id").agg(reaches=("split","size"),training_rows=("split",lambda x:(x=="train").sum()),
        median_score=("proxy_score","median"),median_head_m=("proxy_head_m","median"),
        median_power_kw=("proxy_power_kw","median"),best_rank=("nepal_rank","min")).to_csv(DEST/"basins.csv")
    write_table(DEST/"experimental.parquet",result)
    print(pd.crosstab(result.in_nepal,result.split),len(local),local.terrain_missing.sum())
    print(local.head(3)[["source_segment_id","proxy_score","proxy_head_m","proxy_power_kw","split"]])


if __name__=="__main__":
    infer()
