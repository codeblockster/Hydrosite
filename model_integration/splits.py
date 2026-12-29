import argparse
import networkx as nx
import numpy as np
import pandas as pd
from .common import OUT, WORK, atomic, reaches, write_json

def assign(partitions,owners,eligible,ratios=(.6,.2,.2),seed=42):
    if len(ratios)!=3 or min(ratios)<=0 or not np.isclose(sum(ratios),1):
        raise ValueError("Ratios must be three positive fractions summing to one")
    graph=nx.Graph()
    graph.add_nodes_from(eligible)
    # Bridge eligible basins even when their shared unit's owner has no label.
    for unit,group in partitions[partitions.basin_id.isin(eligible)].groupby("HYBAS_L12"):
        for basin in group.basin_id.unique():
            graph.add_edge(basin,owners[unit])
    components=sorted(sorted(set(group)&set(eligible)) for group in nx.connected_components(graph))
    if len(components)<3: raise ValueError("Need three independent labeled basin components")
    rng=np.random.default_rng(seed)
    rng.shuffle(components)
    sizes=partitions.basin_id.value_counts().to_dict()
    components.sort(key=lambda group:sum(sizes[b] for b in group),reverse=True)
    total=sum(sizes[b] for b in eligible)
    # Balance both reach counts and basin counts when large basins dominate.
    groups=[[],[],[]]
    for i,component in enumerate(components):
        deficit=np.asarray(ratios)*total-np.array([sum(sizes[b] for b in g) for g in groups])
        deficit += total * (np.asarray(ratios)-np.array(list(map(len,groups)))/len(eligible)) * .25
        if len(components)-i==sum(not g for g in groups):
            deficit[[bool(g) for g in groups]]=-np.inf
        groups[int(deficit.argmax())].extend(component)
    return dict(zip(("train","val","test"),groups))

def plan_proxy_split(ratios=(.6,.2,.2), seed=42):
    """Create a proposal only. Never reuse fitted weights for the new partition."""
    r=pd.read_parquet(OUT/"reaches.parquet",columns=["source_segment_id","basin_id","HYBAS_L12"])
    owners=pd.read_parquet(OUT/"catchments_assigned.parquet",columns=["basin_id","HYBAS_ID"]).set_index("HYBAS_ID").basin_id
    groups=assign(r,owners,set(r.basin_id),ratios,seed)
    r["split"]=r.basin_id.map({b:k for k,ids in groups.items() for b in ids})
    if r.isna().any().any() or r.groupby("HYBAS_L12").split.nunique().max()!=1:
        raise ValueError("Incomplete or overlapping catchment assignments")
    with atomic(WORK/"proposed_proxy_split.csv") as tmp:
        r.to_csv(tmp,index=False)
    print(r.groupby("split").agg({"source_segment_id":"size","basin_id":"nunique","HYBAS_L12":"nunique"}))

def split(ratios=(.6,.2,.2),seed=42):
    file=OUT/"verified_plants.parquet"
    if not file.exists():
        write_json(WORK/"split_manifest.json",dict(train=[],val=[],test=[],label_counts={},status="awaiting_verified_labels"))
        return
    plants=pd.read_parquet(file)
    plants=plants[(plants.review_status=="reviewed") & plants.snap_reach_id.notna() & (plants.label_role!="excluded")]
    eligible=set(plants.basin_id.dropna())
    r=reaches(["basin_id","HYBAS_L12","geometry"])
    owners=pd.read_parquet(OUT/"catchments_assigned.parquet",columns=["basin_id","HYBAS_ID"]).set_index("HYBAS_ID").basin_id
    groups=assign(r,owners,eligible,ratios,seed)
    units=[set(r.loc[r.basin_id.isin(ids),"HYBAS_L12"]) for ids in groups.values()]
    if any(units[i]&units[j] for i,j in [(0,1),(0,2),(1,2)]):raise ValueError("Cross-split catchment")
    counts={key:0 for key in groups}
    paths=list((WORK/"labeled").glob("*.npz"))
    if not eligible<=set(p.stem for p in paths):raise ValueError("Create labeled graphs first")
    for path in paths:
        with np.load(path,allow_pickle=False) as src: graph=dict(src)
        for key,ids in groups.items():
            graph[key+"_mask"]=graph["label_mask"] & (path.stem in ids)
            counts[key]+=int(graph[key+"_mask"].sum())
        with atomic(WORK/"split"/path.name) as tmp: np.savez_compressed(tmp,**graph)
    write_json(WORK/"split_manifest.json",dict(**{k+"_basins":v for k,v in groups.items()},label_counts=counts,positive_counts=plants[plants.label_role=="positive"].groupby("basin_id").size().to_dict(),shared_l12_across_splits=0,seed=seed,ratios=ratios))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--ratios",nargs=3,type=float,default=(.6,.2,.2))
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--plan-proxy",action="store_true")
    args=parser.parse_args()
    (plan_proxy_split if args.plan_proxy else split)(args.ratios,args.seed)
