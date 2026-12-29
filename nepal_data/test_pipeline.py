"""Scientific-contract tests against acquired data and integration guards."""
import unittest,json,hashlib
import numpy as np
import geopandas as gpd
import pandas as pd
import networkx as nx
from nepal_data.acquire import ROOT,DATA,digest
from nepal_data.model_adapter import make_graph,require_training_labels,export_physical_predictions,SCHEMA_V1

class DataContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=gpd.read_parquet(DATA/'processed/reaches.parquet')
    def test_unique_complete_identifiers(self):
        r=self.r
        self.assertTrue(r.source_segment_id.is_unique)
        self.assertTrue(r.basin_id.notna().all())
        self.assertEqual(len(r),len(gpd.read_parquet(DATA/'processed/riveratlas_attributes.parquet')))
        self.assertTrue((r.segment_id=='HYRIV-'+r.source_segment_id.astype(str)).all())
    def test_directed_acyclic_source_graph(self):
        r=self.r;graph=nx.DiGraph(zip(r.HYRIV_ID,r.NEXT_DOWN));self.assertTrue(nx.is_directed_acyclic_graph(graph))
        downstream=dict(zip(r.HYRIV_ID,r.basin_id))
        self.assertTrue(all(d not in downstream or downstream[d]==b for d,b in zip(r.NEXT_DOWN,r.basin_id)))
    def test_coverage_and_no_fake_labels(self):
        r=self.r
        self.assertTrue((r.loc[r.in_nepal,'dem_sample_fraction']>=.99).all())
        self.assertTrue((r.length_m>0).all());self.assertTrue((r.drainage_area_km2>0).all())
        self.assertFalse(r.supervised_target_valid.any());self.assertTrue(r.observed_discharge_m3s.isna().all())
        self.assertTrue(r.hydraulic_head_m.isna().all())
        self.assertTrue(np.allclose(r.slope,r.elevation_drop_m/r.length_m,equal_nan=True))
    def test_catchment_ownership_and_hierarchy(self):
        b=gpd.read_parquet(DATA/'processed/catchments_assigned.parquet')
        self.assertTrue(b.HYBAS_ID.is_unique)
        self.assertTrue(b[['parent_hybas_l06','parent_hybas_l08']].notna().all().all())
        self.assertTrue(set(self.r.HYBAS_L12).issubset(set(b.HYBAS_ID)))
        # National country boundary has a political scope, not an upstream cut.
        self.assertGreater((~self.r.in_nepal).sum(),0)
    def test_gauge_snap(self):
        a=pd.read_csv(DATA/'processed/basin_anchors.csv');self.assertEqual(len(a),9)
        self.assertLess(a.snap_distance_m.max(),500)
        self.assertTrue(((a.matched_reach_area_km2/a.gauge_source_area_km2).between(.9,1.1)).all())
    def test_model_mapping_and_guards(self):
        sample=self.r[self.r.basin_id.eq('HS-KANKAI')];d,t,r=make_graph(sample)
        self.assertTrue(np.array_equal(d.source_segment_id.numpy(),r.source_segment_id))
        self.assertEqual(tuple(t.shape),(len(r),8));self.assertTrue(np.isfinite(d.x.numpy()).all())
        with self.assertRaises(ValueError):require_training_labels(d)
        with self.assertRaises(ValueError):export_physical_predictions(r,np.zeros((len(r),3)),{})
        result=export_physical_predictions(r,np.ones((len(r),3)),{'schema':SCHEMA_V1,'independently_validated':True,'target_scales':[200,1e6,1]})
        self.assertTrue((result.head_m==200).all());self.assertTrue((result.power_kw==1e6).all())
    def test_daily_modeled_flow(self):
        f=pd.read_parquet(DATA/'processed/modeled_daily_flow.parquet')
        self.assertEqual(f.basin_id.nunique(),9)
        self.assertFalse(f.duplicated(['basin_id','date']).any())
        self.assertTrue((f.discharge_m3s.dropna()>=0).all())
        self.assertTrue(f.groupby('basin_id').size().eq(7671).all())
        summary=pd.read_csv(DATA/'processed/modeled_flow_summary.csv')
        self.assertFalse(summary.usable_for_basin_prediction.any())
        self.assertEqual(int(summary.suspected_wrong_grid_river.sum()),4)
    def test_doed_reference_semantics(self):
        plants=gpd.read_parquet(DATA/'processed/doed_operating_references.parquet')
        self.assertTrue(plants.reference_id.is_unique)
        self.assertFalse(plants.supervised_label_valid.any())
        self.assertTrue(plants.hydraulic_head_m.isna().all())
        self.assertTrue(plants.coordinate_role.str.startswith('licence area').all())
    def test_preservation(self):
        old=json.loads((ROOT/'research/dataset_discovery/local_validation.json').read_text())
        for name,meta in old['files'].items():
            p=ROOT/name;self.assertEqual(p.stat().st_size,meta['bytes'])
            if 'sha256' in meta:self.assertEqual(digest(p),meta['sha256'])
    def test_acquisition_budget_and_checksums(self):
        manifest=json.loads((DATA/'acquisition_manifest.json').read_text())
        self.assertLess(manifest['transfer_bytes'],5_000_000_000)
        for key,entry in manifest['files'].items():
            p=ROOT/entry['path'];self.assertLess(p.stat().st_size,2_000_000_000);self.assertEqual(digest(p),entry['sha256'],key)

if __name__=='__main__':unittest.main()
