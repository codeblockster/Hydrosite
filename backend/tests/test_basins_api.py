def test_named_basins(client):
    f=client.get("/api/v1/basins").json()["features"]
    assert sum(x["geometry"] is not None and "OTHER" not in x["properties"]["basin_id"] for x in f)>=9
    assert all("tier" in x["properties"] for x in f)
