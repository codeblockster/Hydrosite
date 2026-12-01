"""Acquire published research references for review, not automatic training labels."""
import json
import zipfile
from nepal_data.acquire import Acquisition, ROOT
from model_integration.common import write_json


def main():
    a = Acquisition()
    report = []
    for record in ['263295','15258773']:
        try:
            metadata = a.small(f'reference_flow/{record}.json',f'https://zenodo.org/api/records/{record}',
                               'Zenodo metadata; asset-specific licenses apply','record '+record)
            data = json.loads(metadata.read_text())
            for file in data['files']:
                key = 'reference_flow/'+file['key']
                path = a.download(key,file['links']['self'],data['metadata']['license']['id'],record,file['size'])
                row = {'record':record,'path':str(path.relative_to(ROOT)), 'license':data['metadata']['license']['id'],
                       'status':'downloaded_requires_variable_and_station_review'}
                if path.suffix == '.zip':
                    with zipfile.ZipFile(path) as archive:
                        row['members'] = archive.namelist()
                else:
                    with path.open(errors='replace') as handle:
                        row['preview'] = [next(handle,'').strip() for _ in range(5)]
                report.append(row)
        except Exception as exc:
            report.append({'record':record,'error':str(exc)})
        write_json(ROOT/'research/training_handoff/reference_flow_acquisition.json',report)
    print(json.dumps([{k:v for k,v in r.items() if k!='members'} for r in report],indent=2))


if __name__=='__main__':main()
