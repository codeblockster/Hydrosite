"""Reach-as-node adapter to the existing GATv2 architecture; no training labels inferred."""
import argparse, json, importlib.util
import numpy as np
import pandas as pd
import geopandas as gpd
import torch
from torch_geometric.data import Data
from nepal_data.acquire import ROOT, DATA

SCHEMA='hydrosite-reach-v2'
SCHEMA_V1='hydrosite-reach-v1'  # Legacy 3-target schema
FEATURES=['log1p_length_m','log1p_drainage_km2','log1p_modeled_mean_m3s','strahler_order_div10']
TERRAIN=['terrain_min_m','terrain_max_m','terrain_mean_m','terrain_std_m']

# Target definitions for v2 schema (5 targets)
TARGET_NAMES = ['gross_head_m', 'net_head_m', 'installed_capacity_kw', 'theoretical_power_kw', 'suitability']
TARGET_TYPES = ['regression', 'regression', 'regression', 'regression', 'classification']
TARGET_UNITS = ['m', 'm', 'kW', 'kW', 'unitless']
NUM_TARGETS = 5

def masked(values):
    missing=~np.isfinite(values)
    # Zero is a computational placeholder ONLY; adjacent missingness channels identify it.
    return np.concatenate([np.where(missing,0,values),missing.astype(float)],axis=1).astype('float32')

def make_graph(frame, schema_version=SCHEMA):
    """
    Create graph data structure from reach dataframe.
    
    Args:
        frame: GeoDataFrame with reach attributes
        schema_version: 'hydrosite-reach-v1' (3 targets) or 'hydrosite-reach-v2' (5 targets)
    
    Returns:
        (Data, terrain_tensor, ordered_dataframe)
    """
    r=frame.sort_values('source_segment_id').reset_index(drop=True)
    ids=r.source_segment_id.to_numpy(dtype='int64',copy=True);lookup={int(v):i for i,v in enumerate(ids)}
    edges=[(i,lookup[int(v)]) for i,v in enumerate(r.NEXT_DOWN) if int(v) in lookup]
    edge_index=np.array(edges,dtype='int64').T.reshape(2,-1)
    raw=np.column_stack([np.log1p(r.length_m),np.log1p(r.drainage_area_km2),np.log1p(r.discharge_mean_m3s),r.ORD_STRA/10])
    terrain=masked(r[TERRAIN].to_numpy(dtype=float)/1000)
    source=edge_index[0];slopes=r.slope.to_numpy()[source]
    edge_attr=np.column_stack([np.log1p(r.length_m.to_numpy()[source]),np.nan_to_num(slopes,nan=0),~np.isfinite(slopes)]).astype('float32')
    data=Data(x=torch.from_numpy(masked(raw)),edge_index=torch.from_numpy(edge_index),edge_attr=torch.from_numpy(edge_attr))
    data.source_segment_id=torch.from_numpy(ids)
    
    # Schema-specific target initialization
    num_targets = NUM_TARGETS if schema_version == SCHEMA else 3
    data.y=torch.full((len(r), num_targets),float('nan'))
    
    for name in ['train_mask','val_mask','test_mask','label_mask']:setattr(data,name,torch.zeros(len(r),dtype=torch.bool))
    return data,torch.from_numpy(terrain),r

def architecture(num_outputs=NUM_TARGETS):
    """
    Load the GATv2 architecture with configurable output dimension.
    
    Args:
        num_outputs: Number of target outputs (3 for v1, 5 for v2)
    """
    spec=importlib.util.spec_from_file_location('hydrosite_legacy_architecture',ROOT/'RiverGraph/hdx_gatv2_hydropower.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.MultimodalHydropowerModel(
        gnn_in_channels=8,
        terrain_in_channels=8,
        hidden=32,
        edge_dim=3,
        num_outputs=num_outputs
    )

def require_training_labels(data):
    if not data.train_mask.any() or not data.val_mask.any() or not data.test_mask.any():
        raise ValueError('Independent reviewed labels and disjoint train/validation/test masks required; reference plants are not suitability labels.')
    if (data.train_mask&data.val_mask).any() or (data.train_mask&data.test_mask).any() or (data.val_mask&data.test_mask).any():raise ValueError('Overlapping evaluation masks')

def export_physical_predictions(frame, predictions, checkpoint_metadata):
    """
    Export predictions with proper scaling and validation.
    
    Supports both v1 (3 targets) and v2 (5 targets) schemas.
    """
    schema = checkpoint_metadata.get('schema')
    if schema not in [SCHEMA, SCHEMA_V1]:
        raise ValueError(f'Unknown schema: {schema}')
    if checkpoint_metadata.get('independently_validated') is not True:
        raise ValueError('Validated checkpoint required to export physical predictions')
    
    p = np.asarray(predictions)
    scales = np.asarray(checkpoint_metadata['target_scales'], dtype=float)
    
    # Schema-specific validation
    if schema == SCHEMA_V1:
        expected_shape = (len(frame), 3)
        if p.shape != expected_shape or not np.isfinite(p).all():
            raise ValueError('Prediction/segment mapping mismatch')
        if scales.shape != (3,) or (scales <= 0).any():
            raise ValueError('Invalid physical-unit scales')
        
        result = frame[['source_segment_id']].copy()
        result[['head_m', 'power_kw', 'feasibility']] = p * scales
        
    elif schema == SCHEMA:
        expected_shape = (len(frame), NUM_TARGETS)
        if p.shape != expected_shape:
            raise ValueError(f'Prediction shape {p.shape} != expected {expected_shape}')
        if scales.shape != (NUM_TARGETS,) or (scales[:4] <= 0).any():
            raise ValueError('Invalid physical-unit scales')
        
        result = frame[['source_segment_id']].copy()
        scaled = p * scales
        result['gross_head_m'] = scaled[:, 0]
        result['net_head_m'] = scaled[:, 1]
        result['installed_capacity_kw'] = scaled[:, 2]
        result['theoretical_power_kw'] = scaled[:, 3]
        result['suitability'] = scaled[:, 4]  # Classification logit/probability
        
        # Validate regression outputs are finite
        if not np.isfinite(scaled[:, :4]).all():
            raise ValueError('Non-finite regression predictions')
    
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--basin')
    parser.add_argument('--smoke',action='store_true')
    parser.add_argument('--schema', default=SCHEMA, choices=[SCHEMA, SCHEMA_V1], 
                       help='Target schema version')
    args=parser.parse_args()
    
    r=gpd.read_parquet(DATA/'processed/reaches.parquet')
    if args.basin:r=r[r.basin_id.eq(args.basin)]
    if r.empty:raise ValueError('Unknown/empty basin')
    
    graphs=DATA/'processed/graphs';graphs.mkdir(exist_ok=True)
    num_targets = NUM_TARGETS if args.schema == SCHEMA else 3
    
    for bid,part in r.groupby('basin_id'):
        d,t,ordered=make_graph(part, schema_version=args.schema)
        np.savez_compressed(
            graphs/(bid+'.npz'),
            source_segment_id=d.source_segment_id.numpy(),
            x=d.x.numpy(),
            terrain=t.numpy(),
            edge_index=d.edge_index.numpy(),
            edge_attr=d.edge_attr.numpy(),
            y=d.y.numpy(),
            label_mask=d.label_mask.numpy(),
            train_mask=d.train_mask.numpy(),
            val_mask=d.val_mask.numpy(),
            test_mask=d.test_mask.numpy()
        )
    
    # Build schema report
    if args.schema == SCHEMA:
        target_info = {
            'names': TARGET_NAMES,
            'types': TARGET_TYPES,
            'units': TARGET_UNITS,
            'count': NUM_TARGETS
        }
    else:
        target_info = {
            'names': ['head_m', 'power_kw', 'feasibility'],
            'types': ['regression', 'regression', 'classification'],
            'units': ['m', 'kW', 'unitless'],
            'count': 3
        }
    
    report={
        'schema': args.schema,
        'node_semantics': 'one source river reach per node',
        'x_features': FEATURES+['missing_'+x for x in FEATURES],
        'terrain_features': TERRAIN+['missing_'+x for x in TERRAIN],
        'terrain_scale': 1000,
        'edge_features': ['log1p_source_length_m','signed_source_drop_div_length','slope_missing'],
        'targets': target_info,
        'labels': 0,
        'trained': False,
        'legacy_weights_compatible': False
    }
    
    if args.smoke:
        torch.manual_seed(7);torch.set_num_threads(4)
        model=architecture(num_outputs=num_targets).eval()
        d,t,_=make_graph(r, schema_version=args.schema)
        with torch.no_grad():pred=model(d,t)
        assert pred.shape==(len(r), num_targets) and torch.isfinite(pred).all()
        report['untrained_forward_smoke']={
            'rows': len(r),
            'output_shape': list(pred.shape),
            'finite': True,
            'predictions_published': False
        }
    
    (graphs/'schema.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
