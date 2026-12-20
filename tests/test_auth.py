def test_login_with_valid_credentials_returns_token(client):
    response = client.post("/auth/login", data={"username": "admin", "password": "admin123"})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_with_wrong_password_returns_401(client):
    response = client.post("/auth/login", data={"username": "admin", "password": "wrong"})

    assert response.status_code == 401


def test_protected_endpoints_require_token(client):
    assert client.get("/voters").status_code == 401
    assert client.post("/votes", json={"voter_id": 1, "candidate_id": 1}).status_code == 401
    assert client.get("/votes").status_code == 401


def test_invalid_token_is_rejected(client):
    response = client.get("/voters", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401


def test_public_endpoints_do_not_require_token(client):
    assert client.get("/candidates").status_code == 200
    assert client.get("/votes/statistics").status_code == 200
