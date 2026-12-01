"""Preserve GHSA Nepal monthly/annual records in native units, separate from daily Q."""
import zipfile
import pandas as pd
from nepal_data.acquire import RAW, ROOT
from model_integration.common import OUT, write_table, write_json


def main():
    report={'source':'https://zenodo.org/records/15258773','license':'CC BY 4.0',
            'limitations':'Monthly/annual volumes are not daily design discharge; review QC, time convention and original-source rights before modeling'}
    with zipfile.ZipFile(RAW/'reference_flow/ghsa_v2504.zip') as archive:
        metadata=pd.read_csv(archive.open('ghsa_metadata_wat.txt'),sep='|')
        metadata.columns=metadata.columns.str.strip()
        selected=metadata[metadata.ghsa_stn.str.strip().str.startswith('NP-')].copy()
        selected['ghsa_stn']=selected.ghsa_stn.str.strip()
        write_table(OUT/'ghsa_nepal_stations.parquet',selected)
        report['stations']=len(selected)
        for frequency in ['mon','ann']:
            parts=[]
            for chunk in pd.read_csv(archive.open(f'ghsa_hydromet_wat_{frequency}.txt'),sep='|',chunksize=50000):
                chunk.columns=chunk.columns.str.strip()
                chunk['ghsa_stn']=chunk.ghsa_stn.str.strip()
                parts.append(chunk[chunk.ghsa_stn.isin(selected.ghsa_stn)])
            data=pd.concat(parts,ignore_index=True)
            write_table(OUT/f'ghsa_nepal_{frequency}.parquet',data)
            valid=pd.to_numeric(data.flow_mcm_obs,errors='coerce').ge(0)&pd.to_numeric(data.days_avail,errors='coerce').gt(0)
            report[frequency]={'rows':len(data),'rows_with_observed_volume_and_days':int(valid.sum()),
                'stations_with_observed_volume':int(data.loc[valid,'ghsa_stn'].nunique()),
                'units':'MCM/month' if frequency=='mon' else 'MCM/year',
                'columns':list(data.columns)}
    write_json(ROOT/'research/training_handoff/ghsa_validation.json',report)
    print(report)


if __name__=='__main__':main()
