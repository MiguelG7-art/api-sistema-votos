def test_create_candidate_without_party(client, auth_headers):
    response = client.post(
        "/candidates",
        json={"document_number": "20000001", "name": "Luis", "party": ""},
        headers=auth_headers,
    )

    assert response.status_code == 201
    assert response.json()["party"] is None
    assert response.json()["votes"] == 0


def test_voter_cannot_register_as_candidate(client, auth_headers, create_voter):
    create_voter(document_number="10000001")

    response = client.post(
        "/candidates",
        json={"document_number": "10.000.001", "name": "Ana"},
        headers=auth_headers,
    )

    assert response.status_code == 409
    assert "votante" in response.json()["detail"]


def test_filter_candidates_by_party_ignores_case(client, create_candidate):
    create_candidate(document_number="20000001", name="Luis", party="Verde")
    create_candidate(document_number="20000002", name="Marta", party="Azul")

    response = client.get("/candidates?party=VERDE")

    assert [c["name"] for c in response.json()] == ["Luis"]


def test_get_unknown_candidate_returns_404(client):
    assert client.get("/candidates/999").status_code == 404


def test_cannot_delete_candidate_with_votes(client, auth_headers, create_voter, create_candidate):
    voter = create_voter()
    candidate = create_candidate()
    client.post(
        "/votes", json={"voter_id": voter["id"], "candidate_id": candidate["id"]}, headers=auth_headers
    )

    response = client.delete(f"/candidates/{candidate['id']}", headers=auth_headers)

    assert response.status_code == 409


def test_delete_candidate_without_votes(client, auth_headers, create_candidate):
    candidate = create_candidate()

    response = client.delete(f"/candidates/{candidate['id']}", headers=auth_headers)

    assert response.status_code == 204
