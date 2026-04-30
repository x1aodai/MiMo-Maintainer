# MiMo Maintainer

面向开源项目的自动化 Issue 修复与 PR 生成 Agent。

它接收一个 GitHub 仓库地址，自动拉取 open issues，克隆并分析仓库，让 MiMo / OpenAI-compatible LLM 生成 patch，在 Docker 沙箱中运行测试、lint、build；如果失败，会把日志喂回模型二次修复。通过 Dashboard 展示任务状态、Token 消耗、测试结果和 PR 链接。

> 当前版本是可运行 MVP 脚手架，默认 `GITHUB_WRITE_ENABLED=false`，不会自动向 GitHub 写入 PR。确认权限与安全策略后再开启。

## 功能模块

- **Issue Collector**：输入 GitHub 仓库地址，拉取 open issues，并跳过 PR 类型 issue。
- **Repo Analyzer**：克隆仓库，读取 README、源码结构、依赖文件、测试命令。
- **MiMo Coding Agent**：构造上下文，调用 MiMo / LiteLLM / OpenAI-compatible API，生成 unified diff patch。
- **Test Runner**：在 Docker 沙箱中安装依赖并运行 test、lint、build；失败时自动进入下一轮修复。
- **PR Generator + Dashboard**：生成 commit/branch，可选 push + PR；前端展示状态、日志、Token、耗时、PR 链接。

## 技术栈

- 后端：Python + FastAPI + SQLAlchemy
- 任务队列：Celery + Redis；本地开发可用 FastAPI BackgroundTasks
- 数据库：SQLite 起步，可切 PostgreSQL
- 代码执行：Docker 沙箱
- 前端：Next.js + TypeScript
- 集成：GitHub REST API + OpenAI-compatible LLM API（可通过 LiteLLM 调 MiMo）
- 日志：记录 model、prompt tokens、completion tokens、耗时、任务 ID、产物链接

## 目录结构

```txt
mimo-maintainer/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── routers/         # API 路由
│   │   ├── services/        # GitHub、Repo 分析、Agent、Sandbox、PR
│   │   └── worker/          # Celery worker
│   └── tests/
├── frontend/                # Next.js Dashboard
├── configs/                 # MiMo / Cursor / Claude Code 配置模板
├── sandbox/                 # 沙箱 Dockerfile 示例
├── scripts/                 # 启动与初始化脚本
└── docker-compose.yml
```

## 快速开始：本地开发模式

### 1. 准备环境

你需要安装：

- Python 3.11+
- Node.js 20+
- Docker Desktop / Docker Engine
- Git

### 2. 配置环境变量

```bash
cp .env.example .env
```

至少配置：

```env
GITHUB_TOKEN=ghp_xxx
LLM_API_BASE_URL=http://localhost:4000/v1
LLM_API_KEY=sk-xxx
LLM_MODEL=xiaomi_mimo/mimo-v2-flash
LLM_PROVIDER=MiMo
```

如果你使用 LiteLLM Proxy 调 Xiaomi MiMo，可参考 `configs/litellm.yaml`。

### 3. 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问：<http://localhost:8000/docs>

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问：<http://localhost:3000>

## 使用 Docker Compose 启动

```bash
cp .env.example .env
# 编辑 .env 后运行
mkdir -p .mimo-workspace
docker compose up --build
```

默认服务：

- Frontend: <http://localhost:3000>
- Backend: <http://localhost:8000>
- Redis: localhost:6379

## Celery Worker 模式

本地开发可设置：

```env
USE_CELERY=false
```

生产/长任务建议：

```env
USE_CELERY=true
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1
```

并启动 worker：

```bash
cd backend
celery -A app.worker.celery_app.celery_app worker --loglevel=info
```

## API 示例

### 拉取仓库 open issues

```bash
curl -X POST http://localhost:8000/api/repositories/collect \
  -H 'Content-Type: application/json' \
  -d '{"repo_url":"https://github.com/pallets/flask","limit":10}'
```

### 创建修复任务

```bash
curl -X POST http://localhost:8000/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"repo_id":1,"issue_id":1,"create_pr":false}'
```

### 查看任务

```bash
curl http://localhost:8000/api/tasks
curl http://localhost:8000/api/tasks/1/logs
```

## GitHub 写入与 PR

默认不会推送 PR：

```env
GITHUB_WRITE_ENABLED=false
```

开启后需要 token 具备目标仓库写权限：

```env
GITHUB_WRITE_ENABLED=true
GITHUB_TOKEN=ghp_xxx
```

Agent 会创建分支：

```txt
mimo/issue-<issue_number>-<task_id>
```

然后 commit、push、调用 GitHub PR API 创建 Pull Request。

## 安全提示

自动化修复会克隆并执行第三方仓库代码，请务必：

1. 使用 Docker 沙箱，不要在宿主机直接跑测试。
2. 生产环境限制 CPU、内存、超时、网络和磁盘写入。
3. 不要把 GitHub token、LLM key 打进日志或前端。
4. 对 PR 自动创建设置人工审核开关。
5. 建议在隔离机器或 ephemeral runner 上运行。

## 支持的仓库类型

当前自动探测：

- Python：`pyproject.toml`、`requirements.txt`、`pytest.ini`
- Node/TypeScript：`package.json`
- Go：`go.mod`
- Rust：`Cargo.toml`

如果自动探测不到测试命令，可以在任务创建时传入：

```json
{
  "repo_id": 1,
  "issue_id": 2,
  "create_pr": false,
  "override_commands": ["pytest -q", "ruff check ."]
}
```

## MiMo / LiteLLM 配置

`configs/litellm.yaml` 示例：

```yaml
model_list:
  - model_name: xiaomi-mimo
    litellm_params:
      model: xiaomi_mimo/mimo-v2-flash
      api_key: os.environ/XIAOMI_MIMO_API_KEY
```

启动 LiteLLM 后：

```env
LLM_API_BASE_URL=http://localhost:4000/v1
LLM_API_KEY=sk-local
LLM_MODEL=xiaomi-mimo
```

## 后续迭代建议

- GitHub App 安装流，支持 fork PR。
- 更强的文件定位：embedding / ripgrep / AST 索引。
- Patch 验证：只允许修改仓库目录内文件，限制敏感文件。
- 多 Agent：Issue triage、Repo planner、Coder、Reviewer。
- Observability：OpenTelemetry + Prometheus + Grafana。
- PostgreSQL + Alembic 迁移。
- WebSocket/SSE 实时日志。
