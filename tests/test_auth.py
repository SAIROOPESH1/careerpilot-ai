def test_auth(client):
    assert client.get("/health").is_success
    assert client.post("/auth/logout").status_code in (401, 403)
    body = dict(email="test@example.com", password="short")
    assert client.post("/auth/register", json=body).status_code == 422
    body["password"] = "sample-password42"
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409
    assert (
        client.post(
            "/auth/login", json={**body, "password": "another-password"}
        ).status_code
        == 401
    )


def test_revocation(user):
    assert user.post("/auth/logout").is_success
    assert user.post("/auth/logout").status_code == 401
