# LLM Client 使用指南

本文档说明如何在评测代码中使用 LLM 客户端。

## 基本用法

### 导入客户端

```python
from eval_api.llm_client import get_llm_client, get_embedding_client
```

### 使用 LLM

```python
# 获取客户端实例
llm_client = get_llm_client()

# 方式 1：获取完整响应
response = llm_client.chat_completion(
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
    ]
)
print(response.choices[0].message.content)

# 方式 2：直接获取文本（推荐）
text = llm_client.get_completion_text(
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
    ]
)
print(text)
```

### 使用 Embedding

```python
# 获取客户端实例
embedding_client = get_embedding_client()

# 方式 1：获取完整响应
response = embedding_client.create_embedding("Hello world")

# 方式 2：直接获取向量（推荐）
vectors = embedding_client.get_embeddings(["Hello", "World"])
print(vectors[0])  # 第一个文本的向量
```

## 高级用法

### 自定义参数

```python
llm_client = get_llm_client()

# 覆盖配置中的参数
text = llm_client.get_completion_text(
    messages=[...],
    model="gpt-4-turbo",  # 使用不同的模型
    temperature=0.5,      # 使用不同的温度
    max_tokens=1000,      # 使用不同的 token 限制
)
```

### 流式响应

```python
llm_client = get_llm_client()

response = llm_client.chat_completion(
    messages=[...],
    stream=True,  # 启用流式响应
)

for chunk in response:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### 批量 Embedding

```python
embedding_client = get_embedding_client()

texts = ["文本1", "文本2", "文本3"]
vectors = embedding_client.get_embeddings(texts)

for i, vector in enumerate(vectors):
    print(f"文本 {i+1} 的向量维度: {len(vector)}")
```

## 配置说明

客户端会自动从配置文件读取以下信息：

- `api_key`: API 密钥
- `api_base`: API 地址（可选）
- `model`: 默认模型
- `temperature`: 默认温度
- `max_tokens`: 默认最大 token 数

配置优先级：
1. 函数参数（最高）
2. 配置文件
3. 环境变量
4. 默认值（最低）

## 支持的提供商

### OpenAI

```yaml
llm:
  provider: openai
  api_key: "sk-..."
  model: gpt-4
```

### DeepSeek

```yaml
llm:
  provider: openai  # DeepSeek 兼容 OpenAI API
  api_key: "sk-..."
  api_base: "https://api.deepseek.com"
  model: deepseek-chat
```

### Azure OpenAI

```yaml
llm:
  provider: azure
  api_key: "your-azure-key"
  api_base: "https://your-resource.openai.azure.com/"
  model: gpt-4
```

## 在评测代码中使用

### 示例：多轮对话评测

```python
from eval_api.llm_client import get_llm_client

def evaluate_dialog_turn(user_input: str, agent_response: str) -> dict:
    """评估单轮对话质量"""
    llm_client = get_llm_client()
    
    prompt = f"""
    评估以下对话的质量：
    
    用户: {user_input}
    客服: {agent_response}
    
    请从以下维度评分（1-5分）：
    1. 相关性
    2. 准确性
    3. 友好度
    
    返回 JSON 格式。
    """
    
    response = llm_client.get_completion_text(
        messages=[
            {"role": "system", "content": "你是一个专业的对话质量评估专家"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,  # 降低温度以获得更稳定的评分
    )
    
    # 解析响应
    import json
    return json.loads(response)
```

### 示例：RAG 评测

```python
from eval_api.llm_client import get_llm_client, get_embedding_client

def evaluate_rag_answer(question: str, answer: str, contexts: list[str]) -> dict:
    """评估 RAG 答案质量"""
    llm_client = get_llm_client()
    
    # 1. 评估答案忠实度
    faithfulness_prompt = f"""
    问题: {question}
    答案: {answer}
    上下文: {' '.join(contexts)}
    
    评估答案是否忠实于上下文，是否有幻觉。
    返回 JSON: {{"faithful": true/false, "reason": "..."}}
    """
    
    faithfulness = llm_client.get_completion_text(
        messages=[
            {"role": "system", "content": "你是一个专业的答案质量评估专家"},
            {"role": "user", "content": faithfulness_prompt},
        ]
    )
    
    # 2. 计算语义相似度
    embedding_client = get_embedding_client()
    vectors = embedding_client.get_embeddings([question, answer])
    
    # 计算余弦相似度
    import numpy as np
    similarity = np.dot(vectors[0], vectors[1]) / (
        np.linalg.norm(vectors[0]) * np.linalg.norm(vectors[1])
    )
    
    return {
        "faithfulness": faithfulness,
        "semantic_similarity": float(similarity),
    }
```

## 错误处理

```python
from eval_api.llm_client import get_llm_client

llm_client = get_llm_client()

try:
    response = llm_client.get_completion_text(
        messages=[...]
    )
except ValueError as e:
    # API Key 未配置
    print(f"配置错误: {e}")
except Exception as e:
    # API 调用失败
    print(f"API 调用失败: {e}")
```

## 重新加载配置

当配置更新后，客户端会自动重新加载：

```python
from eval_api.llm_client import reload_clients

# 手动重新加载所有客户端
reload_clients()
```

或者通过 API：

```bash
curl -X POST http://localhost:8000/api/v1/config/reload
```

## 最佳实践

1. **使用全局实例**: 通过 `get_llm_client()` 获取全局实例，避免重复创建
2. **合理设置温度**: 评测任务建议使用较低温度（0.1-0.3）以获得稳定结果
3. **错误处理**: 始终添加 try-except 处理 API 调用失败的情况
4. **批量处理**: 对于大量文本的 embedding，使用批量接口提高效率
5. **缓存结果**: 对于相同的输入，考虑缓存 LLM 响应以节省成本

## 相关文档

- [配置管理指南](../CONFIG.md)
- [快速开始](../QUICKSTART.md)
