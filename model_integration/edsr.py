"""Compact residual EDSR x2 for Copernicus terrain. No surveyed targets."""
import json
import math
import numpy as np
import pandas as pd
import rasterio
import torch
from torch import nn
from torch.nn import functional as F
from nepal_data.acquire import RAW
from .common import OUT, atomic

DEST = OUT / "phase4"
TILES = sorted((RAW/"dem").glob("Copernicus*.tif"))
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.body = nn.Sequential(nn.Conv2d(16,16,3,padding=1),nn.ReLU(),nn.Conv2d(16,16,3,padding=1))

    def forward(self,x):
        return x + .1*self.body(x)


def cubic(x):
    return F.interpolate(x,scale_factor=2,mode="bicubic",align_corners=False)


class EDSR(nn.Module):
    def __init__(self):
        super().__init__()
        self.start = nn.Conv2d(1,16,3,padding=1)
        self.body = nn.Sequential(Block(),Block(),Block(),nn.Conv2d(16,16,3,padding=1))
        self.up = nn.Sequential(nn.Conv2d(16,4,3,padding=1),nn.PixelShuffle(2))

    def forward(self,x):
        # Remove the local vertical datum, retain terrain gradients.
        z = self.start((x-F.avg_pool2d(x,3,1,1,count_include_pad=False))/30)
        return cubic(x) + 30*self.up(z+self.body(z))


def partition(path):
    lon = int(path.name.split("_E")[-1][:3])
    return "test" if lon>=87 else "val" if lon==86 else "train"


def patches():
    rng = np.random.default_rng(42)
    groups = {k:[] for k in ("train","val","test")}
    for path in TILES:
        with rasterio.open(path) as ds:
            a = ds.read(1,masked=True).astype("float32").filled(np.nan)
        # Sample non-overlapping 64x64 blocks within each tile.
        rows,cols = np.array(a.shape)//64
        blocks = a[:rows*64,:cols*64].reshape(rows,64,cols,64).transpose(0,2,1,3)
        for i in rng.choice(rows*cols,160,replace=False):
            patch = blocks[i//cols,i%cols]
            if np.isfinite(patch).all():
                groups[partition(path)].append(patch.copy())
    return {k:torch.as_tensor(np.stack(v)[:,None],device=DEVICE) for k,v in groups.items()}


def interior(x):
    return x[:,:,20:-20,20:-20]


def metrics(pred,truth):
    a,b = interior(pred),interior(truth)
    err = a-b
    rmse = err.square().mean().sqrt().item()
    # Local 7x7 SSIM, fixed 9000 m range shared by all methods.
    pool = lambda t:F.avg_pool2d(t,7,1)
    x,y = pool(a),pool(b)
    s = ((2*x*y+90**2)*(2*(pool(a*b)-x*y)+270**2)/
         ((x*x+y*y+90**2)*(pool(a*a)+pool(b*b)-x*x-y*y+270**2)))
    return dict(mae_m=err.abs().mean().item(),rmse_m=rmse,bias_m=err.mean().item(),
                psnr_db=20*math.log10(9000/rmse),ssim=s.mean().item())


def train():
    DEST.mkdir(exist_ok=True)
    torch.manual_seed(42)
    torch.set_num_threads(4)
    groups = patches()
    print(DEVICE,{k:len(v) for k,v in groups.items()},flush=True)
    low = {k:F.avg_pool2d(v,2) for k,v in groups.items()}
    model = EDSR().to(DEVICE)
    opt = torch.optim.Adam(model.parameters(),lr=.001)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=4,factor=.5)
    best = math.inf
    history = []
    for epoch in range(1,81):
        model.train()
        total = 0
        for idx in torch.randperm(len(groups["train"]),device=DEVICE).split(64):
            x,y = low["train"][idx],groups["train"][idx]
            opt.zero_grad()
            loss = F.l1_loss(interior(model(x)),interior(y))
            loss.backward()
            opt.step()
            total += loss.detach()*len(idx)
        model.eval()
        with torch.no_grad():
            val = metrics(model(low["val"]),groups["val"])
        sched.step(val["mae_m"])
        history.append(dict(epoch=epoch,train_mae_m=total.item()/len(groups["train"]),**val))
        if val["mae_m"] < best-.0005:
            best,chosen = val["mae_m"],epoch
            with atomic(DEST/"edsr.pt") as p:
                torch.save(dict(weights=model.state_dict(),epoch=epoch,independently_validated=False,
                                tiles={p.name:partition(p) for p in TILES}),p)
        pd.DataFrame(history).to_csv(DEST/"training.csv",index=False)
        if epoch%5==0 or epoch==1:
            print(epoch,best,chosen,flush=True)
        if epoch-chosen>=12:
            break
    model.load_state_dict(torch.load(DEST/"edsr.pt",map_location=DEVICE,weights_only=True)["weights"])
    with torch.no_grad():
        x,y = low["test"],groups["test"]
        results = {key:metrics(z,y) for key,z in [
            ("nearest",F.interpolate(x,scale_factor=2)),("bicubic",cubic(x)),("edsr",model(x))]}
    report = dict(best_epoch=chosen,patches={k:len(v) for k,v in groups.items()},test=results)
    (DEST/"terrain.json").write_text(json.dumps(report,indent=2))
    print(report)


if __name__=="__main__":
    train()
