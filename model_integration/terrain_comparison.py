"""Compare fixed Phase 3A models across terrain inputs at the same 21 reach locations."""
import json
import joblib
import numpy as np
import pandas as pd
import rasterio
import shapely
import torch
from .common import reaches, OUT
from .edsr import EDSR, DEVICE, DEST, TILES, cubic, partition

BASE = OUT/"phase3/phase3a"


@torch.inference_mode()
def predict_pixels(net,arr,row,col,subrow,subcol):
    # The network's receptive field extends ten input pixels on either side.
    padded = np.pad(arr,10,mode="reflect")
    shifts = np.arange(21)
    outputs = []
    for start in range(0,len(row),1024):
        sl = slice(start,start+1024)
        patches = padded[row[sl,None,None]+shifts[None,:,None],
                         col[sl,None,None]+shifts[None,None,:]]
        x = torch.as_tensor(patches[:,None],device=DEVICE)
        z = torch.cat((cubic(x),net(x)),1)[:,:,20:22,20:22].cpu().numpy()
        outputs.append(z[np.arange(len(z)),:,subrow[sl],subcol[sl]])
    return np.concatenate(outputs)


def sample(net,d):
    fractions = np.linspace(0,1,21)
    points = shapely.line_interpolate_point(d.geometry.to_numpy()[:,None],fractions,normalized=True)
    points[d.geometry_reversed_for_sampling.values] = points[d.geometry_reversed_for_sampling.values,::-1]
    x,y = shapely.get_x(points).ravel(),shapely.get_y(points).ravel()
    z = np.full((len(x),5),np.nan)
    edge = np.zeros(len(x),bool)
    for path in TILES:
        with rasterio.open(path) as src:
            b = src.bounds
            ix = np.flatnonzero((x>=b.left)&(x<b.right)&(y>b.bottom)&(y<=b.top))
            if not len(ix):
                continue
            arr = src.read(1,masked=True).astype("float32").filled(np.nan)
            c,r = (~src.transform)*(x[ix],y[ix])
        row,col = r.astype(int),c.astype(int)
        edge[ix] = (row<10)|(col<10)|(row>=arr.shape[0]-10)|(col>=arr.shape[1]-10)
        z[ix,0] = arr[row,col]
        z[ix,1:3] = predict_pixels(net,arr,row,col,(2*r).astype(int)%2,(2*c).astype(int)%2)
        if partition(path)=="test":
            coarse = arr.reshape(1800,2,1800,2).mean(axis=(1,3))
            ok = (row>=20)&(col>=20)&(row<3580)&(col<3580)
            z[ix[ok],3:] = predict_pixels(net,coarse,row[ok]//2,col[ok]//2,row[ok]%2,col[ok]%2)
        print(path.name,len(ix),flush=True)
    return z.reshape(len(d),21,5),edge.reshape(len(d),21).any(axis=1)


def run():
    torch.set_num_threads(4)
    ck = torch.load(DEST/"edsr.pt",map_location=DEVICE,weights_only=True)
    net = EDSR().to(DEVICE)
    net.load_state_dict(ck["weights"])
    med,scaler = joblib.load(BASE/"preprocess.joblib")
    cols = list(med.index)
    d = reaches(["geometry","source_segment_id","basin_id","geometry_reversed_for_sampling","in_nepal",*cols])
    d = d[d.in_nepal].set_index("source_segment_id")
    z,edge = sample(net.eval(),d)
    np.savez_compressed(DEST/"samples.npz",ids=d.index.values,z=z,edge=edge,epoch=ck["epoch"])
    compare(d,z,edge,med,scaler)


def compare(d,z,edge,med,scaler):
    old = pd.read_parquet(BASE/"experimental.parquet").set_index("source_segment_id").loc[d.index]
    settings = json.loads((BASE/"selection.json").read_text())
    assert settings["selected"] == {"head":"RF","power":"RF","class":"Boost"}
    threshold = settings["thresholds"]["Boost"]
    forest,_ = joblib.load(BASE/"RF.joblib")
    _,boost = joblib.load(BASE/"Boost.joblib")
    result = old[["basin_id","split","nepal_rank"]].copy()
    result["tile_edge"] = edge
    if not np.isfinite(z[:,:,:3]).all():
        raise ValueError("Incomplete terrain coverage")
    for i,method in enumerate(["original","bicubic","edsr","test_bicubic","test_edsr"]):
        features = d[med.index].copy()
        valid = np.isfinite(z[:,:,i]).all(axis=1)
        terrain = z[valid,:,i]
        features = features.loc[valid]
        features["terrain_mean_m"] = terrain.mean(1)
        features["terrain_std_m"] = terrain.std(1)
        if i==0:
            np.testing.assert_allclose(features.terrain_std_m,d.terrain_std_m,atol=.001)
            # Preserve original rounding at tree split boundaries.
            features = d[med.index]
        x = scaler.transform(np.log1p(features.clip(lower=0)).fillna(med))
        head = np.maximum(0,np.expm1(np.log1p(3*features.terrain_std_m)+forest.predict(x)))
        score = boost.predict_proba(x)[:,1]
        for key,val in [("head_m",head),("power_kw",9.81*head*features.discharge_mean_m3s),("score",score)]:
            result.loc[valid,method+"_"+key] = val
            if i==0:
                np.testing.assert_allclose(val,old["proxy_"+key],rtol=1e-6)
        result.loc[valid,method+"_drop_m"] = terrain[:,0]-terrain[:,-1]
    report = []
    for method in ["bicubic","edsr","test_bicubic","test_edsr"]:
        v = result[method+"_score"].notna()
        info = dict(method=method,n=int(v.sum()))
        for key in ["head_m","power_kw","score","drop_m"]:
            delta = result[method+"_"+key]-result["original_"+key]
            result[method+"_change_"+key] = delta
            info[key+"_mean_change"] = delta.mean()
            info[key+"_mean_abs_change"] = delta.abs().mean()
            info[key+"_median_abs_change"] = delta.abs().median()
        before = result.original_score[v]>=threshold
        after = result[method+"_score"][v]>=threshold
        info.update(gained=int((~before&after).sum()),lost=int((before&~after).sum()))
        report.append(info)
    result["edsr_rank"] = result.sort_index().edsr_score.rank(ascending=False,method="first")
    result.to_csv(DEST/"reach_comparison.csv")
    context = pd.read_parquet(OUT/"reaches.parquet",columns=[
        "source_segment_id","discharge_mean_m3s","orientation_unverified","length_m"])
    audit = result.join(context.set_index("source_segment_id"),validate="one_to_one")
    audit["absolute_change_kw"] = audit.edsr_change_power_kw.abs()
    audit["class_changed"] = (audit.edsr_score>=threshold)!=(audit.original_score>=threshold)
    audit["top100_changed"] = (audit.edsr_rank<=100)!=(audit.nepal_rank<=100)
    audit["largest_1pct"] = audit.absolute_change_kw>=audit.absolute_change_kw.quantile(.99)
    review = audit[audit.class_changed | audit.top100_changed | audit.largest_1pct]
    review.sort_values("absolute_change_kw",ascending=False).to_csv(DEST/"review.csv")
    pd.DataFrame(report).to_csv(DEST/"summary.csv",index=False)
    print(pd.DataFrame(report).round(4).to_string(index=False))


if __name__=="__main__":
    run()
