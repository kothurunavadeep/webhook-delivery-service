V = "/api/v1"


def test_register_login_and_me(client):
    body = {"email": "a@b.com", "password": "password123"}
    assert client.post(f"{V}/auth/register", json=body).status_code == 201
    assert client.post(f"{V}/auth/register", json=body).status_code == 409
    token = client.post(f"{V}/auth/login", json=body).json()["access_token"]
    me = client.get(f"{V}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == "a@b.com"
    assert client.post(f"{V}/auth/login", json={**body, "password": "wrongpass1"}).status_code == 401


def test_endpoint_crud_and_isolation(client, auth):
    r = client.post(f"{V}/endpoints", json={"url": "https://example.com/hook"}, headers=auth)
    assert r.status_code == 201 and r.json()["secret"].startswith("whsec_")
    ep_id = r.json()["id"]
    assert client.patch(f"{V}/endpoints/{ep_id}", json={"is_active": False}, headers=auth).json()["is_active"] is False

    other = client.post(f"{V}/auth/register", json={"email": "x@y.com", "password": "password123"}).json()
    other_h = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.get(f"{V}/endpoints/{ep_id}", headers=other_h).status_code == 404  # tenant isolation
    assert client.post(f"{V}/endpoints", json={"url": "not-a-url"}, headers=auth).status_code == 422


def test_ingest_fans_out_to_matching_endpoints_only(client, auth, api_key, _no_broker):
    client.post(f"{V}/endpoints", json={"url": "https://a.example/h", "event_types": ["order.paid"]}, headers=auth)
    client.post(f"{V}/endpoints", json={"url": "https://b.example/h", "event_types": ["user.created"]}, headers=auth)
    client.post(f"{V}/endpoints", json={"url": "https://c.example/h"}, headers=auth)  # all events

    r = client.post(f"{V}/events", json={"event_type": "order.paid", "payload": {"id": 1}},
                    headers={"X-API-Key": api_key})
    assert r.status_code == 202 and r.json()["deliveries"] == 2
    assert len(_no_broker) == 2


def test_idempotency_key_prevents_duplicates(client, auth, api_key, _no_broker):
    client.post(f"{V}/endpoints", json={"url": "https://a.example/h"}, headers=auth)
    payload = {"event_type": "order.paid", "payload": {}, "idempotency_key": "order-42"}
    first = client.post(f"{V}/events", json=payload, headers={"X-API-Key": api_key})
    second = client.post(f"{V}/events", json=payload, headers={"X-API-Key": api_key})
    assert first.status_code == 202 and second.status_code == 200
    assert second.json()["duplicate"] is True and second.json()["id"] == first.json()["id"]
    assert len(_no_broker) == 1


def test_ingest_requires_valid_key(client):
    r = client.post(f"{V}/events", json={"event_type": "x", "payload": {}}, headers={"X-API-Key": "nope"})
    assert r.status_code == 401
