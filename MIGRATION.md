# 项目结构迁移说明

## 变更内容

为了更好的项目组织，我们将以下内容移入了 `eval_api/` 目录：

1. `main.py` → `eval_api/__main__.py`
2. `storage/` → `eval_api/storage_data/`
3. `tests/` → `eval_api/tests/`

## 启动方式变更

### 之前

```bash
python main.py
```

### 现在（推荐）

```bash
python -m eval_api
```

### 兼容方式

根目录保留了一个兼容的 `main.py`，仍然可以使用：

```bash
python main.py
```

## 测试运行变更

### 之前

```bash
pytest tests/test_eval_api.py
```

### 现在

```bash
pytest eval_api/tests/test_eval_api.py
```

## 存储目录变更

### 之前

- 默认存储目录：`storage/api_runs`
- 任务目录：`storage/api_runs/_tasks`

### 现在

- 默认存储目录：`eval_api/storage_data/api_runs`
- 任务目录：`eval_api/storage_data/api_runs/_tasks`

环境变量 `EVAL_API_STORAGE_DIR` 仍然可以覆盖默认路径。

## 项目结构

```
multi_turn_eval/
├── eval_api/                    # 核心包（所有代码都在这里）
│   ├── __main__.py             # 模块入口（新）
│   ├── api/                    # HTTP 路由
│   ├── core/                   # 核心逻辑
│   ├── internal_eval/          # 内置评测实现
│   ├── schemas/                # 数据模型
│   ├── services/               # 业务编排
│   ├── storage/                # 存储模块
│   ├── storage_data/           # 数据存储目录（新）
│   ├── tasks/                  # 异步任务
│   └── tests/                  # 测试（新）
├── examples/                   # 示例数据
├── frontend/                   # React 前端
├── main.py                     # 兼容入口
└── README.md
```

## 优势

1. 更清晰的项目结构，所有核心代码都在 `eval_api/` 下
2. 可以作为 Python 模块直接运行：`python -m eval_api`
3. 测试和代码放在一起，便于维护
4. 存储数据与代码分离但保持在同一包内

## 向后兼容

- 根目录的 `main.py` 保留作为兼容入口
- 所有 API 端点和功能保持不变
- 环境变量配置方式不变
