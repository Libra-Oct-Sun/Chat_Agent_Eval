# 快速开始指南

本指南帮助你快速启动并使用客服 Agent 评测系统。

## 前置要求

- Python 3.8+
- Node.js 16+
- npm 或 yarn

## 1. 启动后端 API

```bash
# 方式 1：使用模块方式（推荐）
python -m eval_api

# 方式 2：使用兼容入口
python main.py
```

后端将运行在 `http://localhost:8000`

查看 API 文档：`http://localhost:8000/docs`

## 2. 启动前端界面

打开新的终端窗口：

```bash
cd frontend
npm install
npm run dev
```

前端将运行在 `http://localhost:3000`

## 3. 使用系统

### 3.1 查看总览

访问 `http://localhost:3000`，你将看到：
- 评测总数统计
- 完成数统计
- 多轮/RAG 评测分类统计
- 最近评测列表

### 3.2 创建多轮评测

1. 点击左侧导航"多轮评测"
2. 点击"新建评测"按钮
3. 输入评测名称（可选）
4. 粘贴 Case 数据（JSON 格式）：

```json
{
  "task_id": "机票预订_001",
  "scenario_category": "standard_flow",
  "dialog_flow": [
    {
      "turn_id": 1,
      "user_input": "我想订一张明天去北京的机票",
      "expected_intent": "book_flight",
      "agent_response": "好的，请问您的出发城市是哪里？"
    }
  ],
  "exception_cases": [],
  "success_criteria": ["完成机票预订", "收集必要信息"]
}
```

5. 点击"创建评测"

### 3.3 创建 RAG 评测

1. 点击左侧导航"RAG 评测"
2. 点击"新建评测"按钮
3. 输入评测名称（可选）
4. 粘贴 Case 数据：

```json
{
  "task_id": "rag_case_001",
  "question": "李白的出生地是哪？",
  "answer": "李白出生于碎叶城。",
  "contexts": [
    "李白出生于碎叶城。",
    "李白是唐代著名诗人。"
  ],
  "reference_answer": "碎叶城"
}
```

5. 点击"创建评测"

### 3.4 查看评测结果

1. 在评测列表中找到你的评测
2. 点击"查看"按钮
3. 查看：
   - 基本信息（ID、名称、状态、创建时间）
   - 评测结果（JSON 格式）
   - 产物文件（HTML 报告等）

### 3.5 下载报告

在评测详情页面，点击产物文件链接即可下载 HTML 报告。

## 4. 使用示例数据

项目提供了示例数据文件：

- `examples/demo_case.json` - 多轮对话示例
- `examples/rag_demo_case.json` - RAG 评测示例

你可以直接复制这些文件的内容到创建表单中。

## 5. API 使用

### 同步创建评测

```bash
# 多轮评测
curl -X POST http://localhost:8000/api/v1/evaluations/multi-turn \
  -H "Content-Type: application/json" \
  -d @examples/demo_case.json

# RAG 评测
curl -X POST http://localhost:8000/api/v1/evaluations/rag \
  -H "Content-Type: application/json" \
  -d @examples/rag_demo_case.json
```

### 查询评测列表

```bash
curl http://localhost:8000/api/v1/evaluations
```

### 查询评测详情

```bash
curl http://localhost:8000/api/v1/evaluations/{evaluation_id}
```

### 下载产物

```bash
curl http://localhost:8000/api/v1/evaluations/{evaluation_id}/artifacts/report.html
```

## 6. 异步任务

对于耗时较长的评测，可以使用异步任务：

```bash
# 提交异步任务
curl -X POST http://localhost:8000/api/v1/tasks/multi-turn \
  -H "Content-Type: application/json" \
  -d @examples/demo_case.json

# 查询任务状态
curl http://localhost:8000/api/v1/tasks/{task_id}

# 取消任务
curl -X POST http://localhost:8000/api/v1/tasks/{task_id}/cancel
```

在前端界面中，进入"异步任务"页面可以查看所有任务的实时状态。

## 7. 常见问题

### Q: 前端无法连接后端？

A: 确保后端已启动在 8000 端口，前端会自动代理请求。

### Q: JSON 格式错误？

A: 使用在线 JSON 验证工具检查格式，确保所有引号、括号匹配。

### Q: 评测创建失败？

A: 检查后端日志，确认 case_data 字段包含必需的字段。

### Q: 如何查看详细日志？

A: 后端日志会输出到终端，前端可以打开浏览器开发者工具查看网络请求。

## 8. 下一步

- 查看 [README.md](README.md) 了解项目架构
- 查看 [frontend/README.md](frontend/README.md) 了解前端技术栈
- 查看 [MIGRATION.md](MIGRATION.md) 了解项目结构变更
- 访问 `http://localhost:8000/docs` 查看完整 API 文档

## 需要帮助？

如有问题，请查看项目文档或提交 Issue。
