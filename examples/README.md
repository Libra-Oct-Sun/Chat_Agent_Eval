# 评测示例文件

本目录包含了各种类型的评测示例，可以直接在前端界面中使用。

## 文件列表

### 1. 单个多轮评测示例
**文件**: `multi_turn_flight_booking.json`

完整的机票预订场景，包含9轮对话，展示了：
- 标准的对话流程
- 槽位填充过程
- 异常场景处理
- 成功标准定义
- 流程检查点

**使用方法**：
1. 打开前端的"多轮评测"页面
2. 点击"新建评测"
3. 复制 `multi_turn_flight_booking.json` 的内容到输入框
4. 点击"创建评测"

---

### 2. 批量多轮评测示例
**文件**: `batch_multi_turn_scenarios.json`

包含5个不同场景的批量测试：
- ✅ 标准流程 - 机票预订
- ⚠️ 信息缺失 - 酒店预订
- 🔄 意图切换 - 改签咨询
- ❌ 中途取消 - 退票流程
- ⚡ 异常输入 - 无效日期

**使用方法**：
1. 打开前端的"多轮评测"页面
2. 点击"批量评测"
3. 复制 `batch_multi_turn_scenarios.json` 的内容到输入框
4. 点击"批量创建"

---

### 3. 单个 RAG 评测示例
**文件**: `rag_knowledge_base.json`

机票退改签政策的知识库问答示例，包含：
- 用户问题
- 标准答案
- 相关上下文（5条）
- 元数据信息

**使用方法**：
1. 打开前端的"RAG 评测"页面
2. 点击"新建评测"
3. 复制 `rag_knowledge_base.json` 的内容到输入框
4. 点击"创建评测"

---

### 4. 批量 RAG 评测示例
**文件**: `batch_rag_questions.json`

包含5个常见客服问题的批量测试：
- 📋 退改签政策
- 🧳 行李托运规定
- ⏰ 值机时间
- 👶 儿童票规定
- 💎 会员积分

**使用方法**：
1. 打开前端的"RAG 评测"页面
2. 点击"批量评测"
3. 复制 `batch_rag_questions.json` 的内容到输入框
4. 点击"批量创建"

---

### 5. 组合评测示例
**文件**: `combined_evaluation.json`

综合场景测试，同时评估：
- 多轮对话能力（预订流程 + 意图切换）
- 知识检索能力（退票政策查询）

**使用方法**：
1. 打开前端的"组合评测"页面
2. 点击"新建评测"
3. 将 `multi_turn_case` 部分复制到"多轮对话 Case"输入框
4. 将 `rag_case` 部分复制到"RAG Case"输入框
5. 点击"创建评测"

---

## 快速开始

### 方式一：通过前端界面

1. 启动前端服务：
   ```bash
   cd frontend
   npm run dev
   ```

2. 访问 http://localhost:5173

3. 选择对应的评测类型页面

4. 复制示例文件内容到输入框

5. 提交评测

### 方式二：通过 API 调用

```bash
# 单个多轮评测
curl -X POST http://localhost:8000/api/v1/evaluations/multi-turn \
  -H "Content-Type: application/json" \
  -d @examples/multi_turn_flight_booking.json

# 批量多轮评测
curl -X POST http://localhost:8000/api/v1/evaluations/multi-turn/batch \
  -H "Content-Type: application/json" \
  -d '{"items": '$(cat examples/batch_multi_turn_scenarios.json)', "persist": true}'

# RAG 评测
curl -X POST http://localhost:8000/api/v1/evaluations/rag \
  -H "Content-Type: application/json" \
  -d @examples/rag_knowledge_base.json

# 批量 RAG 评测
curl -X POST http://localhost:8000/api/v1/evaluations/rag/batch \
  -H "Content-Type: application/json" \
  -d '{"items": '$(cat examples/batch_rag_questions.json)', "persist": true}'
```

---

## 自定义示例

### 多轮评测最小模板

```json
{
  "task_id": "你的任务ID",
  "scenario_category": "standard_flow",
  "dialog_flow": [
    {
      "turn_id": 1,
      "user_input": "用户输入",
      "expected_intent": "预期意图",
      "expected_slots": {}
    }
  ]
}
```

### RAG 评测最小模板

```json
{
  "task_id": "你的任务ID",
  "question": "用户问题",
  "answer": "标准答案",
  "contexts": ["相关上下文1", "相关上下文2"]
}
```

---

## 场景类别说明

多轮评测支持的 `scenario_category` 值：

| 类别 | 值 | 说明 |
|------|-----|------|
| 标准流程 | `standard_flow` | 正常的业务流程 |
| 信息缺失 | `missing_info` | 用户提供信息不完整 |
| 异常输入 | `abnormal_input` | 用户输入格式错误或无效 |
| 意图切换 | `intent_switch` | 对话中途切换意图 |
| 中途取消 | `mid_cancel` | 用户中途取消操作 |
| 边界情况 | `boundary` | 边界值或特殊情况 |

---

## 注意事项

1. **必需字段**：
   - 多轮评测：`task_id`, `scenario_category`, `dialog_flow`
   - RAG 评测：`task_id`, `question`, `answer`, `contexts`

2. **JSON 格式**：确保 JSON 格式正确，可以使用在线工具验证

3. **中文编码**：所有示例都使用 UTF-8 编码，支持中文

4. **数据持久化**：默认会保存评测结果，可以在列表页面查看

5. **批量限制**：批量评测建议每次不超过50个 case，避免超时

---

## 常见问题

### Q: 提交后报错 "missing required field: task_id"
A: 检查 JSON 中是否包含 `task_id` 字段

### Q: 批量评测如何查看进度？
A: 可以在"异步任务"页面查看批量评测的进度

### Q: 评测结果保存在哪里？
A: 结果保存在 `storage/api_runs/` 目录下

### Q: 如何下载评测报告？
A: 在评测详情页面，点击"产物文件"中的链接即可下载

---

## 更多示例

如需更多示例或自定义场景，请参考：
- [前端示例文档](../frontend/EVALUATION_EXAMPLES.md)
- [API 文档](../eval_api/README.md)
- [快速开始指南](../QUICKSTART.md)
