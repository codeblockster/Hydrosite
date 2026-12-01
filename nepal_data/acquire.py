"""Budgeted, resumable acquisition and exact remote-ZIP member extraction."""
from pathlib import Path
import datetime, hashlib, io, json, re, struct, zipfile, zlib
import requests

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/nepal'
RAW=DATA/'raw'
MANIFEST=DATA/'acquisition_manifest.json'
TOTAL_LIMIT=5_000_000_000
FILE_LIMIT=2_000_000_000
for p in (RAW,DATA/'processed',ROOT/'research/multibasin'): p.mkdir(parents=True,exist_ok=True)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return h.hexdigest()

class Acquisition:
    def __init__(self):
        self.state=json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'transfer_bytes':30_000_000,'initial_allowance_note':'Conservative 30 MB allowance for reconnaissance range requests, metadata and Rasterio installation','files':{},'blocked':[],'requests':[]}
        self.session=requests.Session()
        self.session.headers['User-Agent']='HydroSite-AI-national-data-research/2.0'
    def save(self): MANIFEST.write_text(json.dumps(self.state,indent=2),encoding='utf8')
    def request_bytes(self,url,start=None,end=None,cap=10_000_000):
        headers={} if start is None else {'Range':f'bytes={start}-{end}'}
        requested=(end-start+1) if start is not None else cap
        if requested>FILE_LIMIT or self.state['transfer_bytes']+requested>TOTAL_LIMIT: raise RuntimeError('Download budget would be exceeded; approval required')
        with self.session.get(url,headers=headers,stream=True,timeout=(15,90)) as r:
            r.raise_for_status()
            if start is not None:
                if r.status_code!=206: raise RuntimeError('Server ignored byte range; refusing full archive')
                if not r.headers.get('Content-Range','').startswith(f'bytes {start}-'): raise RuntimeError('Unexpected content range')
            chunks=[]; size=0
            try:
                for b in r.iter_content(1024*1024):
                    size+=len(b);self.state['transfer_bytes']+=len(b)
                    if size>requested or self.state['transfer_bytes']>TOTAL_LIMIT: raise RuntimeError('Response exceeded budget')
                    chunks.append(b)
            finally:
                self.state['requests'].append({'url':url,'start':start,'end':end,'bytes':size,'status':r.status_code})
                self.save()
        return b''.join(chunks)
    def small(self,key,url,license,version='snapshot 2026-11-29'):
        path=RAW/key
        if path.exists() and key in self.state['files']:
            assert digest(path)==self.state['files'][key]['sha256']; return path
        raw=self.request_bytes(url)
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        self.record(key,path,url,license,version)
        return path
    def record(self,key,path,url,license,version,**extra):
        self.state['files'][key]={'path':str(path.relative_to(ROOT)),'url':url,'license':license,'version':version,'bytes':path.stat().st_size,'sha256':digest(path),'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),**extra}; self.save()
    def download(self,key,url,license,version,expected=None):
        path=RAW/key;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and key in self.state['files']:
            assert digest(path)==self.state['files'][key]['sha256'];return path
        # HEAD is metadata-only; then use explicit bounded ranges for resume.
        head=self.session.head(url,allow_redirects=True,timeout=30);head.raise_for_status()
        size=expected or int(head.headers.get('Content-Length','0'))
        if not size: raise RuntimeError('Unknown size; refusing unbounded download')
        if size>FILE_LIMIT: raise RuntimeError('File >2GB; requires approval or selective acquisition')
        part=path.with_suffix(path.suffix+'.part');have=part.stat().st_size if part.exists() else 0
        if self.state['transfer_bytes']+size-have>TOTAL_LIMIT: raise RuntimeError('Total transfer budget insufficient')
        with part.open('ab') as f:
            for start in range(have,size,8*1024*1024):
                end=min(start+8*1024*1024,size)-1
                b=self.request_bytes(url,start,end)
                if len(b)!=end-start+1: raise RuntimeError('Short response')
                f.write(b);f.flush()
        if part.stat().st_size!=size: raise RuntimeError('Size mismatch')
        part.replace(path)
        if path.suffix=='.zip':
            with zipfile.ZipFile(path) as z:
                bad=z.testzip()
                if bad: raise RuntimeError('ZIP CRC failed: '+bad)
        self.record(key,path,url,license,version,archive_crc='PASS' if path.suffix=='.zip' else None)
        print('ACQUIRED',key,size,flush=True);return path
    def remote_zip(self,url,size,pattern,dest,license,version,inspect=False):
        tail_start=max(0,size-131072);tail=self.request_bytes(url,tail_start,size-1)
        eocd=tail.rfind(b'PK\x05\x06')
        if eocd<0:raise RuntimeError('ZIP central directory missing')
        _,_,_,_,n,cd_size,cd_start,_=struct.unpack_from('<4s4H2IH',tail,eocd)
        central=tail[cd_start-tail_start:cd_start-tail_start+cd_size] if cd_start>=tail_start else self.request_bytes(url,cd_start,cd_start+cd_size-1)
        entries=[];pos=0
        while pos<len(central):
            t=struct.unpack_from('<4s6H3I5H2I',central,pos)
            if t[0]!=b'PK\x01\x02':raise RuntimeError('Invalid central entry')
            name=central[pos+46:pos+46+t[10]].decode('utf8')
            entries.append({'name':name,'method':t[4],'crc':t[7],'compressed':t[8],'uncompressed':t[9],'offset':t[16]})
            pos+=46+t[10]+t[11]+t[12]
        selected=[e for e in entries if re.search(pattern,e['name'])]
        (RAW/(dest+'_archive_inventory.json')).write_text(json.dumps(entries,indent=2))
        print('ZIP SELECTION',[(e['name'],e['compressed'],e['uncompressed']) for e in selected],flush=True)
        if inspect:return selected
        for e in selected:
            key=dest+'/'+Path(e['name']).name;target=RAW/key
            if target.exists() and key in self.state['files']:
                assert digest(target)==self.state['files'][key]['sha256'];continue
            header=self.request_bytes(url,e['offset'],e['offset']+29)
            h=struct.unpack('<4s5H3I2H',header);start=e['offset']+30+h[-2]+h[-1]
            # Preserve exact compressed member bytes; transfer is below file budget.
            compressed=RAW/(key+'.deflate')
            compressed.parent.mkdir(parents=True,exist_ok=True)
            have=compressed.stat().st_size if compressed.exists() else 0
            if max(e['compressed'],e['uncompressed'])>FILE_LIMIT:raise RuntimeError('Member >2GB requires approval')
            if self.state['transfer_bytes']+e['compressed']-have>TOTAL_LIMIT:raise RuntimeError('Total transfer budget insufficient')
            with compressed.open('ab') as f:
                for off in range(have,e['compressed'],8*1024*1024):
                    end=min(off+8*1024*1024,e['compressed'])-1
                    f.write(self.request_bytes(url,start+off,start+end));f.flush()
            decoder=zlib.decompressobj(-15) if e['method']==8 else None
            crc=0;out_n=0
            with compressed.open('rb') as src,target.open('wb') as out:
                for b in iter(lambda:src.read(1024*1024),b''):
                    d=decoder.decompress(b) if decoder else b;out.write(d);crc=zlib.crc32(d,crc);out_n+=len(d)
                if decoder:
                    d=decoder.flush();out.write(d);crc=zlib.crc32(d,crc);out_n+=len(d)
            if crc!=e['crc'] or out_n!=e['uncompressed']:raise RuntimeError('Member CRC/size mismatch')
            self.record(key,target,url,license,version,remote_member=e,archive_scope='SELECTED MEMBER ONLY; global archive not downloaded',crc32=crc,compressed_sha256=digest(compressed))
            print('EXTRACTED',key,out_n,flush=True)
        return selected

def initial():
    a=Acquisition()
    meta=a.small('boundary/metadata.json','https://www.geoboundaries.org/api/current/gbOpen/NPL/ADM0/','CC BY 4.0')
    d=json.loads(meta.read_text());a.small('boundary/nepal.geojson',d['gjDownloadURL'],d['boundaryLicense'],d['boundaryID'])
    a.download('hydrorivers/HydroRIVERS_v10_as_shp.zip','https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip','HydroSHEDS custom license','v1.0',90510995)
    a.remote_zip('https://data.hydrosheds.org/file/hydrobasins/standard/hybas_as_lev01-12_v1c.zip',376386706,r'lev(06|08|12)_v1c\.(shp|shx|dbf|prj)$','hydrobasins','HydroSHEDS custom license','v1c')
    a.remote_zip('https://ndownloader.figshare.com/files/20087486',2418581202,r'_as\.(shp|shx|dbf|prj)$','riveratlas','CC BY 4.0','v1.0')
    with zipfile.ZipFile(RAW/'hydrorivers/HydroRIVERS_v10_as_shp.zip') as archive:
        archive.extractall(RAW/'hydrorivers')
    from pypdf import PdfReader
    for key,url in [('updated_locations','https://www.dhm.gov.np/uploads/dhm/downloads/Updated_Location_and_Catchment_Area_of_Hydrological_Stations.pdf'),('published_2023','https://dhm.gov.np/uploads/dhm/downloads/Updated_Published_Station_List_2023.pdf')]:
        p=a.small('dhm/'+key+'.pdf',url,'Public station metadata; redistribution not established')
        p.with_suffix('.txt').write_text('\n'.join(page.extract_text() for page in PdfReader(p).pages),encoding='utf8')
    print('TRANSFER',a.state['transfer_bytes'],flush=True)

if __name__=='__main__':initial()
