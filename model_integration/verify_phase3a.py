"""Replay the saved Phase 3A experiment on its held-out graph."""
from .phase3a import (DEST, WORK, FEATURES, RiverNet, dataset, torch, np, pd,
                     hashlib, joblib, json, mean_absolute_error)


def verify():
    torch.set_num_threads(4)
    d, edges = dataset()
    meta = json.loads((DEST/"selection.json").read_text())
    assert meta["split_sha256"] == hashlib.sha256((WORK/"proposed_proxy_split.csv").read_bytes()).hexdigest()
    saved = pd.read_parquet(DEST/"predictions.parquet").set_index("source_segment_id")
    mask = d.split.eq("test").values
    test = d[mask]
    expected = saved.loc[test.source_segment_id]
    med, scaler = joblib.load(DEST/"preprocess.joblib")
    x = scaler.transform(np.log1p(test[FEATURES].clip(lower=0)).fillna(med))
    offset = np.log1p(3*test.terrain_std_m.fillna(0).to_numpy())
    remap = np.full(len(mask),-1)
    remap[mask] = np.arange(mask.sum())
    e = remap[edges[:,mask[edges[0]]]]
    for name,threshold in meta["thresholds"].items():
        if name.startswith("GAT"):
            ck = torch.load(DEST/("gat_"+name.split("_")[1]+".pt"),map_location="cpu",weights_only=True)
            net = RiverNet(ck["width"])
            net.load_state_dict(ck["weights"])
            with torch.no_grad():
                pred = net.eval()(torch.tensor(x,dtype=torch.float32),torch.tensor(e))
                delta, score = pred[:,0].numpy(),pred[:,1].sigmoid().numpy()
        else:
            reg, clf = joblib.load(DEST/f"{name}.joblib")
            delta, score = reg.predict(x),clf.predict_proba(x)[:,1]
        head = np.maximum(0,np.expm1(offset+delta))
        for key,value in [("score",score),("head",head),("power",head*test.discharge_mean_m3s*9.81)]:
            np.testing.assert_allclose(value,expected[name+"_"+key],rtol=1e-4,atol=.001)
        assert 0 < (score>=threshold).sum() < len(score)
        print(name,"replayed")
    ok = test["head"].notna()
    print("Uncorrected 3 x terrain SD MAE",mean_absolute_error(test["head"][ok],np.expm1(offset[ok])))
    for width in [32,64]:
        hist = pd.read_csv(DEST/f"history_{width}.csv")
        print(width,hist.iloc[0].to_dict(),hist.loc[hist.validation.idxmin()].to_dict(),hist.epoch.max())


if __name__ == "__main__":
    verify()
