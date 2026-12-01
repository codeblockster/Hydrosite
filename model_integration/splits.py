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
    components=[sorted(set(group)&set(eligible)) for group in nx.connected_components(graph)]
    if len(components)<3: raise ValueError("Need three independent labeled basin components")
    rng=np.random.default_rng(seed)
    rng.shuffle(components)
    components.sort(key=len,reverse=True)
    groups=[[],[],[]]
    for i,component in enumerate(components):
        deficit=np.asarray(ratios)*len(eligible)-np.array(list(map(len,groups)))
        if len(components)-i==sum(not g for g in groups):
            deficit[[bool(g) for g in groups]]=-np.inf
        groups[int(deficit.argmax())].extend(component)
    return dict(zip(("train","val","test"),groups))

def split(ratios=(.6,.2,.2),seed=42):
    file=OUT/"verified_plants.parquet"
    if not file.exists():
        write_json(OUT/"split_manifest.json",dict(train=[],val=[],test=[],label_counts={},status="awaiting_verified_labels"))
        return
    plants=pd.read_parquet(file)
    eligible=set(plants.loc[plants.label_role!="excluded","basin_id"])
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
    write_json(OUT/"split_manifest.json",dict(**groups,label_counts=counts,positive_counts=plants[plants.label_role=="positive"].groupby("basin_id").size().to_dict(),shared_l12_across_splits=0,seed=seed,ratios=ratios))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--ratios",nargs=3,type=float,default=(.6,.2,.2))
    parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args()
    split(args.ratios,args.seed)
