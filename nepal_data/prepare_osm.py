"""Extract real OSM access features; do not infer completeness or grid capacity."""
import pyogrio
from nepal_data.acquire import RAW, ROOT
from model_integration.common import OUT, write_json


def main():
    source = RAW/'infrastructure/nepal-261101.osm.pbf'
    report = {'source': str(source.relative_to(ROOT)), 'license': 'ODbL; OpenStreetMap contributors',
              'limitations': 'Crowdsourced coverage; no verified grid capacity or exclusion rules', 'layers': {}}
    for name, layer, query in [
        ('osm_roads','lines','highway IS NOT NULL'),
        ('osm_power_lines','lines',"other_tags LIKE '%\"power\"=>\"line\"%' OR other_tags LIKE '%\"power\"=>\"minor_line\"%'"),
        ('osm_places','points','place IS NOT NULL'),
    ]:
        frame = pyogrio.read_dataframe(source,layer=layer,where=query)
        path = OUT/(name+'.parquet')
        frame.to_parquet(path,index=False)
        report['layers'][name] = {'rows':len(frame),'crs':str(frame.crs),
                                 'invalid_geometries':int((~frame.geometry.is_valid).sum()),'path':str(path.relative_to(ROOT))}
        print(name,len(frame),flush=True)
        write_json(ROOT/'research/training_handoff/osm_validation.json',report)


if __name__=='__main__':main()
