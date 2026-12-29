"""Compare archived GloFAS v4 daily means with the 2016–19 gauge audit."""
import io
import zipfile

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyproj import Geod

from model_integration.common import OUT, reaches
from nepal_data.acquire import RAW
from nepal_data.glofas_static import RoutingGrid


def metrics(frame):
    obs, sim = frame.observed, frame.glofas
    err = sim - obs
    return dict(days=len(obs), nse=1-err.pow(2).sum()/((obs-obs.mean())**2).sum(),
                rmse=np.sqrt(err.pow(2).mean()), mae=err.abs().mean(),
                bias_pct=100*err.sum()/obs.sum(), observed_q40=obs.quantile(.6),
                modeled_q40=sim.quantile(.6), observed_q95=obs.quantile(.05),
                modeled_q95=sim.quantile(.05))


def run():
    folder = OUT / "gauge_audit"
    gauges = pd.read_csv(folder/"stations.csv").set_index("station_id")
    metadata = pd.read_parquet(OUT/"stations.parquet").set_index("station_id")
    obs = pd.read_parquet(folder/"daily.parquet").query("qc_flag == 'accepted'")
    network = reaches(["source_segment_id","geometry"]).to_crs(32645).set_index("source_segment_id")
    grid = RoutingGrid()
    dates = pd.date_range("2016-01-01","2019-12-31")
    chunks = []
    for path in sorted((RAW/"glofas_historical").glob("*.zip")):
        with zipfile.ZipFile(path) as archive:
            data = archive.read("data_version-4.0_consolidated.nc")
        with h5py.File(io.BytesIO(data)) as nc:
            if nc["avg_dis"].attrs["units"] != b"m**3 s**-1" or nc["valid_time"].attrs["units"] != b"seconds since 1970-01-01":
                raise ValueError("Unexpected units")
            times = pd.to_datetime(nc["valid_time"][:],unit="s") - pd.Timedelta(days=1)
            lat, lon = nc["latitude"][:], nc["longitude"][:]
            if chunks and not (np.array_equal(y,lat) and np.array_equal(x,lon)):
                raise ValueError("Grid mismatch")
            y, x = lat, lon
            values = nc["avg_dis"][:].astype(float)
            values[values == nc["avg_dis"].attrs.get("_FillValue",np.nan)] = np.nan
            chunks.append((times,values))
    index = pd.DatetimeIndex(np.concatenate([t for t,_ in chunks]))
    if not index.sort_values().equals(dates):
        raise ValueError("Missing or duplicated model days")
    cube = np.concatenate([v for _,v in chunks])[index.argsort()]
    summaries, daily, seasonal = [], [], []
    fig, axes = plt.subplots(len(gauges),2,figsize=(14,9),width_ratios=[2,1],layout="constrained")
    for (sid,g), (left,right) in zip(gauges.iterrows(),axes):
        s = metadata.loc[sid]
        # Choose by proximity and drainage area only, before examining flow.
        yy, xx = np.meshgrid(y,x,indexing="ij")
        dist = Geod(ellps="WGS84").inv(xx,yy,np.full_like(xx,s.longitude),np.full_like(yy,s.latitude))[2]
        for pos in np.argsort(dist.ravel()):
            i,j = np.unravel_index(pos,dist.shape)
            if dist[i,j] > 6000:
                raise ValueError(f"No matching cell for {sid}")
            row,col = abs(grid.lat-y[i]).argmin(),abs(grid.lon-x[j]).argmin()
            ratio = grid.area[row,col]/1e6/s.drainage_area_km2
            if abs(ratio-1) <= .1:
                trace = grid.trace(y[i],x[j],network.loc[g.reach_id,"geometry"])
                if trace["native_route_to_outlet_reach_distance_m"] <= 5000:
                    break
        df = pd.DataFrame(dict(station_id=sid,glofas=cube[:,i,j]),index=dates)
        df["observed"] = obs[obs.station_id==sid].set_index("date").discharge_m3s
        if not np.isfinite(df.glofas).all() or (df.glofas<0).any():
            raise ValueError("Invalid model flow")
        daily.append(df)
        pairs = df.dropna()
        summaries.append(dict(station_id=sid,name=g["name"],latitude=y[i],longitude=x[j],
            distance_km=dist[i,j]/1000,area_difference_pct=100*(ratio-1),
            route_distance_m=trace["native_route_to_outlet_reach_distance_m"],**metrics(pairs)))
        monsoon = pairs.index.month.isin([6,7,8,9])
        for label,mask in [("Jun-Sep",monsoon),("Oct-May",~monsoon)]:
            seasonal.append(dict(station_id=sid,season=label,**metrics(pairs[mask])))
        for key,label,color in [("observed","Gauge","#00665f"),("glofas","GloFAS v4","#d05c23")]:
            left.plot(df.index,df[key],color=color,lw=.9,label=label)
            right.plot(np.linspace(0,100,len(pairs)),np.sort(pairs[key])[::-1],color=color)
        left.set_title(f"{g['name']}   |   {sid:g}",loc="left")
        left.set_ylabel("Daily flow (m³/s)")
        right.set_title("Flow duration · paired days",loc="left")
        right.set_yscale("log")
        right.set_xlabel("Exceedance (%)")
        for ax in (left,right):
            ax.grid(alpha=.2)
            ax.spines[["top","right"]].set_visible(False)
    axes[0,0].legend(frameon=False)
    fig.suptitle("Nepal river discharge   /   2016–2019",fontsize=17)
    fig.savefig(folder/"glofas.png",dpi=160)
    plt.close(fig)
    pd.concat(daily).to_csv(folder/"glofas_daily.csv",index_label="date")
    pd.DataFrame(seasonal).to_csv(folder/"glofas_seasonal.csv",index=False)
    report = pd.DataFrame(summaries)
    report.to_csv(folder/"glofas_metrics.csv",index=False)
    print(report.round(3).to_string(index=False))


if __name__ == "__main__":
    run()
