def test_bounded_view(client):
    assert client.get("/api/v1/rivers").status_code==400
    data=client.get("/api/v1/rivers?bbox=83,27,85,29").json()
    assert data["type"]=="FeatureCollection" and 0<len(data["features"])<=2000
