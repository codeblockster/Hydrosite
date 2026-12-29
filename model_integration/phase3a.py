"""Phase 3A: experimental proxy benchmark. Run with python -m model_integration.phase3a."""
import os
os.environ.setdefault("OMP_NUM_THREADS","4")
import json
import copy
import hashlib
import joblib
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch_geometric.nn import GATv2Conv
from sklearn.ensemble import (RandomForestClassifier, RandomForestRegressor,
                              HistGradientBoostingRegressor, HistGradientBoostingClassifier)
from sklearn.metrics import balanced_accuracy_score, f1_score, roc_auc_score, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
from .common import OUT, WORK, GRAPHS

DEST = WORK/"phase3a"
FEATURES = ["length_m","drainage_area_km2","discharge_mean_m3s","ORD_STRA",
            "terrain_mean_m","terrain_std_m","dis_m3_pmn","dis_m3_pmx","run_mm_cyr",
            "for_pc_cse","pac_pc_cse","rdd_mk_cav","ppd_pk_cav"]


class RiverNet(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(len(FEATURES),width),nn.SiLU(),nn.Linear(width,width))
        self.attention = GATv2Conv(width,width//2,heads=2)
        self.head = nn.Sequential(nn.Linear(width*2,width),nn.SiLU(),nn.Linear(width,2))

    def forward(self,x,edges):
        h = self.encoder(x)
        return self.head(torch.cat((h,self.attention(h,edges)),dim=1))


def dataset():
    split = pd.read_csv(WORK/"proposed_proxy_split.csv")
    r = pd.read_parquet(OUT/"reaches.parquet",columns=["source_segment_id","NEXT_DOWN","basin_id","HYBAS_L12",*FEATURES])
    df = r.merge(split,validate="1:1",how="left")
    if df.split.isna().any() or any(df.groupby(k).split.nunique().max()>1 for k in ["basin_id","HYBAS_L12"]):
        raise ValueError("Incomplete or shared basin/catchment")
    labels = []
    for path in sorted(GRAPHS.glob("*.npz")):
        with np.load(path,allow_pickle=False) as g:
            labels.append(pd.DataFrame(g["y"][:,[0,3,4]],index=g["source_segment_id"],columns=["head","power","label"]))
    df = df.join(pd.concat(labels),on="source_segment_id",validate="1:1")
    if not np.allclose(df.power,df["head"]*df.discharge_mean_m3s*9.81,equal_nan=True,rtol=.001):
        raise ValueError("Unexpected power target")
    down = pd.Index(df.source_segment_id).get_indexer(df.NEXT_DOWN)
    src = np.flatnonzero(down>=0)
    edges = np.stack([src,down[src]])
    if (df.split.values[src]!=df.split.values[down[src]]).any():
        raise ValueError("Cross-split river edge")
    return df, edges


def fit_graph(x,edges,d,offset,width,lr,seed):
    torch.manual_seed(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    net = RiverNet(width).to(device)
    opt = torch.optim.AdamW(net.parameters(),lr=lr,weight_decay=.001)
    tensors = []
    for split in ("train","val","test"):
        idx = np.flatnonzero(d.split.eq(split))
        remap = np.full(len(d),-1)
        remap[idx] = np.arange(len(idx))
        e = remap[edges[:,remap[edges[0]]>=0]]
        tensors.append((torch.tensor(x[idx],dtype=torch.float32,device=device),
                        torch.tensor(e,dtype=torch.long,device=device)))
    y = np.stack([np.log1p(d["head"])-offset,d.label],axis=1)
    targets = [torch.tensor(y[d.split==s],dtype=torch.float32,device=device) for s in ("train","val")]
    def loss(pred,t):
        a,b = t.isfinite().T
        return (nn.functional.smooth_l1_loss(pred[a,0],t[a,0],beta=.2)
                +nn.functional.binary_cross_entropy_with_logits(pred[b,1],t[b,1]))
    best = float("inf")
    history = []
    for epoch in range(1,1501):
        net.train()
        opt.zero_grad()
        train_loss = loss(net(*tensors[0]),targets[0])
        train_loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(),2.)
        opt.step()
        if epoch%5:
            continue
        net.eval()
        with torch.no_grad():
            val = loss(net(*tensors[1]),targets[1]).item()
        history.append((epoch,train_loss.item(),val))
        if val < best-1e-5:
            best,chosen,state = val,epoch,copy.deepcopy(net.state_dict())
        if epoch%100==0:
            print(width,epoch,round(val,5),chosen,flush=True)
        if epoch-chosen>=150:
            break
    pd.DataFrame(history,columns=["epoch","training","validation"]).to_csv(DEST/f"history_{width}.csv",index=False)
    net.load_state_dict(state)
    torch.save(dict(weights=net.cpu().state_dict(),width=width,epoch=chosen,seed=seed,lr=lr,
                    independently_validated=False,features=FEATURES),DEST/f"gat_{width}.pt")
    net.to(device).eval()
    with torch.no_grad():
        out = np.zeros((len(d),2))
        for split,t in zip(("val","test"),tensors[1:]):
            pred = net(*t)
            out[d.split==split,0] = pred[:,0].cpu().numpy()
            out[d.split==split,1] = pred[:,1].sigmoid().cpu().numpy()
    return out,chosen


def run():
    DEST.mkdir(exist_ok=True)
    torch.set_num_threads(4)
    d,edges = dataset()
    train = d.split.eq("train")
    raw = np.log1p(d[FEATURES].clip(lower=0))
    med = raw[train].median()
    raw = raw.fillna(med)
    scaler = StandardScaler().fit(raw[train])
    x = scaler.transform(raw)
    joblib.dump((med,scaler),DEST/"preprocess.joblib")
    # Estimate terrain range as a learned correction to within-reach dispersion.
    offset = np.log1p(3*d.terrain_std_m.fillna(0).to_numpy())
    predictions = {}
    epochs = {}
    for w,lr in [(32,.006),(64,.003)]:
        name = f"GATv2_{w}"
        predictions[name],epochs[name] = fit_graph(x,edges,d,offset,w,lr,42)
    for name,reg,clf in [
        ("RF",RandomForestRegressor,RandomForestClassifier),
        ("Boost",HistGradientBoostingRegressor,HistGradientBoostingClassifier)]:
        kw = dict(n_estimators=240,min_samples_leaf=2,n_jobs=4) if name=="RF" else dict(max_iter=240,early_stopping=False,learning_rate=.07)
        a,b = train & d["head"].notna(), train & d.label.notna()
        model = reg(random_state=42,**kw).fit(x[a],np.log1p(d["head"][a])-offset[a])
        classifier = clf(random_state=42,**kw).fit(x[b],d.label[b])
        predictions[name] = np.column_stack([model.predict(x),classifier.predict_proba(x)[:,1]])
        joblib.dump((model,classifier),DEST/f"{name}.joblib",compress=3)
    evaluate(d,offset,predictions,epochs)


def evaluate(d,offset,predictions,epochs):
    rows = []
    export = d.loc[~d.split.eq("train"),["source_segment_id","split","basin_id","head","power","label"]].copy()
    v = (d.split=="val") & d.label.notna()
    thresholds = {}
    for name,(resid,score) in ((k,p.T) for k,p in predictions.items()):
        head = np.maximum(0,np.expm1(offset+resid))
        power = head*d.discharge_mean_m3s*9.81
        thresholds[name] = float(max(np.arange(.1,.91,.01),key=lambda t:balanced_accuracy_score(d.label[v],score[v]>=t)))
        for field,values in [("head",head),("power",power),("score",score)]:
            export[name+"_"+field] = np.asarray(values)[export.index]
    for split in ["val","test"]:
        for name,t in thresholds.items():
            f = export[export.split==split]
            c = f.dropna(subset=["label"])
            score = c[name+"_score"]
            row = dict(split=split,model=name,threshold=round(t,3),epoch=epochs.get(name),
                       balanced_accuracy=balanced_accuracy_score(c.label,score>=t),
                       f1=f1_score(c.label,score>=t),auc=roc_auc_score(c.label,score),
                       predicted_positive=int((score>=t).sum()),classification_n=len(c))
            for field in ["head","power"]:
                r = f.dropna(subset=[field])
                row[field+"_mae"] = mean_absolute_error(r[field],r[name+"_"+field])
                row[field+"_r2"] = r2_score(r[field],r[name+"_"+field])
            rows.append(row)
    report = pd.DataFrame(rows)
    val = report[report.split=="val"]
    selected = {task:val.loc[val[metric].idxmax() if task=="class" else val[metric].idxmin(),"model"]
                for task,metric in [("class","balanced_accuracy"),("head","head_mae"),("power","power_mae")]}
    (DEST/"selection.json").write_text(json.dumps(dict(selected=selected,thresholds=thresholds,
        epochs=epochs,independently_validated=False,split_sha256=hashlib.sha256(
        (WORK/"proposed_proxy_split.csv").read_bytes()).hexdigest()),indent=2))
    export.to_parquet(DEST/"predictions.parquet",index=False)
    report.to_csv(DEST/"metrics.csv",index=False)
    print(report.round(4).to_string(index=False),selected)


if __name__=="__main__":
    run()

