"""Create an illustrative GeoTIFF window and the Phase 4 results figure."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from rasterio.transform import Affine
import torch
from .edsr import EDSR, DEST, TILES


def report():
    torch.set_num_threads(4)
    model = EDSR()
    model.load_state_dict(torch.load(DEST/"edsr.pt",weights_only=True,map_location="cpu")["weights"])
    with rasterio.open(next(p for p in TILES if "N27_00_E087" in p.name)) as src:
        a = src.read(1,window=Window(1534,1534,532,532))
        transform = src.window_transform(Window(1544,1544,512,512))*Affine.scale(.5)
    with torch.inference_mode():
        z = model.eval()(torch.tensor(a)[None,None].float())[0,0,20:-20,20:-20].numpy()
    with rasterio.open(DEST/"example_edsr.tif","w",driver="GTiff",width=1024,height=1024,
                       crs="EPSG:4326",transform=transform,dtype="float32",count=1,compress="deflate") as dst:
        dst.write(z,1)
        dst.update_tags(description="EDSR estimate, synthetic training, no survey validation")
    history = pd.read_csv(DEST/"training.csv")
    test = json.loads((DEST/"terrain.json").read_text())
    data = pd.read_csv(DEST/"reach_comparison.csv")
    fig,axes = plt.subplots(1,3,figsize=(13,4))
    fig.subplots_adjust(left=.06,right=.98,bottom=.21,top=.75,wspace=.34)
    fig.suptitle("HydroSite AI    /    Terrain reconstruction and power sensitivity",x=.045,ha="left",weight="bold",fontsize=16)
    teal,blue = "#007d72","#466095"
    a,b,c = axes
    a.plot(history.epoch,history.train_mae_m,label="Training",color=blue)
    a.plot(history.epoch,history.mae_m,label="Validation",color=teal)
    a.axvline(test["best_epoch"],ls=":",color="#566579")
    a.set(xlabel="Epoch",title="Elevation MAE (m)")
    a.legend(frameon=False)
    vals = [test["test"][k]["rmse_m"] for k in ("nearest","bicubic","edsr")]
    bars=b.bar(["Nearest","Bicubic","EDSR"],vals,color=["#99a7ba",blue,teal],width=.6)
    b.bar_label(bars,fmt="%.2f",padding=3)
    b.set(title="Held-out elevation RMSE (m)",ylim=(0,8.5))
    for name,color in [("bicubic",blue),("edsr",teal)]:
        v = data[name+"_change_power_kw"].abs()
        c.plot(np.arange(1,100),np.percentile(v,np.arange(1,100)),label=name.title() if name=="bicubic" else "EDSR",color=color)
    c.set(title="Absolute power change (kW)",xlabel="Reach percentile",yscale="log")
    c.legend(frameon=False)
    for ax in axes:
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
        ax.set_axisbelow(True)
    fig.text(.045,.03,"Left and center: simulated 60 m to 30 m.     Right: estimated 30 m to 15 m, relative to original model predictions. No measured generation reference.",fontsize=9)
    fig.savefig(DEST/"comparison.png",dpi=160)


if __name__=="__main__":
    report()
