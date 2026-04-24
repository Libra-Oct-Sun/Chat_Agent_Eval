# Evaluation API

这是一个只保留 FastAPI 形式的本地评测后端。

当前仓库对外只提供一种使用方式：启动 HTTP API，然后通过接口提交评测任务。

支持的评测模式：

- 多轮评测
- RAG 评测
- 多轮 + RAG 组合评测
- 同步调用
- 批量调用
- 异步任务调用

真实评测实现现已内置到 [eval_api/internal_eval](eval_api/internal_eval) 下，API 运行路径不再依赖顶层的 `multi_turn_eval`、`rag_eval`、`shared_eval` 包。

当前 `eval_api` 已将底层评测流水线入口统一收口到 [eval_api/internal_pipelines.py](eval_api/internal_pipelines.py)，API 编排层只依赖内部评测实现。

## `eval_api` 当前结构

为了便于维护和阅读，`eval_api` 现在按职责拆分：

```text
eval_api/
  app.py                    # 应用工厂，只负责装配依赖
  api/
    routes.py              # HTTP 路由聚合入口
    evaluation_routes.py   # 同步评测路由
    task_routes.py         # 异步任务路由
    system_routes.py       # 系统与查询路由
  core/
    progress.py            # 批量任务进度公共逻辑
    report_builders.py     # artifact / HTML / CSV 组装
  schemas/
    base.py                # 共享 schema 类型
    requests.py            # 请求模型
    responses.py           # 响应模型
    tasks.py               # 任务状态模型
  service/                 # 兼容 facade 包 / 稳定导入入口
  services/
    single.py              # 单条评测编排
    batch.py               # 批量评测编排
    helpers.py             # 共享辅助逻辑
  storage/
    local_store.py         # 本地文件存储层
  tasks/
    manager.py             # 异步任务管理器
  models.py                # 兼容导出层（保留旧导入）
  internal_pipelines.py    # API 与真实评测实现之间的适配层
  internal_eval/           # 内置真实评测实现
```

职责划分原则：

- `app.py` 不承载具体路由细节
- `routes.py` 只负责聚合，不承载所有路由细节
- HTTP 路由按“评测 / 任务 / 系统”三个领域拆开
- `service/` 只保留稳定导入面，真实编排逻辑进入 `services/`
- schema 已拆分为 requests / responses / tasks 三类，便于查找
- 大段 HTML / CSV 生成逻辑从 `service/` 对外入口中拆出
- 存储、任务、schema 各自独立维护

如果需要了解内部实现细节，可继续查看 [eval_api/README.md](eval_api/README.md)。

## 运行方式

### 配置 API Key

首次运行前，需要配置 LLM API Key：

```bash
# 方式 1：复制配置文件模板
cp eval_api/config.yaml.example eval_api/config.yaml
# 然后编辑 config.yaml 填入你的 API Key

# 方式 2：使用环境变量
export OPENAI_API_KEY="sk-your-api-key"
```

详细配置说明请查看 [CONFIG.md](CONFIG.md)。

### 启动 API

```bash
# 方式 1：使用模块方式（推荐）
python -m eval_api

# 方式 2：使用兼容入口
python main.py
```

或：

```bash
python -m eval_api api
```

默认地址：

- `http://127.0.0.1:8000`
- OpenAPI 文档：`http://127.0.0.1:8000/docs`

## API 能力

### 配置管理

- `GET /api/v1/config` - 获取配置（敏感信息已遮蔽）
- `PUT /api/v1/config` - 更新配置
- `POST /api/v1/config/reload` - 重新加载配置
- `GET /api/v1/config/llm` - 获取 LLM 配置
- `PUT /api/v1/config/llm` - 更新 LLM 配置
- `GET /api/v1/config/embedding` - 获取 Embedding 配置
- `PUT /api/v1/config/embedding` - 更新 Embedding 配置

### 同步评测

- `POST /api/v1/evaluations/multi-turn`
- `POST /api/v1/evaluations/multi-turn/batch`
- `POST /api/v1/evaluations/rag`
- `POST /api/v1/evaluations/rag/batch`
- `POST /api/v1/evaluations/combined`
- `POST /api/v1/evaluations/combined/batch`

### 结果查询与产物下载

- `GET /api/v1/evaluations`
- `GET /api/v1/evaluations/{evaluation_id}`
- `GET /api/v1/evaluations/{evaluation_id}/artifacts/{artifact_name}`

### 异步任务

- `POST /api/v1/tasks/multi-turn`
- `POST /api/v1/tasks/multi-turn/batch`
- `POST /api/v1/tasks/rag`
- `POST /api/v1/tasks/rag/batch`
- `POST /api/v1/tasks/combined`
- `POST /api/v1/tasks/combined/batch`
- `GET /api/v1/tasks/{task_id}`
- `POST /api/v1/tasks/{task_id}/cancel`

### 健康检查

- `GET /health`

## 推荐阅读顺序

如果第一次接手这个项目，建议按以下顺序阅读：

1. [main.py](main.py)
2. [eval_api/app.py](eval_api/app.py)
3. [eval_api/api/routes.py](eval_api/api/routes.py)
4. [eval_api/service](eval_api/service)
5. [eval_api/storage](eval_api/storage)
6. [eval_api/tasks](eval_api/tasks)
7. [eval_api/internal_pipelines.py](eval_api/internal_pipelines.py)

## 本地存储

- 默认落盘目录：`eval_api/storage_data/api_runs`
- 任务状态目录：`eval_api/storage_data/api_runs/_tasks`
- 可通过环境变量 `EVAL_API_STORAGE_DIR` 覆盖

同步和异步模式都会复用同一套本地文件存储。

## 任务状态字段

异步任务状态中包含：

- `status`：`pending` / `running` / `completed` / `failed` / `cancelled`
- `created_at`
- `started_at`
- `finished_at`
- `progress_total`
- `progress_completed`
- `progress_percent`
- `progress_items`
- `cancellable`
- `cancel_reason`

其中 `progress_items` 用于批量任务的逐子项进度明细。

## 组合批量汇总页

组合批量评测会额外生成 HTML 汇总页，包含：

- 状态统计卡
- 多轮 / RAG 子能力成功率
- 按状态筛选
- 按任务名搜索
- “只看失败项”快捷按钮
- JSON / CSV 导出入口

## 请求示例

### 多轮评测

```json
{
  "name": "mt-demo",
  "case_data": {
    "task_id": "机票预订_001",
    "scenario_category": "standard_flow",
    "dialog_flow": [],
    "exception_cases": [],
    "success_criteria": []
  },
  "persist": true
}
```

### RAG 评测

```json
{
  "name": "rag-demo",
  "case_data": {
    "task_id": "rag_case_001",
    "question": "李白的出生地是哪？",
    "answer": "李白出生于碎叶城。",
    "contexts": ["李白出生于碎叶城。"]
  },
  "persist": true
}
```

### 组合评测

```json
{
  "name": "combined-demo",
  "multi_turn_case": {
    "task_id": "mt_001",
    "scenario_category": "standard_flow",
    "dialog_flow": [],
    "exception_cases": [],
    "success_criteria": []
  },
  "rag_case": {
    "task_id": "rag_001",
    "question": "李白的出生地是哪？",
    "answer": "李白出生于碎叶城。",
    "contexts": ["李白出生于碎叶城。"]
  },
  "persist": true
}
```

### 取消异步任务

```bash
curl -X POST http://127.0.0.1:8000/api/v1/tasks/{task_id}/cancel
```

## 前端界面

基于 React 18 + TypeScript 构建的企业级评测系统前端界面。

### 快速启动前端

```bash
cd frontend
npm install
npm run dev
```

前端将运行在 `http://localhost:3000`，并自动代理后端 API 请求到 `http://localhost:8000`。

详细说明请查看 [frontend/README.md](frontend/README.md)。

### 同时运行前后端

1. 启动后端 API（终端 1）：
```bash
python main.py
```

2. 启动前端开发服务器（终端 2）：
```bash
cd frontend
npm run dev
```

3. 访问 `http://localhost:3000` 使用完整系统

## 测试

当前 API 回归测试位于 [eval_api/tests/test_eval_api.py](eval_api/tests/test_eval_api.py)。

如需运行：

```bash
pytest eval_api/tests/test_eval_api.py
```
