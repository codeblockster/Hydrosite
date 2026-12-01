def test_inspect(client):
    row=client.get("/api/v1/inspect?lat=28.5&lon=84.0").json()
    assert row["source_segment_id"]>0 and row["terrain_min_m"]<=row["terrain_max_m"]
    assert row["data_limitations"] and row["is_ml_prediction"] is False

def test_screening_status(client):
    row=client.get("/api/v1/candidates?limit=1").json()[0]
    assert row["tier"] and not row["is_ml_prediction"] and row["data_limitations"]
