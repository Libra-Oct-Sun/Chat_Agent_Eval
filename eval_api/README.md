# eval_api 内部结构说明

`eval_api` 现在按“HTTP 层 / 编排层 / 基础设施层 / 内置评测实现”拆分，方便维护和阅读。

## 目录职责

- [app.py](app.py)
  - 应用工厂入口
  - 只负责创建 FastAPI 实例和装配依赖

- [api/routes.py](api/routes.py)
  - HTTP 路由聚合入口
  - 负责组合不同领域的路由注册

- [api/evaluation_routes.py](api/evaluation_routes.py)
  - 同步评测相关路由

- [api/task_routes.py](api/task_routes.py)
  - 异步任务提交、轮询、取消相关路由

- [api/system_routes.py](api/system_routes.py)
  - 健康检查、结果查询、artifact 下载相关路由

- [service](service)
  - 兼容 facade 包
  - 保留稳定导入入口，并暴露可 patch 的评测流水线入口

- [services](services)
  - 真实评测编排实现
  - `single.py`：单条评测流程
  - `batch.py`：批量评测流程
  - `helpers.py`：共享归一化 / 持久化辅助逻辑

- [core/progress.py](core/progress.py)
  - 批量任务进度通知相关公共逻辑

- [core/report_builders.py](core/report_builders.py)
  - HTML / CSV / artifact 组装逻辑
  - 将较长的展示代码从 `service.py` 中剥离

- [storage](storage)
  - 本地文件存储包
  - `local_store.py`：评测结果与异步任务状态落盘

- [tasks](tasks)
  - 异步任务包
  - `manager.py`：后台执行、取消、状态推进

- [models.py](models.py)
  - 兼容导出层
  - 为历史导入保留稳定入口

- [schemas](schemas)
  - 新的 schema 目录
  - `base.py`：共享类型与公共 payload
  - `requests.py`：请求模型
  - `responses.py`：响应模型
  - `tasks.py`：异步任务相关模型

- [internal_pipelines.py](internal_pipelines.py)
  - API 与真实评测实现之间的适配层

- [internal_eval](internal_eval)
  - API 内置真实评测实现
  - 不再依赖仓库根目录的旧评测包

## 设计原则

1. `app.py` 不承载业务逻辑。
2. `service/` 只作为稳定入口，真实编排逻辑进入 `services/`。
3. 进度更新、artifact 生成、存储读写分别落在独立模块。
4. 保持现有导入兼容，避免影响测试与调用方。
5. 新代码优先从 `eval_api.schemas` 导入，`eval_api.models` 只作为兼容层。

## 阅读顺序建议

1. 先看 [app.py](app.py)
2. 再看 [api/routes.py](api/routes.py)
3. 再按需阅读 [api/evaluation_routes.py](api/evaluation_routes.py)、[api/task_routes.py](api/task_routes.py)、[api/system_routes.py](api/system_routes.py)
4. 然后看 [service](service)
5. 再看 [services](services)
6. 再看 [schemas](schemas)
7. 最后按需查看 [storage](storage)、[tasks](tasks)、[internal_pipelines.py](internal_pipelines.py)
