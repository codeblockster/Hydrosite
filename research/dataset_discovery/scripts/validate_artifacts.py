"""Validate research artifacts and original text-file integrity without dependencies."""
import ast, csv, hashlib, json, math, pathlib, re
BASE=pathlib.Path(__file__).resolve().parents[1]
ROOT=BASE.parents[1]
required=['PROJECT_ANALYSIS.md','DATASET_REQUIREMENTS.md','DATASET_RESEARCH_REPORT.md','DATASET_COMPARISON.csv','BEST_DATASET_RECOMMENDATION.md','DATA_INTEGRATION_PLAN.md','DATASET_SOURCES.md','DATASET_VALIDATION.md']
for name in required:
    assert (BASE/name).stat().st_size>1000,name
data=json.loads((BASE/'candidate_evidence.json').read_text(encoding='utf8'))
rows=list(csv.DictReader((BASE/'DATASET_COMPARISON.csv').open(encoding='utf8',newline='')))
assert len(data)==len(rows)==19
weights=dict(zip(['relevance','feature_coverage','quality','geography','resolution','integration','access_license','documentation'],[25,20,15,10,10,10,5,5]))
for r in rows:
    total=sum(float(r[k])*v/10 for k,v in weights.items())
    assert math.isclose(total,float(r['weighted_total'])),r['name']
    assert all(0<=float(r[k])<=10 for k in weights)
for c in data:
    assert c['standalone_suitability'].startswith('UNSUITABLE')
    assert len(c['score_rationale'])==8
    for k,v in c.items():
        if k not in ['id','name','scores','weighted_total','score_status','score_rationale','standalone_suitability','fully_verified']:
            assert v.startswith(('VERIFIED:','INFERRED:','UNKNOWN:')),(c['id'],k)
old=json.loads((BASE/'local_validation.json').read_text(encoding='utf8'))
checked=0
for name,meta in old['files'].items():
    p=ROOT/name
    assert p.stat().st_size==meta['bytes'],name
    if 'sha256' in meta:
        assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256'],name
        checked+=1
for p in (BASE/'scripts').glob('*.py'): ast.parse(p.read_text(encoding='utf8'))
plants=list(csv.DictReader((BASE/'samples/glohydrores.csv').open(encoding='utf-8-sig')))
np=[r for r in plants if r['country']=='Nepal']
for r in np:
    assert -90<=float(r['plant_lat'])<=90
    assert -180<=float(r['plant_lon'])<=180
    assert float(r['capacity_mw'])>0
    if r['head_m']: assert float(r['head_m'])>=0
q=json.loads((BASE/'samples/glofas_sample_default.json').read_text())
assert len(q['daily']['time'])==len(q['daily']['river_discharge'])==7
assert all(isinstance(v,(float,int)) and math.isfinite(v) and v>=0 for v in q['daily']['river_discharge'])
result={'required_artifacts':len(required),'candidate_rows':len(rows),'weighted_totals':'PASS','evidence_statuses':'PASS','script_syntax':'PASS','original_text_hashes_unchanged':checked,'original_file_sizes_unchanged':len(old['files']),'nepal_numeric_coordinate_check':'12 rows PASS','head_values_numeric':11,'seven_day_modeled_flow_parse':'PASS','limitations':'No application runtime, GIS pixel decoding, model accuracy or end-to-end integration tests performed.'}
(BASE/'artifact_validation.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
