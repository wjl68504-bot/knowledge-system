# Knowledge System Backend

基于 **FastAPI + MySQL + SQLAlchemy 2.0（异步）** 的个人知识库后端服务。

## 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI（路由分层 / 依赖注入 / Swagger 自动文档） |
| 数据校验 | Pydantic v2（请求模型、响应模型、参数校验） |
| ORM | SQLAlchemy 2.0 异步（AsyncSession + aiomysql） |
| 数据库 | MySQL 8.0 |

## 目录结构

```
app/
├── main.py                 # 应用入口：创建 app、启动建表、挂载路由
├── models.py               # ORM 模型（表结构）
├── schemas.py              # Pydantic 模型（请求 / 响应 / 分页）
├── database/
│   └── connection.py       # 引擎、会话工厂、get_db 依赖
└── routers/
    └── user.py             # 用户模块接口
```

## 快速开始

```bash
# 1. 创建并激活虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置数据库：复制 .env.example 为 .env 并填写自己的连接信息
# 4. 启动服务
uvicorn app.main:app --reload
```

打开 <http://127.0.0.1:8000/docs> 查看并调试接口。

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 数据库连通性检查 |
| POST | `/user` | 创建用户 |
| GET | `/users` | 用户分页列表（`page`、`page_size`） |
| GET | `/user/{user_id}` | 查询单个用户 |
| PUT | `/user/{user_id}` | 修改用户 |
| DELETE | `/user/{user_id}` | 删除用户 |

分页响应结构：

```json
{
  "total": 2,
  "page": 1,
  "page_size": 10,
  "items": [{ "id": 1, "username": "demo" }]
}
```

## 设计说明

- **异步会话**：`async_sessionmaker(expire_on_commit=False)`，避免提交后访问属性触发异步懒加载（`MissingGreenlet`）。
- **会话生命周期**：`get_db` 用 `async generator` + `Depends` 管理，请求结束自动关闭。
- **响应字段白名单**：`response_model` 只输出模型声明的字段，敏感字段不会回传。
- **参数校验**：`Field` / `Query(ge, le)` 在框架层完成，非法参数统一返回 422。

## 开发进度

- [x] 用户模块 CRUD
- [x] 分页查询（含总数）
- [x] Pydantic 请求 / 响应模型与参数校验
- [x] 路由分层（APIRouter）
- [ ] 知识条目与用户的一对多关系
- [ ] 注册登录（密码哈希）与 JWT 认证
- [ ] 权限控制（仅能操作自己的数据）
- [ ] 单元测试与 Docker 部署