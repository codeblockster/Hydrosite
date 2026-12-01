"""Request authorised daily gauge series under DHM's procurement procedure.
See data/nepal/raw/dhm/procurement.pdf. Supply CSV/XLSX with station_id, date,
discharge_m3s and optional unit (m3/s or m³/s). Published availability is metadata.
The anchor field is the arithmetic mean of QC-accepted daily measurements.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from model_integration.common import OUT, reaches, write_table

def qc_discharge(df):
    df = df.copy()
    df["date"] = pd.to_datetime(df.date, errors="raise").dt.normalize()
    if df.date.isna().any() or df.duplicated(["station_id","date"]).any():
        raise ValueError("Missing or duplicate station day")
    df = df.sort_values(["station_id","date"])
    df["discharge_m3s"] = pd.to_numeric(df.discharge_m3s, errors="raise")
    groups = df.groupby("station_id")
    median = groups.discharge_m3s.transform(lambda s: s.shift().rolling(7,min_periods=3).median())
    invalid = ~np.isfinite(df.discharge_m3s) | df.discharge_m3s.lt(0)
    df["qc_flag"] = np.select([invalid, df.discharge_m3s.gt(10*median)], ["rejected","spike"], default="accepted")
    df.loc[invalid,"discharge_m3s"] = np.nan
    summaries = []
    for sid, rows in groups:
        days = pd.date_range(rows.date.min(), rows.date.max())
        gaps = days.difference(rows.date)
        summaries.append(dict(station_id=sid, expected_days=len(days), missing_days=len(gaps),
                              gaps=[str(x.date()) for x in gaps], completeness=rows.qc_flag.eq("accepted").sum()/len(days)))
    return df, pd.DataFrame(summaries)

def ingest_dhm_discharge(path=None):
    if path is None:
        return
    path = Path(path)
    df = pd.read_excel(path) if path.suffix.lower()==".xlsx" else pd.read_csv(path)
    if df.empty or not {"date","station_id","discharge_m3s"} <= set(df):
        raise ValueError("Supply station_id, date, discharge_m3s in m³/s")
    if "unit" in df and not df.unit.isin(["m3/s","m³/s"]).all():
        raise ValueError("Unsupported discharge unit")
    df["station_id"] = pd.to_numeric(df.station_id)
    stations = pd.read_parquet(OUT/"stations.parquet", columns=["station_id"])
    if not df.station_id.isin(stations.station_id).all():
        raise ValueError("Unknown DHM station")
    df["source_file"] = path.name
    df["ingestion_timestamp"] = pd.Timestamp.now(tz="UTC")
    df, _ = qc_discharge(df)
    target = OUT/"observed_daily_discharge.parquet"
    if target.exists():
        old = pd.read_parquet(target)
        df = pd.concat([old,df]).drop_duplicates(["station_id","date"],keep="last")
    df, summary = qc_discharge(df)
    means = df[df.qc_flag=="accepted"].groupby("station_id").discharge_m3s.mean()
    anchors = pd.read_csv(OUT/"basin_anchors.csv").set_index("gauge_reach_id")
    network = reaches()
    selected = network.source_segment_id.isin(anchors.index)
    network.loc[selected,"observed_discharge_m3s"] = network.loc[selected,"source_segment_id"].map(anchors.station_id).map(means)
    write_table(target,df[["station_id","date","discharge_m3s","qc_flag","source_file","ingestion_timestamp"]])
    write_table(OUT/"discharge_completeness.parquet",summary)
    write_table(OUT/"reaches.parquet",network)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?")
    ingest_dhm_discharge(parser.parse_args().path)
