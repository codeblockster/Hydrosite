import json
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

import geopandas as gpd
import pandas as pd
from nepal_data.acquire import DATA, ROOT

OUT = DATA / "processed"
GRAPHS = OUT / "graphs"
WORK = OUT / "phase3"
CHECKPOINT = WORK / "best.pt"

@contextmanager
def atomic(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        yield temporary
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

def write_json(path, value):
    with atomic(path) as tmp:
        tmp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf8")

def reaches(columns=None):
    return gpd.read_parquet(OUT / "reaches.parquet", columns=columns)

def inventory():
    return pd.read_csv(OUT / "basin_inventory.csv")

def write_table(path, table):
    with atomic(path) as tmp:
        table.to_parquet(tmp, index=False)
