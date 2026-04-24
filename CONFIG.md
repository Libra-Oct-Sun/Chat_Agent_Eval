# 配置管理指南

本系统支持通过配置文件和 Web 界面管理 API Key 等敏感信息。

## 配置文件

配置文件位于 `eval_api/config.yaml`，首次启动时会自动创建。

### 创建配置文件

1. 复制示例配置：
```bash
cp eval_api/config.yaml.example eval_api/config.yaml
```

2. 编辑配置文件，填入实际的 API Key：
```yaml
llm:
  provider: openai
  api_key: "sk-your-openai-api-key"
  api_base: ""
  model: gpt-4
  temperature: 0.7
  max_tokens: 2000

embedding:
  provider: openai
  api_key: "sk-your-openai-api-key"
  api_base: ""
  model: text-embedding-ada-002
```

### 配置项说明

#### LLM 配置

- `provider`: LLM 提供商（openai, azure, anthropic 等）
- `api_key`: API 密钥
- `api_base`: 自定义 API 地址（可选）
- `model`: 模型名称
- `temperature`: 温度参数（0-2）
- `max_tokens`: 最大 token 数

#### Embedding 配置

- `provider`: Embedding 提供商
- `api_key`: API 密钥
- `api_base`: 自定义 API 地址（可选）
- `model`: 模型名称

#### 存储配置

- `root_dir`: 评测结果存储目录

#### 服务器配置

- `host`: 服务器地址
- `port`: 服务器端口
- `reload`: 是否启用热重载（开发模式）

## 环境变量

配置文件支持从环境变量读取默认值：

```bash
export OPENAI_API_KEY="sk-your-api-key"
export OPENAI_API_BASE="https://api.openai.com/v1"
export EVAL_API_STORAGE_DIR="custom/storage/path"
```

环境变量优先级低于配置文件。

## Web 界面管理

启动系统后，访问前端界面的"系统配置"页面：

1. 访问 `http://localhost:3000/settings`
2. 在"LLM 配置"卡片中填写配置
3. 在"Embedding 配置"卡片中填写配置
4. 点击"保存"按钮

### 功能说明

- **查看配置**: API Key 会被部分遮蔽显示（如 `sk-****abcd`）
- **更新配置**: 修改后点击保存，立即生效
- **重新加载**: 从文件重新加载配置

## API 接口

### 获取配置

```bash
curl http://localhost:8000/api/v1/config
```

返回的配置中，敏感信息会被遮蔽。

### 更新配置

```bash
curl -X PUT http://localhost:8000/api/v1/config \
  -H "Content-Type: application/json" \
  -d '{
    "llm": {
      "api_key": "sk-new-key",
      "model": "gpt-4-turbo"
    }
  }'
```

### 重新加载配置

```bash
curl -X POST http://localhost:8000/api/v1/config/reload
```

### 获取 LLM 配置

```bash
curl http://localhost:8000/api/v1/config/llm
```

### 更新 LLM 配置

```bash
curl -X PUT http://localhost:8000/api/v1/config/llm \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "sk-new-key",
    "model": "gpt-4-turbo"
  }'
```

## 安全建议

1. **不要提交配置文件到版本控制**
   - `config.yaml` 已添加到 `.gitignore`
   - 只提交 `config.yaml.example` 作为模板

2. **使用环境变量**
   - 生产环境建议使用环境变量而非配置文件
   - 更安全，便于 CI/CD 集成

3. **限制文件权限**
   ```bash
   chmod 600 eval_api/config.yaml
   ```

4. **定期轮换 API Key**
   - 定期更新 API Key
   - 使用 Web 界面或 API 快速更新

## 配置优先级

配置加载优先级（从高到低）：

1. 配置文件 `eval_api/config.yaml`
2. 环境变量
3. 默认值

## 故障排查

### 配置文件不存在

首次启动时会自动创建默认配置文件。如果需要手动创建：

```bash
cp eval_api/config.yaml.example eval_api/config.yaml
```

### API Key 无效

1. 检查配置文件中的 API Key 是否正确
2. 使用 Web 界面重新输入
3. 检查环境变量是否设置正确

### 配置未生效

1. 点击"重新加载配置"按钮
2. 或重启后端服务

### 权限问题

确保配置文件有读写权限：

```bash
ls -la eval_api/config.yaml
chmod 600 eval_api/config.yaml
```

## 示例配置

### OpenAI

```yaml
llm:
  provider: openai
  api_key: "sk-..."
  model: gpt-4
  temperature: 0.7
  max_tokens: 2000

embedding:
  provider: openai
  api_key: "sk-..."
  model: text-embedding-ada-002
```

### Azure OpenAI

```yaml
llm:
  provider: azure
  api_key: "your-azure-key"
  api_base: "https://your-resource.openai.azure.com/"
  model: gpt-4
  temperature: 0.7
  max_tokens: 2000
```

### 自定义 API 地址

```yaml
llm:
  provider: openai
  api_key: "sk-..."
  api_base: "https://your-proxy.com/v1"
  model: gpt-4
```

## 相关文档

- [快速开始](QUICKSTART.md)
- [README](README.md)
- [前端文档](frontend/README.md)
