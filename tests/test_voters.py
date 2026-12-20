def test_create_voter_normalizes_document_and_email(client, auth_headers):
    response = client.post(
        "/voters",
        json={"document_number": "1.023.456.789 ", "name": " Ana ", "email": "Ana@Gmail.com"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["document_number"] == "1023456789"
    assert body["name"] == "Ana"
    assert body["email"] == "ana@gmail.com"
    assert body["has_voted"] is False


def test_duplicate_document_returns_409(client, auth_headers, create_voter):
    create_voter(document_number="10000001")

    response = client.post(
        "/voters",
        json={"document_number": "10.000.001", "name": "Otra", "email": "otra@example.com"},
        headers=auth_headers,
    )

    assert response.status_code == 409


def test_duplicate_email_ignores_case(client, auth_headers, create_voter):
    create_voter(email="ana@example.com")

    response = client.post(
        "/voters",
        json={"document_number": "99999999", "name": "Otra", "email": "ANA@example.com"},
        headers=auth_headers,
    )

    assert response.status_code == 409


def test_invalid_email_returns_422(client, auth_headers):
    response = client.post(
        "/voters",
        json={"document_number": "10000001", "name": "Ana", "email": "not-an-email"},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_candidate_cannot_register_as_voter(client, auth_headers, create_candidate):
    create_candidate(document_number="20000001")

    response = client.post(
        "/voters",
        json={"document_number": "20000001", "name": "Luis", "email": "luis@example.com"},
        headers=auth_headers,
    )

    assert response.status_code == 409
    assert "candidato" in response.json()["detail"]


def test_get_unknown_voter_returns_404(client, auth_headers):
    response = client.get("/voters/999", headers=auth_headers)

    assert response.status_code == 404


def test_list_voters_supports_pagination_and_filters(client, auth_headers, create_voter):
    for i in range(1, 16):
        create_voter(document_number=f"{10000000 + i}", name=f"Voter {i}", email=f"v{i}@example.com")

    page_2 = client.get("/voters?skip=10&limit=10", headers=auth_headers).json()
    by_name = client.get("/voters?name=voter 1", headers=auth_headers).json()

    assert [v["id"] for v in page_2] == [11, 12, 13, 14, 15]
    # "Voter 1", "Voter 10" ... "Voter 15"
    assert len(by_name) == 7
    assert client.get("/voters?limit=500", headers=auth_headers).status_code == 422


def test_delete_voter_without_vote(client, auth_headers, create_voter):
    voter = create_voter()

    response = client.delete(f"/voters/{voter['id']}", headers=auth_headers)

    assert response.status_code == 204
    assert client.get(f"/voters/{voter['id']}", headers=auth_headers).status_code == 404


def test_cannot_delete_voter_who_already_voted(
    client, auth_headers, create_voter, create_candidate
):
    voter = create_voter()
    candidate = create_candidate()
    client.post(
        "/votes", json={"voter_id": voter["id"], "candidate_id": candidate["id"]}, headers=auth_headers
    )

    response = client.delete(f"/voters/{voter['id']}", headers=auth_headers)

    assert response.status_code == 409
