import pytest


async def test_register_success(client):
    r = await client.post("/auth/register", json={"username": "alice", "password": "123456"})
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "alice"
    assert "password" not in body
    assert "password_hash" not in body


async def test_register_duplicate_username(client):
    await client.post("/auth/register", json={"username": "alice", "password": "123456"})
    r = await client.post("/auth/register", json={"username": "alice", "password": "123456"})
    assert r.status_code == 409


@pytest.mark.parametrize("password", ["123", "1" * 33])
async def test_register_invalid_password(client, password):
    r = await client.post("/auth/register", json={"username": "bob", "password": password})
    assert r.status_code == 422


async def test_login_returns_token(client):
    await client.post("/auth/register", json={"username": "alice", "password": "123456"})
    r = await client.post("/auth/login", json={"username": "alice", "password": "123456"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


async def test_login_wrong_password(client):
    await client.post("/auth/register", json={"username": "alice", "password": "123456"})
    r = await client.post("/auth/login", json={"username": "alice", "password": "wrong123"})
    assert r.status_code == 401


async def test_login_unknown_user_same_message(client):
    """用户不存在和密码错误必须返回同一条消息，避免用户名枚举。"""
    r = await client.post("/auth/login", json={"username": "nobody", "password": "123456"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Incorrect username or password"


async def test_protected_endpoint_without_token(client):
    assert (await client.get("/knowledge")).status_code == 401
    assert (await client.get("/users")).status_code == 401
    assert (await client.get("/user/me")).status_code == 401


async def test_protected_endpoint_with_bad_token(client):
    headers = {"Authorization": "Bearer not-a-real-token"}
    assert (await client.get("/knowledge", headers=headers)).status_code == 401


async def test_user_me(client, make_auth):
    headers = await make_auth("carol")
    r = await client.get("/user/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["username"] == "carol"