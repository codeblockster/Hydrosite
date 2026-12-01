def test_model_status(client):
    s=client.get("/api/v1/model/status").json()
    assert s["trained"] is True  # Exploratory proxy model is trained
    assert s["independently_validated"] is False  # But not independently validated
    assert s["labels"] > 0  # Proxy labels exist
    assert client.get("/api/v1/health").is_success
