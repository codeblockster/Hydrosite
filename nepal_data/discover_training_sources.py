"""Acquire bounded public catalog metadata, never imply imagery was downloaded."""
import json
from urllib.parse import urlencode
from nepal_data.acquire import Acquisition, ROOT
from model_integration.common import write_json


def discover():
    acquisition = Acquisition()
    query = urlencode({"collections": "sentinel-2-l2a", "bbox": "86.8,27.3,87.5,28.0",
                       "datetime": "2025-10-01T00:00:00Z/2025-11-30T23:59:59Z", "limit": 10})
    sources = [
        ("training_discovery/sentinel_catalog.json", "https://planetarycomputer.microsoft.com/api/stac/v1/search?" + query,
         "Catalog metadata only; review collection license before asset acquisition"),
        ("training_discovery/worldcover_collection.json", "https://planetarycomputer.microsoft.com/api/stac/v1/collections/esa-worldcover",
         "Collection metadata; follow linked license for raster use"),
        ("training_discovery/geofabrik_nepal.html", "https://download.geofabrik.de/asia/nepal.html", "OSM ODbL; catalog page only"),
    ]
    results = []
    for key, url, license_note in sources:
        try:
            path = acquisition.small(key, url, license_note, "pretraining discovery snapshot")
            row = {"source": url, "status": "metadata_acquired", "path": str(path.relative_to(ROOT))}
            if key.endswith("sentinel_catalog.json"):
                data = json.loads(path.read_text())
                row["items"] = [{"id": x["id"], "datetime": x["properties"].get("datetime"),
                                  "cloud_cover": x["properties"].get("eo:cloud_cover"),
                                  "assets": list(x["assets"])} for x in data.get("features", [])]
                row["scope"] = "Arun/Koshi pilot catalog, maximum ten items; no pixel or cloud-mask validation"
            results.append(row)
        except Exception as exc:
            results.append({"source": url, "status": "access_failed", "error": str(exc)})
    write_json(ROOT / "research/training_handoff/source_discovery.json", results)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    discover()
