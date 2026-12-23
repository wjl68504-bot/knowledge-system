# Knowledge System Backend

基于 **FastAPI + MySQL + SQLAlchemy 2.0（异步）** 的个人知识库后端服务：用户注册登录后，可以管理属于自己
的知识条目，接口通过 JWT 鉴权，只能读写自己的数据。

## 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI（路由分层 / 依赖注入 / Swagger 自动文档） |
| 数据校验 | Pydantic v2（请求模型、响应模型、参数校验） |
| ORM | SQLAlchemy 2.0 异步（AsyncSession + aiomysql） |
| 认证 | bcrypt 密码哈希 + JWT（PyJWT） |
| 数据库 | MySQL 8.0 |
| 测试 | pytest + pytest-asyncio + httpx（ASGI 直连，不启动真实端口） |
| 部署 | Docker + docker-compose |

## 目录结构

```
app/
├── main.py                 # 应用入口：lifespan 建表、挂载路由
├── config.py               # 配置：读取 .env（密钥、过期时间）
├── models.py               # ORM 模型：users / knowledge（一对多）
├── schemas.py              # Pydantic 模型（请求 / 响应 / 分页）
├── database/
│   └── connection.py       # 引擎、会话工厂、get_db 依赖
└── routers/
    ├── auth.py             # 注册、登录、get_current_user 依赖
    ├── user.py             # 用户资料接口（需登录）
    └── knowledge.py        # 知识条目接口（需登录，且只能操作自己的）

tests/
├── conftest.py             # 测试库建库建表、依赖覆盖、客户端与登录夹具
├── test_auth.py            # 注册 / 登录 / 未认证
└── test_knowledge.py       # 条目 CRUD + 越权隔离 + 分页

Dockerfile / docker-compose.yml / requirements-dev.txt / pytest.ini
```

## 快速开始

```bash
# 1. 创建并激活虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置：复制 .env.example 为 .env，填写数据库信息和 SECRET_KEY
#    SECRET_KEY 生成：python -c "import secrets; print(secrets.token_hex(32))"

# 4. 启动服务
uvicorn app.main:app --reload
```

打开 <http://127.0.0.1:8000/docs>。带锁标记的接口需要先登录，把返回的 token 填进右上角
**Authorize** 再调用。

## 接口一览

### 认证（公开）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/auth/register` | 注册，密码以 bcrypt 哈希存储 |
| POST | `/auth/login` | 登录，返回 JWT（默认 60 分钟过期） |

### 知识条目（需要登录）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/knowledge` | 新建条目，归属当前用户 |
| GET | `/knowledge` | 分页列出自己的条目，支持 `keyword` 按标题/内容模糊搜索 |
| GET | `/knowledge/{item_id}` | 查看自己的某条 |
| PUT | `/knowledge/{item_id}` | 修改自己的某条 |
| DELETE | `/knowledge/{item_id}` | 删除自己的某条 |

### 用户（需要登录）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/user/me` | 当前登录用户信息 |
| GET | `/users` | 用户分页列表 |
| GET | `/user/{user_id}` | 查询指定用户 |
| PUT | `/user/{user_id}` | 修改资料（只能改自己，否则 403） |
| DELETE | `/user/{user_id}` | 注销账号（只能删自己，否则 403） |

分页响应结构：

```json
{
  "total": 2,
  "page": 1,
  "page_size": 10,
  "items": [{ "id": 1, "username": "demo" }]
}
```

## 测试

```bash
pip install -r requirements-dev.txt
pytest
```

```
22 passed in 8.9s
```

测试特性：

- 使用**独立的测试库** `knowledge_system_test`（自动创建、自动建表），不污染开发库；
- 通过 `app.dependency_overrides[get_db]` 把数据库依赖替换成测试库会话；
- 用 `NullPool` 避免异步测试中连接跨事件循环复用（`Event loop is closed`）；
- 每个用例前清空表，用例之间互不影响；
- 覆盖越权场景：他人条目返回 404、改他人资料返回 403、无 token 返回 401。

## Docker 部署

```bash
docker compose up -d --build
# API:    http://127.0.0.1:8000/docs
# MySQL:  127.0.0.1:3307 (root/rootpass)
```

说明：

- `db` 服务带 healthcheck，`api` 通过 `depends_on: condition: service_healthy` 等 MySQL 就绪后再启动；
- 容器内通过环境变量注入数据库配置与 `SECRET_KEY`，不依赖 `.env` 文件；
- 宿主机端口用 **3307**，避免和本机已安装的 MySQL（3306）冲突；
- 数据持久化在 `mysql_data` 卷中，`docker compose down` 不会丢数据（加 `-v` 才会删）。

## 设计说明

- **异步会话**：`async_sessionmaker(expire_on_commit=False)`，避免提交后访问属性触发异步懒加载（`MissingGreenlet`）。
- **会话生命周期**：`get_db` 用 `async generator` + `Depends` 管理，请求结束自动关闭。
- **密码存储**：bcrypt + 随机盐，数据库只存哈希；校验用 `checkpw`，不存明文、不可逆。
- **认证方式**：登录签发 HS256 JWT（payload 只放 `sub` 和 `exp`，不放敏感信息），
  用 `HTTPBearer` 从 `Authorization: Bearer <token>` 中取 token。
- **路由级依赖**：`user.py` 里 `APIRouter(dependencies=[Depends(get_current_user)])`，一处声明、整组接口受保护。
- **越权防护**：条目按 `user_id` 过滤；访问他人资源统一返回 **404**（不暴露资源是否存在），
  修改他人资料返回 **403**。
- **响应字段白名单**：`response_model` 只输出模型声明的字段，`password_hash` 永远不会出现在响应里。

## 开发记录

- **2026-12-09** 完成用户模块、知识条目一对多关系、JWT 鉴权与越权校验；补 22 个 pytest 用例与 Docker 配置。
- **2026-12-15** Swagger 接口按模块分组（认证 / 用户 / 知识条目），便于联调时定位；README 补充开发记录。
- **2026-12-23** 知识条目列表支持 `keyword` 关键词搜索（标题或内容，转义 `%` / `_` 通配符），补 3 个搜索用例。

## 开发进度

- [x] 用户模块 CRUD 与分页
- [x] Pydantic 请求 / 响应模型与参数校验
- [x] 路由分层（APIRouter）
- [x] 知识条目与用户的一对多关系
- [x] 注册登录（bcrypt 哈希）
- [x] JWT 认证与越权校验
- [x] pytest 测试（22 个用例）
- [x] Docker 化（Dockerfile + docker-compose）
- [ ] 部署到云服务器
- [ ] Redis 缓存