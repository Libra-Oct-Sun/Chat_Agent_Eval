# 客服 Agent 评测系统 - 前端

基于 React 18 + TypeScript + Vite 构建的企业级评测系统前端界面。

## 技术栈

- **React 18** - UI 框架
- **TypeScript** - 类型安全
- **Vite** - 构建工具
- **React Router** - 路由管理
- **TanStack Query** - 数据获取和缓存
- **Axios** - HTTP 客户端
- **Recharts** - 图表库
- **Lucide React** - 图标库
- **date-fns** - 日期处理

## 设计风格

遵循 **AI 评测工作台 / 企业级 SaaS 控制台风格**：

- 深色侧边栏 + 浅色主工作区
- 主色紫蓝 (#4F46E5)，强调色青色 (#22D3EE)
- 卡片化布局，低干扰、高信息密度
- 专业、智能、冷静、高可信

## 快速开始

### 安装依赖

```bash
npm install
```

### 开发模式

```bash
npm run dev
```

访问 http://localhost:3000

### 构建生产版本

```bash
npm run build
```

### 预览生产构建

```bash
npm run preview
```

## 项目结构

```
frontend/
├── src/
│   ├── api/              # API 客户端
│   ├── components/       # 通用组件
│   ├── pages/            # 页面组件
│   ├── styles/           # 全局样式和 tokens
│   ├── types/            # TypeScript 类型定义
│   ├── App.tsx           # 应用根组件
│   └── main.tsx          # 应用入口
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## 核心功能模块

### 1. 总览页 (Dashboard)
- 评测数据统计（总数、完成数、多轮/RAG 分类）
- 最近评测列表
- 点击卡片快速跳转到对应模块

### 2. 多轮评测页
- 创建多轮对话评测（支持 JSON 格式输入）
- 评测列表展示（名称、状态、创建时间）
- 查看评测详情（基本信息、结果、产物下载）
- 实时状态更新

### 3. RAG 评测页
- 创建 RAG 评测（支持 JSON 格式输入）
- 评测列表展示
- 查看评测详情（问题、答案、上下文、评分）
- 产物文件下载

### 4. 异步任务页
- 查看所有异步任务
- 实时进度展示
- 任务取消功能
- 自动刷新（每3秒）

### 5. 系统配置
- 系统状态查看
- 存储目录信息

## API 集成

前端通过 Vite 代理与后端 API 通信：

- 开发环境：`http://localhost:3000` → `http://localhost:8000`
- API 前缀：`/api/v1`

主要 API 端点：

- `GET /health` - 健康检查
- `GET /api/v1/evaluations` - 评测列表
- `GET /api/v1/evaluations/:id` - 评测详情
- `POST /api/v1/evaluations/multi-turn` - 创建多轮评测
- `POST /api/v1/evaluations/rag` - 创建 RAG 评测
- `POST /api/v1/tasks/*` - 异步任务提交

## 设计系统

### 颜色

- Primary: `#4F46E5`
- Success: `#16A34A`
- Warning: `#F59E0B`
- Error: `#DC2626`
- Info: `#2563EB`
- Accent: `#22D3EE`

### 字体

- 中文：PingFang SC / Microsoft YaHei
- 英文：Inter
- 代码：JetBrains Mono

### 间距

基于 8px 栅格系统

## 使用指南

### 创建评测

1. 进入"多轮评测"或"RAG 评测"页面
2. 点击"新建评测"按钮
3. 填写评测名称（可选）
4. 输入 Case 数据（JSON 格式）
5. 点击"创建评测"

多轮评测 JSON 示例：
```json
{
  "task_id": "机票预订_001",
  "scenario_category": "standard_flow",
  "dialog_flow": [],
  "exception_cases": [],
  "success_criteria": []
}
```

RAG 评测 JSON 示例：
```json
{
  "task_id": "rag_case_001",
  "question": "李白的出生地是哪？",
  "answer": "李白出生于碎叶城。",
  "contexts": ["李白出生于碎叶城。"]
}
```

### 查看评测结果

1. 在评测列表中点击"查看"按钮
2. 查看基本信息、评测结果
3. 下载产物文件（HTML 报告等）

### 管理异步任务

1. 进入"异步任务"页面
2. 查看所有运行中的任务
3. 监控任务进度
4. 取消不需要的任务

## 后续扩展

- [x] 评测创建功能
- [x] 评测列表展示
- [x] 评测详情查看
- [x] 产物文件下载
- [x] 异步任务管理
- [ ] 批量评测支持
- [ ] 对话时间线可视化
- [ ] RAG 检索链路可视化
- [ ] 版本对比功能
- [ ] 图表数据可视化
- [ ] 深色主题切换

## License

MIT
