"""Read-only, standard-library audit; outputs bounded samples, never loads checkpoints."""
import collections, hashlib, json, pathlib, sqlite3, struct, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parents[1]

def dbf(path, limit=10000):
    with path.open('rb') as f:
        h = f.read(32)
        count, header, width = struct.unpack_from('<IHH', h, 4)
        fields = []
        while f.tell() < header - 1:
            b = f.read(32)
            if b[0] == 13: break
            fields.append((b[:11].split(b'\0')[0].decode(), chr(b[11]), b[16], b[17]))
        f.seek(header)
        rows=[]
        for _ in range(min(count,limit)):
            b=f.read(width)
            if len(b)!=width: break
            if b[:1]==b'*': continue
            row={}; p=1
            for name,typ,size,dec in fields:
                val=b[p:p+size].decode('latin1').strip(); p+=size
                if not val or val=='*'*size: val=None
                elif typ in 'NF':
                    try: val=float(val) if dec else int(val)
                    except ValueError: pass
                row[name]=val
            rows.append(row)
    return {'records_header':count,'fields':fields,'sample_n':len(rows),
            'missing_counts':{k:sum(r[k] is None for r in rows) for k,_,_,_ in fields},
            'first_records':rows[:3],
            'feature_counts':dict(collections.Counter(r.get('FEATURES') for r in rows)),
            'zero_endpoints':sum(r.get('FNODE_')==0 or r.get('TNODE_')==0 for r in rows),
            'self_loops':sum(r.get('FNODE_')==r.get('TNODE_') for r in rows)}

result={'scope':'first 10000 DBF records per layer, non-random; whole local headers and ZIP inventories', 'files':{}}
for path in ROOT.rglob('*'):
    if path.is_file() and 'research' not in path.relative_to(ROOT).parts:
        result['files'][str(path.relative_to(ROOT))]={'bytes':path.stat().st_size}
        if path.suffix=='.dbf': result['files'][str(path.relative_to(ROOT))].update(dbf(path))
        if path.suffix=='.shp':
            with path.open('rb') as f: h=f.read(100)
            result['files'][str(path.relative_to(ROOT))].update(shape_type=struct.unpack_from('<i',h,32)[0],bbox=struct.unpack_from('<4d',h,36))
        if path.suffix=='.zip':
            with zipfile.ZipFile(path) as z:
                result['files'][str(path.relative_to(ROOT))]['members']=[{'name':i.filename,'bytes':i.file_size} for i in z.infolist()]
        if path.suffix in ('.py','.md','.xml','.prj','.csv','.json'):
            result['files'][str(path.relative_to(ROOT))]['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
gpkg=ROOT/'RiverGraph/output/kaligandaki_predictions.gpkg'
with sqlite3.connect(gpkg.as_uri()+'?mode=ro',uri=True) as con:
    result['gpkg_contents']=con.execute('select table_name,data_type,srs_id from gpkg_contents').fetchall()
    result['gpkg_tables']={}
    for name,_,_ in result['gpkg_contents']:
        safe='"'+name.replace('"','""')+'"'
        result['gpkg_tables'][name]={'schema':con.execute('pragma table_info('+safe+')').fetchall(),'count':con.execute('select count(*) from '+safe).fetchone()[0]}
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'local_validation.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in result['files'].items() if k.endswith('.dbf')},indent=2))
print(json.dumps(result['gpkg_tables'],indent=2))
