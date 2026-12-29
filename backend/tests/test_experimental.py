import csv
import io
import pytest
from backend.app.services.data_loader import experimental_scores


def test_experimental_preview(client):
    scores = experimental_scores()
    if scores is None:
        pytest.skip("Generate the nationwide artifact for integration tests")
    root = "/api/v1/"
    args = {"experimental": True}
    first = client.get(root+"candidates",params={**args,"limit":2}).json()
    assert [r["nepal_rank"] for r in first] == [1,2]
    assert first[0]["proxy_score"] >= first[1]["proxy_score"]
    assert first[0]["experimental"] and not first[0]["is_ml_prediction"]
    assert "proxy_score" not in client.get(root+"candidates?limit=1").json()[0]
    point = "inspect?lat=28.5&lon=84"
    row = client.get(root+point+"&experimental=true").json()
    assert row["proxy_head_m"] == scores.loc[row["source_segment_id"],"proxy_head_m"]
    lines = client.get(root+"rivers?experimental=true&bbox=83,27,85,29&limit=1").json()
    assert "proxy_score" in lines["features"][0]["properties"]
    export = client.get(root+"candidates/experimental.csv?exclude_train=true")
    records = list(csv.DictReader(io.StringIO(export.text)))
    assert len(records) == (scores.split!="train").sum()
    assert all(r["split"] != "train" for r in records)



def test_terrain_reports(client):
    scores = experimental_scores()
    if scores is None or "edsr_rank" not in scores:
        pytest.skip("Generate Phase 4 comparisons to run the integration check")
    root = "/api/v1/"
    rows = client.get(root+"candidates?experimental=true&edsr=true&limit=100").json()
    assert [r["edsr_rank"] for r in rows] == list(range(1,101))
    for r in (rows[0],rows[-1]):
        url = root+"sites/"+str(r["source_segment_id"])
        samples = client.get(url+"/profile").json()
        for method in ("original","edsr"):
            z = samples[method]
            assert len(z)==21
            assert z[0]-z[-1] == pytest.approx(r[method+"_drop_m"])
        report = client.get(url+"/assessment.pdf")
        assert report.content.startswith(b"%PDF")
        assert "attachment" in report.headers["content-disposition"]
    assert client.get(root+"sites/0/profile").status_code == 404
    response = client.get(root+"candidates/experimental.csv?edsr=true&exclude_train=true")
    result = list(csv.DictReader(io.StringIO(response.text)))
    assert all(r["split"]!="train" for r in result)
    ranks = [int(float(r["edsr_rank"])) for r in result]
    assert ranks == sorted(ranks)
