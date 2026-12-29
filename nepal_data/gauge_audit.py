"""Audit the supplied 2016–2019 DFL bundle without modifying graph inputs."""
import argparse
import hashlib
from pathlib import Path

import geopandas as gpd
import pandas as pd

from model_integration.common import OUT, reaches, write_table
from nepal_data.discharge import qc_discharge


def read_dfl(path):
    raw = path.read_bytes()
    header, *lines = raw.decode("utf-8-sig").splitlines()
    sid = path.stem.removeprefix("DFL_")
    if header.strip() != f"Daily Flow of Station: {sid} in m3/s":
        raise ValueError(f"Check station and units in {path}")
    years = [int(line) for line in lines[:4]]
    if years != list(range(2016, 2020)):
        raise ValueError("Unexpected period")
    rows = [line.split(",") for line in lines[4:] if line.strip()]
    df = pd.DataFrame(rows, columns=["date", "discharge_m3s"])
    df["date"] = pd.to_datetime(df.date, format="%d/%b/%Y")
    if df.empty or not df.date.dt.year.isin(years).all():
        raise ValueError("Empty or out-of-period series")
    return df.assign(station_id=float(sid), source_file=path.name,
                     sha256=hashlib.sha256(raw).hexdigest())


def flow_stats(series):
    return dict(days=series.size, mean_m3s=series.mean(),
                q40_m3s=series.quantile(.60), q95_m3s=series.quantile(.05))


def audit(folder):
    files = sorted(folder.rglob("DFL_*.txt"))
    if not files:
        raise ValueError("No DFL files")
    daily, _ = qc_discharge(pd.concat(map(read_dfl, files), ignore_index=True))
    stations = gpd.read_parquet(OUT / "stations.parquet").set_index("station_id")
    network = reaches(["source_segment_id", "geometry", "UPLAND_SKM", "DIS_AV_CMS", "basin_id"])
    anchors = pd.read_csv(OUT / "basin_anchors.csv").set_index("basin_id")
    index = pd.date_range("2016-01-01", "2019-12-31")
    summaries, curves, seasons, gaps, monthly = [], [], [], [], []
    for sid, group in daily.groupby("station_id"):
        station = stations.loc[sid]
        point = stations.loc[[sid]]
        crs = point.estimate_utm_crs()
        distances = network.to_crs(crs).distance(point.to_crs(crs).geometry.iloc[0])
        nearest = network.loc[distances.idxmin()]
        area_error = nearest.UPLAND_SKM / station.drainage_area_km2 - 1
        if (distances.min() > 500 or abs(area_error) > .1 or
                nearest.basin_id != station.basin_id or (distances == distances.min()).sum() != 1):
            raise ValueError(f"Review reach match for {sid}")
        values = group[group.qc_flag == "accepted"].set_index("date").discharge_m3s
        if values.empty:
            raise ValueError(f"No usable flow for {sid}")
        missing = index.difference(values.index)
        gaps.extend((sid, day.date()) for day in missing)
        source = next(file for file in files if file.name == group.source_file.iloc[0])
        reference = source.with_name("AVG 2016-2019.txt")
        if reference.exists():
            lines = reference.read_text().splitlines()
            if float(lines[0].split(":")[-1]) != sid:
                raise ValueError(f"Incorrect monthly station in {reference}")
            for line in lines:
                if not line.strip().startswith("20"):
                    continue
                year, *months, annual = line.split()
                if len(months) != 12:
                    raise ValueError(f"Unexpected monthly summary in {reference}")
                for month, value in enumerate(months, 1):
                    start = pd.Timestamp(int(year), month, 1)
                    sample = values.loc[start:start + pd.offsets.MonthEnd()]
                    supplied = float(value) if value != "..." else None
                    difference = (100 * (sample.mean() / supplied - 1)
                                  if supplied and len(sample) == start.days_in_month else None)
                    monthly.append(dict(station_id=sid, month=start.date(), days=len(sample),
                                        daily_mean_m3s=sample.mean(), supplied_m3s=supplied,
                                        difference_pct=difference))
        anchor = anchors.loc[station.basin_id]
        summaries.append(dict(station_id=sid, name=station.description,
            reach_id=int(nearest.source_segment_id), distance_m=distances.min(),
            area_error_pct=100 * area_error, missing_days=len(missing),
            **flow_stats(values), hydrorivers_mean_m3s=nearest.DIS_AV_CMS,
            mean_difference_m3s=nearest.DIS_AV_CMS - values.mean(),
            glofas_anchor_id=anchor.station_id, glofas_same_station=sid == anchor.station_id))
        for q in range(101):
            curves.append((sid, q, values.quantile(1 - q / 100)))
        for year in range(2016, 2020):
            for label, months in {"annual": range(1, 13), "Jun-Sep": range(6, 10),
                                  "Oct-May": [10, 11, 12, 1, 2, 3, 4, 5]}.items():
                days = index[(index.year == year) & index.month.isin(months)]
                subset = values.reindex(days).dropna()
                seasons.append(dict(station_id=sid, year=year, period=label,
                                    expected_days=len(days), **flow_stats(subset)))
    out = OUT / "gauge_audit"
    write_table(out / "daily.parquet", daily)
    pd.DataFrame(curves, columns=["station_id", "exceedance_pct", "flow_m3s"]).to_csv(
        out / "flow_duration.csv", index=False)
    pd.DataFrame(gaps, columns=["station_id", "missing_or_flagged_date"]).to_csv(
        out / "gaps.csv", index=False)
    pd.DataFrame(seasons).to_csv(out / "seasonal.csv", index=False)
    pd.DataFrame(monthly).to_csv(out / "monthly_check.csv", index=False)
    summary = pd.DataFrame(summaries)
    summary.to_csv(out / "stations.csv", index=False)
    plants = pd.read_parquet(OUT / "plant_reference_candidates.parquet")
    key = plants.project_name.str.casefold().str.replace(r"[^a-z0-9]", "", regex=True)
    plants.assign(possible_duplicate=key.duplicated(keep=False)).sort_values(
        "project_name").to_csv(out / "plant_review.csv", index=False)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(audit(parser.parse_args().folder).to_string(index=False))
