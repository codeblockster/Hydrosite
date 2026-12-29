import argparse
import json
import numpy as np
import torch
from torch_geometric.data import Data, Batch
from nepal_data.model_adapter import SCHEMA, architecture, require_training_labels
from .common import OUT, GRAPHS, WORK, CHECKPOINT, atomic

def load_graphs(reviewed=False):
    directory = WORK/"split" if reviewed else GRAPHS
    manifest_path=(WORK if reviewed else OUT)/"split_manifest.json"
    manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    assigned={b:k for k in ("train","val","test") for b in manifest.get(k+"_basins",[])}
    if len(assigned)!=sum(len(manifest.get(k+"_basins",[])) for k in ("train","val","test")):
        raise ValueError("Basin assigned more than once")
    graphs=[]
    if reviewed and not assigned:
        raise ValueError("Reviewed basin splits required")
    for path in sorted(directory.glob("*.npz")):
        with np.load(path,allow_pickle=False) as f:
            # Skip string arrays that can't be converted to tensors
            data_dict = {k: torch.from_numpy(f[k]) for k in f.files 
                        if f[k].dtype.kind not in ('U', 'S', 'O')}
        data=Data(**data_dict)
        for split in ("train","val","test"):
            mask=data[split+"_mask"]
            if (mask & ~data.label_mask).any() or (mask.any() and assigned.get(path.stem)!=split):
                raise ValueError("Mask differs from split manifest")
        data.basin_id=path.stem
        graphs.append(data)
    return Batch.from_data_list(graphs),manifest

def target_scales(y, schema_version):
    """
    Compute target-specific scaling factors.
    
    Args:
        y: Target array (n, num_targets)
        schema_version: Schema identifier
    
    Returns:
        List of scale factors per target
    """
    values = np.nanmax(np.abs(y), axis=0)
    
    if schema_version == 'hydrosite-reach-v2':
        # v2: 5 targets [gross_head_m, net_head_m, capacity_kw, power_kw, suitability]
        # Keep suitability (classification) unscaled
        values[4] = 1.0
        # For unavailable targets (all NaN), set scale to 1.0
        for i in [1, 2]:  # net_head_m, capacity_kw
            if not np.isfinite(values[i]):
                values[i] = 1.0
    elif schema_version == 'hydrosite-reach-v1':
        # v1: 3 targets [head_m, power_kw, feasibility]
        # Keep feasibility (classification) unscaled
        values[2] = 1.0
    else:
        raise ValueError(f"Unknown schema: {schema_version}")
    
    # Replace any remaining non-finite with 1.0
    values = np.where(np.isfinite(values), values, 1.0)
    
    return np.maximum(values, 1).tolist()

def train(dry_run=False, epochs=100, schema_version=None, reviewed=False):
    """
    Train the model on labeled graph data.
    
    Args:
        dry_run: If True, only validate forward pass without training
        epochs: Number of training epochs
        schema_version: Override schema version (default: use SCHEMA from model_adapter)
    
    Returns:
        Training metadata dictionary
    """
    torch.set_num_threads(4)
    torch.manual_seed(42)
    data, manifest = load_graphs(reviewed=reviewed)
    
    # Infer schema from data shape if not specified
    if schema_version is None:
        num_targets = data.y.shape[1]
        if num_targets == 5:
            schema_version = 'hydrosite-reach-v2'
        elif num_targets == 3:
            schema_version = 'hydrosite-reach-v1'
        else:
            raise ValueError(f"Cannot infer schema from {num_targets} targets")
    
    # Validate schema matches data
    expected_targets = 5 if schema_version == 'hydrosite-reach-v2' else 3
    if data.y.shape[1] != expected_targets:
        raise ValueError(f"Schema {schema_version} expects {expected_targets} targets, got {data.y.shape[1]}")
    
    model = architecture(num_outputs=expected_targets)
    meta = dict(
        schema=schema_version,
        independently_validated=False,
        epoch=None,
        val_loss=None,
        target_scales=None,
        train_basins=manifest.get("train_basins", []),
        val_basins=manifest.get("val_basins", []),
        test_basins=manifest.get("test_basins", []),
    )
    
    if dry_run:
        with torch.no_grad():
            model.eval()
            out = model(data, data.terrain)
            if out.shape != data.y.shape or not torch.isfinite(out).all():
                raise ValueError("Forward contract failed")
        return dict(
            **meta,
            graphs=data.num_graphs,
            rows=data.num_nodes,
            labels=int(data.label_mask.sum()),
            gradient_steps=0
        )
    
    require_training_labels(data)
    meta["target_scales"] = target_scales(data.y[data.train_mask].numpy(), schema_version)
    target = data.y / torch.tensor(meta["target_scales"])
    optimizer = torch.optim.Adam(model.parameters(), lr=.001)
    best = float("inf")
    
    for epoch in range(1, epochs+1):
        model.train()
        optimizer.zero_grad()
        prediction = model(data, data.terrain)
        use = data.train_mask[:, None] & target.isfinite()
        loss = (prediction[use] - target[use]).square().mean()
        loss.backward()
        optimizer.step()
        
        model.eval()
        with torch.no_grad():
            use = data.val_mask[:, None] & target.isfinite()
            val = (model(data, data.terrain)[use] - target[use]).square().mean().item()
        
        if val < best:
            best = val
            meta.update(epoch=epoch, val_loss=val)
            with atomic(WORK/"reviewed.pt" if reviewed else CHECKPOINT) as p:
                torch.save(dict(metadata=meta, weights=model.state_dict()), p)
    
    if not np.isfinite(best):
        raise ValueError("No valid validation loss")
    return meta

def checkpoint(path=CHECKPOINT, validated=False):
    """
    Load a trained checkpoint with validation.
    
    Args:
        path: Path to checkpoint file
        validated: If True, require independently_validated flag
    
    Returns:
        (model, metadata) tuple
    """
    saved = torch.load(path, map_location="cpu", weights_only=True)
    meta = saved["metadata"]
    schema = meta.get("schema")
    scales = np.asarray(meta.get("target_scales"), dtype=float)
    
    # Schema-specific validation
    if schema == 'hydrosite-reach-v2':
        expected_shape = (5,)
        classification_idx = 4
    elif schema == 'hydrosite-reach-v1':
        expected_shape = (3,)
        classification_idx = 2
    else:
        raise ValueError(f"Unknown schema: {schema}")
    
    if scales.shape != expected_shape:
        raise ValueError(f"Expected {expected_shape} scales for {schema}, got {scales.shape}")
    if not np.isfinite(scales).all():
        raise ValueError("Non-finite scale factors")
    if (scales <= 0).any():
        raise ValueError("Non-positive scale factors")
    if scales[classification_idx] != 1:
        raise ValueError(f"Classification target scale must be 1, got {scales[classification_idx]}")
    
    if validated and meta.get("independently_validated") is not True:
        raise ValueError("Independent validation required")
    
    num_outputs = expected_shape[0]
    model = architecture(num_outputs=num_outputs)
    model.load_state_dict(saved["weights"])
    return model.eval(), meta

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Validate forward pass only")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs")
    parser.add_argument("--schema", choices=['hydrosite-reach-v1', 'hydrosite-reach-v2'],
                       help="Force specific schema version")
    parser.add_argument("--reviewed", action="store_true", help="Use separately reviewed plant graphs")
    args=parser.parse_args()
    print(json.dumps(train(args.dry_run, args.epochs, args.schema, args.reviewed), indent=2))
