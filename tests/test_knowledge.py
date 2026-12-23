import pytest


async def test_create_knowledge(client, make_auth):
    headers = await make_auth()
    r = await client.post("/knowledge", json={"title": "第一条", "content": "内容"}, headers=headers)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "第一条"
    assert body["user_id"] == (await client.get("/user/me", headers=headers)).json()["id"]
    assert body["created_at"]


@pytest.mark.parametrize("payload", [
    {"title": "", "content": "x"},
    {"title": "x", "content": ""},
    {"title": "x"},
])
async def test_create_knowledge_invalid_body(client, make_auth, payload):
    headers = await make_auth()
    r = await client.post("/knowledge", json=payload, headers=headers)
    assert r.status_code == 422


async def test_list_only_own_items(client, make_auth):
    alice = await make_auth("alice")
    bob = await make_auth("bob")
    await client.post("/knowledge", json={"title": "a1", "content": "c"}, headers=alice)
    await client.post("/knowledge", json={"title": "b1", "content": "c"}, headers=bob)

    r = await client.get("/knowledge", headers=alice)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert [i["title"] for i in body["items"]] == ["a1"]


async def test_pagination(client, make_auth):
    headers = await make_auth()
    for i in range(3):
        await client.post("/knowledge", json={"title": f"t{i}", "content": "c"}, headers=headers)

    r = await client.get("/knowledge?page=1&page_size=2", headers=headers)
    body = r.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    # 最新的排前面
    assert body["items"][0]["title"] == "t2"

    r2 = await client.get("/knowledge?page=2&page_size=2", headers=headers)
    assert len(r2.json()["items"]) == 1


async def test_get_own_item(client, make_auth):
    headers = await make_auth()
    item = (await client.post("/knowledge", json={"title": "t", "content": "c"}, headers=headers)).json()
    r = await client.get(f"/knowledge/{item['id']}", headers=headers)
    assert r.status_code == 200
    assert r.json()["id"] == item["id"]


async def test_cannot_read_others_item(client, make_auth):
    alice = await make_auth("alice")
    bob = await make_auth("bob")
    item = (await client.post("/knowledge", json={"title": "t", "content": "c"}, headers=alice)).json()

    r = await client.get(f"/knowledge/{item['id']}", headers=bob)
    assert r.status_code == 404
    assert r.json()["detail"] == "Knowledge not found"


async def test_cannot_delete_others_item(client, make_auth):
    alice = await make_auth("alice")
    bob = await make_auth("bob")
    item = (await client.post("/knowledge", json={"title": "t", "content": "c"}, headers=alice)).json()

    assert (await client.delete(f"/knowledge/{item['id']}", headers=bob)).status_code == 404
    # 确认还在
    assert (await client.get(f"/knowledge/{item['id']}", headers=alice)).status_code == 200


async def test_update_own_item(client, make_auth):
    headers = await make_auth()
    item = (await client.post("/knowledge", json={"title": "old", "content": "c"}, headers=headers)).json()

    r = await client.put(f"/knowledge/{item['id']}", json={"title": "new", "content": "c2"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["title"] == "new"
    assert r.json()["content"] == "c2"


async def test_delete_own_item(client, make_auth):
    headers = await make_auth()
    item = (await client.post("/knowledge", json={"title": "t", "content": "c"}, headers=headers)).json()

    assert (await client.delete(f"/knowledge/{item['id']}", headers=headers)).status_code == 200
    assert (await client.get(f"/knowledge/{item['id']}", headers=headers)).status_code == 404


async def test_cannot_update_others_profile(client, make_auth):
    alice = await make_auth("alice")
    bob = await make_auth("bob")
    bob_id = (await client.get("/user/me", headers=bob)).json()["id"]

    r = await client.put(f"/user/{bob_id}", json={"username": "hacked"}, headers=alice)
    assert r.status_code == 403


async def test_search_matches_title_or_content(client, make_auth):
    headers = await make_auth()
    await client.post("/knowledge", json={"title": "Python 笔记", "content": "x"}, headers=headers)
    await client.post("/knowledge", json={"title": "数据库", "content": "MySQL 索引"}, headers=headers)
    await client.post("/knowledge", json={"title": "其他", "content": "无关"}, headers=headers)

    r = await client.get("/knowledge", params={"keyword": "python"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["title"] == "Python 笔记"

    r = await client.get("/knowledge", params={"keyword": "MySQL"}, headers=headers)
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["title"] == "数据库"


async def test_search_does_not_leak_others_items(client, make_auth):
    alice = await make_auth("alice")
    bob = await make_auth("bob")
    await client.post("/knowledge", json={"title": "secret python", "content": "x"}, headers=alice)

    r = await client.get("/knowledge", params={"keyword": "python"}, headers=bob)
    assert r.json()["total"] == 0


async def test_search_escapes_wildcards(client, make_auth):
    headers = await make_auth()
    await client.post("/knowledge", json={"title": "100% 完成", "content": "x"}, headers=headers)
    await client.post("/knowledge", json={"title": "abc", "content": "y"}, headers=headers)

    r = await client.get("/knowledge", params={"keyword": "100%"}, headers=headers)
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["title"] == "100% 完成"