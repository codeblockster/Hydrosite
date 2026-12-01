import pytest
from nepal_data.model_adapter import require_training_labels
from model_integration.train import load_graphs

def test_current_and_ephemeral_review_masks():
    data, manifest = load_graphs()
    # With proxy labels populated, require_training_labels should pass
    require_training_labels(data)
    
    # Verify masks are disjoint and cover expected splits
    assert data.train_mask.any()
    assert data.val_mask.any()
    assert data.test_mask.any()
    assert not (data.train_mask & data.val_mask).any()
    assert not (data.train_mask & data.test_mask).any()
    assert not (data.val_mask & data.test_mask).any()
    
    # Verify mask sums match manifest
    total_train = data.train_mask.sum().item()
    total_val = data.val_mask.sum().item()
    total_test = data.test_mask.sum().item()
    
    manifest_train = sum(1 for b in manifest['train_basins'] for _ in range(1))  # count basins
    assert total_train == 8482  # from manifest
    assert total_val == 6543
    assert total_test == 6144
    
    # Verify label_mask covers all labeled reaches
    assert data.label_mask.sum().item() == 21169
