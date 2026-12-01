"""
Diagnose the frozen GNN checkpoint on validation and test data.
"""
import torch
import numpy as np
import pandas as pd
import json
from pathlib import Path
from nepal_data.acquire import DATA
from nepal_data.model_adapter import architecture, SCHEMA
from model_integration.train import load_graphs

OUTPUT_DIR = DATA / "processed/benchmark/gnn_diagnosis"
OUTPUT_DIR.mkdir(exist_ok=True)

# Load frozen GNN
CHECKPOINT = DATA / 'processed/phase3/best.pt'
saved = torch.load(CHECKPOINT, map_location='cpu', weights_only=True)
meta = saved['metadata']

model = architecture(num_outputs=5)
model.load_state_dict(saved['weights'])
model.eval()

# Load data
data, manifest = load_graphs()
scales = torch.tensor(meta['target_scales'], dtype=torch.float32)

print("=" * 60)
print("FROZEN GNN DIAGNOSIS")
print("=" * 60)
print(f"Checkpoint: epoch={meta.get('epoch')}, val_loss={meta.get('val_loss'):.6f}")
print(f"Target scales: {meta.get('target_scales')}")
print(f"Schema: {meta.get('schema')}")

# Run inference on all data
with torch.no_grad():
    pred = model(data, data.terrain)

pred_physical = pred * scales
y = data.y

# Split masks
train_mask = data.train_mask.numpy()
val_mask = data.val_mask.numpy()
test_mask = data.test_mask.numpy()

basin_ids = data.basin_id if hasattr(data, 'basin_id') else np.array([data[i].basin_id for i in range(data.num_graphs) for _ in range(data.ptr[i+1].item() - data.ptr[i].item())])

# Helper to get basin array for each node
def get_basin_array(data):
    """Get basin ID for each node in the batch."""
    basins = []
    for i in range(data.num_graphs):
        start = data.ptr[i].item()
        end = data.ptr[i+1].item()
        basin = data.basin_id[i] if hasattr(data, 'basin_id') else f"graph_{i}"
        basins.extend([basin] * (end - start))
    return np.array(basins)

basin_array = get_basin_array(data)

# 1. Suitability diagnosis
print("\n" + "=" * 60)
print("1. SUITABILITY DIAGNOSIS")
print("=" * 60)

suit_pred = pred_physical[:, 4].numpy()
suit_true = y[:, 4].numpy()

for split_name, mask in [('train', train_mask), ('val', val_mask), ('test', test_mask)]:
    split_pred = suit_pred[mask]
    split_true = suit_true[mask]
    split_basins = basin_array[mask]
    
    valid = np.isfinite(split_true)
    if not valid.any():
        print(f"  {split_name}: No valid labels")
        continue
    
    pos = split_true[valid] == 1
    neg = split_true[valid] == 0
    
    print(f"  {split_name}: n={valid.sum()}, pos={pos.sum()}, neg={neg.sum()}, prev={pos.mean():.3f}")
    print(f"    Score range: [{split_pred[valid].min():.4f}, {split_pred[valid].max():.4f}]")
    print(f"    Pos score range: [{split_pred[valid][pos].min():.4f}, {split_pred[valid][pos].max():.4f}]")
    print(f"    Neg score range: [{split_pred[valid][neg].min():.4f}, {split_pred[valid][neg].max():.4f}]")
    print(f"    Mean pos score: {split_pred[valid][pos].mean():.4f}")
    print(f"    Mean neg score: {split_pred[valid][neg].mean():.4f}")
    print(f"    Score separation (pos - neg mean): {split_pred[valid][pos].mean() - split_pred[valid][neg].mean():.4f}")
    
    # AUC
    from sklearn.metrics import roc_auc_score
    if pos.any() and neg.any():
        auc = roc_auc_score(split_true[valid], split_pred[valid])
        print(f"    ROC-AUC: {auc:.4f}")

# 2. Head and Power errors by basin, flow, head
print("\n" + "=" * 60)
print("2. HEAD & POWER ERRORS BY BASIN / FLOW / HEAD")
print("=" * 60)

head_pred = pred_physical[:, 0].numpy()
head_true = y[:, 0].numpy()
power_pred = pred_physical[:, 3].numpy()
power_true = y[:, 3].numpy()

# Features for flow/head ranges
x = data.x.numpy()
log_discharge = x[:, 2]  # log1p_modeled_mean_m3s
discharge = np.expm1(log_discharge)

for split_name, mask in [('val', val_mask), ('test', test_mask)]:
    print(f"\n  {split_name.upper()} SPLIT:")
    hp = head_pred[mask]
    ht = head_true[mask]
    pp = power_pred[mask]
    pt = power_true[mask]
    bs = basin_array[mask]
    dis = discharge[mask]
    
    valid_h = np.isfinite(ht) & np.isfinite(hp)
    valid_p = np.isfinite(pt) & np.isfinite(pp)
    
    print(f"    Head: {valid_h.sum()} valid, MAE={np.mean(np.abs(hp[valid_h] - ht[valid_h])):.1f}")
    print(f"    Power: {valid_p.sum()} valid, MAE={np.mean(np.abs(pp[valid_p] - pt[valid_p])):.1f}")
    
    # By basin (top 10 by count)
    if valid_h.any():
        basin_errors = []
        for basin in np.unique(bs[valid_h]):
            bm = (bs == basin) & valid_h
            if bm.sum() > 10:  # min samples
                basin_errors.append({
                    'basin': basin,
                    'n': int(bm.sum()),
                    'head_mae': float(np.mean(np.abs(hp[bm] - ht[bm]))),
                    'power_mae': float(np.mean(np.abs(pp[bm] - pt[bm]))) if valid_p[bm].any() else np.nan,
                    'mean_head': float(ht[bm].mean()),
                    'mean_dis': float(dis[bm].mean())
                })
        
        basin_errors.sort(key=lambda x: x['n'], reverse=True)
        print(f"    Top 10 basins by head MAE:")
        for be in basin_errors[:10]:
            print(f"      {be['basin']}: n={be['n']}, head_MAE={be['head_mae']:.1f}, power_MAE={be['power_mae']:.1f}, mean_H={be['mean_head']:.1f}, mean_Q={be['mean_dis']:.2f}")

# 3. Error distribution by flow and head quantiles
print("\n" + "=" * 60)
print("3. ERRORS BY FLOW AND HEAD QUANTILES (TEST)")
print("=" * 60)

mask = test_mask
hp = head_pred[mask]
ht = head_true[mask]
pp = power_pred[mask]
pt = power_true[mask]
dis = discharge[mask]

valid_h = np.isfinite(ht) & np.isfinite(hp)
valid_p = np.isfinite(pt) & np.isfinite(pp)

# Flow quantiles
print("\n  By discharge quantile (test):")
for q in [0, 0.25, 0.5, 0.75]:
    if q == 0:
        bm = dis[valid_h] <= np.quantile(dis[valid_h], 0.25)
    elif q == 0.75:
        bm = dis[valid_h] > np.quantile(dis[valid_h], 0.75)
    else:
        bm = (dis[valid_h] > np.quantile(dis[valid_h], q)) & (dis[valid_h] <= np.quantile(dis[valid_h], q + 0.25))
    if bm.any():
        print(f"    Q {q:.0%}-{q+0.25:.0%}: n={bm.sum()}, head_MAE={np.mean(np.abs(hp[valid_h][bm] - ht[valid_h][bm])):.1f}, power_MAE={np.mean(np.abs(pp[valid_p][bm] - pt[valid_p][bm])):.1f}")

# Head quantiles
print("\n  By head quantile (test):")
for q in [0, 0.25, 0.5, 0.75]:
    if q == 0:
        bm = ht[valid_h] <= np.quantile(ht[valid_h], 0.25)
    elif q == 0.75:
        bm = ht[valid_h] > np.quantile(ht[valid_h], 0.75)
    else:
        bm = (ht[valid_h] > np.quantile(ht[valid_h], q)) & (ht[valid_h] <= np.quantile(ht[valid_h], q + 0.25))
    if bm.any():
        print(f"    H {q:.0%}-{q+0.25:.0%}: n={bm.sum()}, head_MAE={np.mean(np.abs(hp[valid_h][bm] - ht[valid_h][bm])):.1f}, power_MAE={np.mean(np.abs(pp[valid_p][bm] - pt[valid_p][bm])):.1f}")

# 4. Output order, scaling, units verification
print("\n" + "=" * 60)
print("4. OUTPUT ORDER, SCALING, UNITS VERIFICATION")
print("=" * 60)

print(f"  Target scales: {scales.numpy()}")
print(f"  Schema: {meta.get('schema')}")
print(f"  Output order (v2): [gross_head_m, net_head_m, capacity_kw, power_kw, suitability]")

# Check a few samples
print("\n  Sample predictions vs targets (test):")
for i in np.where(test_mask)[0][:5]:
    print(f"    Reach: head_true={y[i,0]:.1f}, head_pred={pred_physical[i,0]:.1f}, power_true={y[i,3]:.1f}, power_pred={pred_physical[i,3]:.1f}, suit_true={y[i,4]:.1f}, suit_pred={pred_physical[i,4]:.4f}")

# 5. Net head and capacity check (should be NaN in targets)
print("\n  Net head (target 1) and capacity (target 2) in targets:")
print(f"    Net head finite in train: {np.isfinite(y[train_mask, 1]).sum()}")
print(f"    Capacity finite in train: {np.isfinite(y[train_mask, 2]).sum()}")
print(f"    Net head pred range (test): [{pred_physical[test_mask, 1].min():.1f}, {pred_physical[test_mask, 1].max():.1f}]")
print(f"    Capacity pred range (test): [{pred_physical[test_mask, 2].min():.1f}, {pred_physical[test_mask, 2].max():.1f}]")

# 6. Prediction clustering
print("\n" + "=" * 60)
print("5. PREDICTION CLUSTERING")
print("=" * 60)

for split_name, mask in [('train', train_mask), ('val', val_mask), ('test', test_mask)]:
    hp = head_pred[mask]
    pp = power_pred[mask]
    valid = np.isfinite(hp) & np.isfinite(pp)
    print(f"  {split_name}: head range [{hp[valid].min():.1f}, {hp[valid].max():.1f}], power range [{pp[valid].min():.1f}, {pp[valid].max():.1f}]")
    print(f"    head std: {hp[valid].std():.1f}, power std: {pp[valid].std():.1f}")

# Save diagnosis summary
diagnosis = {
    'checkpoint': {
        'epoch': meta.get('epoch'),
        'val_loss': meta.get('val_loss'),
        'target_scales': meta.get('target_scales')
    },
    'suitability_diagnosis': {
        'test_score_range': [float(suit_pred[test_mask & np.isfinite(suit_true)].min()), float(suit_pred[test_mask & np.isfinite(suit_true)].max())],
        'test_auc': float(roc_auc_score(suit_true[test_mask & np.isfinite(suit_true)], suit_pred[test_mask & np.isfinite(suit_true)])),
        'all_scores_below_threshold': bool((suit_pred[test_mask & np.isfinite(suit_true)] < 0.5).all())
    },
    'head_power_by_basin': basin_errors[:20] if 'basin_errors' in locals() else [],
}

with open(OUTPUT_DIR / "diagnosis.json", "w") as f:
    json.dump(diagnosis, f, indent=2, default=str)

print("\n" + "=" * 60)
print("DIAGNOSIS COMPLETE")
print("=" * 60)

