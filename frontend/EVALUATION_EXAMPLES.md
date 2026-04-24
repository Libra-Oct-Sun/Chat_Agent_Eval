# 评测数据格式示例

## 多轮评测 (Multi-Turn Evaluation)

### 必需字段
- `task_id`: 任务唯一标识符（必需）
- `scenario_category`: 场景类别（必需），可选值：
  - `standard_flow`: 标准流程
  - `missing_info`: 信息缺失
  - `abnormal_input`: 异常输入
  - `intent_switch`: 意图切换
  - `mid_cancel`: 中途取消
  - `boundary`: 边界情况
- `dialog_flow`: 对话流程数组（必需，可以为空数组）

### 单个评测示例

```json
{
  "task_id": "机票预订_001",
  "scenario_category": "standard_flow",
  "scenario": "用户预订从北京到上海的机票",
  "dialog_flow": [
    {
      "turn_id": 1,
      "user_input": "我想订机票",
      "expected_intent": "book_flight",
      "expected_slots": {},
      "system_reply": "好的，请问您要从哪里出发？"
    },
    {
      "turn_id": 2,
      "user_input": "从北京到上海",
      "expected_intent": "book_flight",
      "expected_slots": {
        "departure": "北京",
        "destination": "上海"
      },
      "system_reply": "请问您什么时候出发？"
    }
  ],
  "exception_cases": [],
  "success_criteria": [
    {
      "criterion_id": "c1",
      "description": "成功识别出发地和目的地",
      "met": true
    }
  ]
}
```

### 批量评测示例

```json
[
  {
    "name": "标准流程-机票预订",
    "case_data": {
      "task_id": "机票预订_001",
      "scenario_category": "standard_flow",
      "dialog_flow": [
        {
          "turn_id": 1,
          "user_input": "我想订机票",
          "expected_intent": "book_flight",
          "expected_slots": {}
        }
      ]
    }
  },
  {
    "name": "信息缺失-酒店预订",
    "case_data": {
      "task_id": "酒店预订_001",
      "scenario_category": "missing_info",
      "dialog_flow": [
        {
          "turn_id": 1,
          "user_input": "我要订酒店",
          "expected_intent": "book_hotel",
          "expected_slots": {}
        }
      ]
    }
  }
]
```

## RAG 评测

### 必需字段
- `task_id`: 任务唯一标识符（必需）
- `question`: 用户问题（必需）
- `answer`: 期望答案（必需）
- `contexts`: 上下文数组（必需，可以为空数组）

### 单个评测示例

```json
{
  "task_id": "rag_case_001",
  "question": "李白的出生地是哪？",
  "answer": "李白出生于碎叶城。",
  "contexts": [
    "李白出生于碎叶城。",
    "李白是唐代著名诗人。"
  ]
}
```

### 批量评测示例

```json
[
  {
    "name": "历史问题1",
    "case_data": {
      "task_id": "rag_case_001",
      "question": "李白的出生地是哪？",
      "answer": "李白出生于碎叶城。",
      "contexts": ["李白出生于碎叶城。"]
    }
  },
  {
    "name": "历史问题2",
    "case_data": {
      "task_id": "rag_case_002",
      "question": "杜甫的出生地是哪？",
      "answer": "杜甫出生于河南巩县。",
      "contexts": ["杜甫出生于河南巩县。"]
    }
  }
]
```

## 组合评测 (Combined Evaluation)

### 示例

```json
{
  "name": "完整场景测试",
  "multi_turn_case": {
    "task_id": "机票预订_001",
    "scenario_category": "standard_flow",
    "dialog_flow": [
      {
        "turn_id": 1,
        "user_input": "我想订机票",
        "expected_intent": "book_flight",
        "expected_slots": {}
      }
    ]
  },
  "rag_case": {
    "task_id": "rag_case_001",
    "question": "机票退改签政策是什么？",
    "answer": "机票可以在起飞前24小时免费退改签。",
    "contexts": ["机票可以在起飞前24小时免费退改签。"]
  }
}
```

## 常见错误

### 1. 缺少必需字段

❌ 错误示例：
```json
{
  "dialog_flow": []
}
```

错误信息：`missing required field: task_id`

✅ 正确示例：
```json
{
  "task_id": "test_001",
  "scenario_category": "standard_flow",
  "dialog_flow": []
}
```

### 2. scenario_category 值错误

❌ 错误示例：
```json
{
  "task_id": "test_001",
  "scenario_category": "normal",
  "dialog_flow": []
}
```

✅ 正确示例（使用预定义的值）：
```json
{
  "task_id": "test_001",
  "scenario_category": "standard_flow",
  "dialog_flow": []
}
```

### 3. dialog_flow 格式错误

❌ 错误示例：
```json
{
  "task_id": "test_001",
  "scenario_category": "standard_flow",
  "dialog_flow": [
    {
      "user_input": "你好"
    }
  ]
}
```

✅ 正确示例（包含必需字段）：
```json
{
  "task_id": "test_001",
  "scenario_category": "standard_flow",
  "dialog_flow": [
    {
      "turn_id": 1,
      "user_input": "你好",
      "expected_intent": "greeting",
      "expected_slots": {}
    }
  ]
}
```

## 最小可用示例

如果你只是想快速测试，可以使用这些最小示例：

### 多轮评测最小示例
```json
{
  "task_id": "test_001",
  "scenario_category": "standard_flow",
  "dialog_flow": []
}
```

### RAG 评测最小示例
```json
{
  "task_id": "rag_001",
  "question": "测试问题",
  "answer": "测试答案",
  "contexts": []
}
```
