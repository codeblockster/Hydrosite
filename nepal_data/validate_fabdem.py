"""Validate selected FABDEM tiles and compare availability with the current network."""
import json
import numpy as np
import rasterio
from nepal_data.acquire import RAW, ROOT, digest
from model_integration.common import write_json


def main():
    report = {
        "source": "https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn",
        "doi": "10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn",
        "version": "FABDEM V1-2",
        "license": "CC BY-NC-SA 4.0; verify commercial-use terms",
        "comparison_role": "Bare-earth comparison terrain source; no replacement of Copernicus-derived labels yet",
        "tiles": [], "training_approved": False,
    }
    for path in sorted((RAW / "fabdem").glob("*.tif")):
        with rasterio.open(path) as src:
            values = src.read(1, masked=True, out_shape=(512, 512))
            report["tiles"].append({"path": str(path.relative_to(ROOT)), "shape": [src.height, src.width],
                "crs": str(src.crs), "bounds": list(src.bounds), "resolution": list(src.res),
                "valid_fraction": float(values.count() / values.size), "sha256": digest(path)})
    report["limitation"] = "Only selected 1-degree tiles are downloaded. FABDEM is modeled bare-earth terrain derived from Copernicus, not surveyed hydraulic head; compare against independent references before using endpoint drops."
    write_json(ROOT / "research/training_handoff/fabdem_validation.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
