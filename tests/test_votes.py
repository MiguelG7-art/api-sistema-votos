from concurrent.futures import ThreadPoolExecutor


def vote(client, headers, voter_id, candidate_id):
    return client.post(
        "/votes", json={"voter_id": voter_id, "candidate_id": candidate_id}, headers=headers
    )


def test_cast_vote_updates_voter_and_candidate(
    client, auth_headers, create_voter, create_candidate
):
    voter = create_voter()
    candidate = create_candidate()

    response = vote(client, auth_headers, voter["id"], candidate["id"])

    assert response.status_code == 201
    # Integridad: las 3 operaciones de la transacción quedaron aplicadas
    assert client.get(f"/voters/{voter['id']}", headers=auth_headers).json()["has_voted"] is True
    assert client.get(f"/candidates/{candidate['id']}").json()["votes"] == 1
    assert len(client.get("/votes", headers=auth_headers).json()) == 1


def test_voter_cannot_vote_twice(client, auth_headers, create_voter, create_candidate):
    voter = create_voter()
    first = create_candidate(document_number="20000001")
    second = create_candidate(document_number="20000002", name="Marta")
    vote(client, auth_headers, voter["id"], first["id"])

    response = vote(client, auth_headers, voter["id"], second["id"])

    assert response.status_code == 409
    assert client.get(f"/candidates/{second['id']}").json()["votes"] == 0


def test_vote_for_unknown_candidate_returns_404(client, auth_headers, create_voter):
    voter = create_voter()

    response = vote(client, auth_headers, voter["id"], 999)

    assert response.status_code == 404
    # El voto fallido no marcó al votante
    assert client.get(f"/voters/{voter['id']}", headers=auth_headers).json()["has_voted"] is False


def test_vote_from_unknown_voter_returns_404(client, auth_headers, create_candidate):
    candidate = create_candidate()

    assert vote(client, auth_headers, 999, candidate["id"]).status_code == 404


def test_simultaneous_votes_from_same_voter_count_once(
    client, auth_headers, create_voter, create_candidate
):
    voter = create_voter()
    candidate = create_candidate()

    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(
            pool.map(lambda _: vote(client, auth_headers, voter["id"], candidate["id"]).status_code, range(10))
        )

    assert codes.count(201) == 1
    assert codes.count(409) == 9
    assert client.get(f"/candidates/{candidate['id']}").json()["votes"] == 1


def test_statistics_without_votes(client, create_candidate):
    create_candidate()

    stats = client.get("/votes/statistics").json()

    assert stats["total_votes"] == 0
    assert stats["total_voters_who_voted"] == 0
    assert stats["results"][0]["percentage"] == 0.0


def test_statistics_percentages_and_order(client, auth_headers, create_voter, create_candidate):
    luis = create_candidate(document_number="20000001", name="Luis")
    marta = create_candidate(document_number="20000002", name="Marta")
    create_candidate(document_number="20000003", name="Nora")
    voters = [
        create_voter(document_number=f"{10000000 + i}", email=f"v{i}@example.com") for i in range(1, 4)
    ]
    vote(client, auth_headers, voters[0]["id"], marta["id"])
    vote(client, auth_headers, voters[1]["id"], luis["id"])
    vote(client, auth_headers, voters[2]["id"], luis["id"])

    stats = client.get("/votes/statistics").json()

    assert stats["total_votes"] == 3
    assert stats["total_voters_who_voted"] == 3
    assert [(r["name"], r["votes"], r["percentage"]) for r in stats["results"]] == [
        ("Luis", 2, 66.67),
        ("Marta", 1, 33.33),
        ("Nora", 0, 0.0),
    ]
