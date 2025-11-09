# XOsint 信息采集系统底座设计

> 构建一个“先搭底座、再插模块”的信息采集系统。第一步只交付可运行骨架；随后按来源（如 `采集层 → 信息源 → 交易所 → CEX → 币安`）逐个上线，确保每个模块都能独立启停与测试。

## 1. 底座目标与节奏

1. **Foundation Sprint（第 0 周）**：完成调度、任务队列、Pipeline Runner、SQLite 存储、配置/密钥加载以及测试夹具，暂不接任何信息源。
2. **Module Sprint（每源 1 周）**：针对单个信息源创建子模块、配置、单元/集成测试，并通过注册中心对接底座。
3. **Iterate Sprint（按需）**：扩展 Pipeline Stage、评分策略、告警模板等通用能力，同时保持与底座解耦。

> 避免一次性写完所有来源，保持底座稳定、模块独立。

## 2. 技术选型与基础设施

| 组件             | 技术选型                                | 说明 |
|------------------|-----------------------------------------|------|
| 语言             | Python 3.11                             | 丰富的抓取/数据处理生态，便于写单测。
| 依赖管理         | `poetry`                                | 支持可复现环境与插件依赖隔离。
| 调度 / API       | `FastAPI + Uvicorn`                     | 提供 Orchestrator API、健康检查与配置管理。
| 任务队列         | `RQ (Redis Queue)`                      | 轻量、易本地部署；未来可替换 Celery/Kafka。
| 数据库           | `SQLite` → `PostgreSQL`                 | 单机先用 SQLite；迁移云端时切换 Postgres。
| 全文检索         | `SQLite FTS5` → `OpenSearch`（可选）    | 文本类事件检索与相似度查找。
| 缓存与流数据     | `Redis`                                 | 存储盘口快照、限流令牌、会话状态。
| 测试框架         | `pytest` + `pytest-asyncio`             | 细粒度单元测试与异步接口测试。
| 容器化           | `Docker Compose`                        | 本地启动 Redis、API、Worker；后续迁移服务器。

## 3. 项目结构（逐步搭建）

```text
xosint/
  pyproject.toml
  README.md
  apps/
    orchestrator/          # FastAPI 服务：调度、配置、健康检查
      main.py
      routers/
        sources.py         # 启停单个信息源
        health.py
      services/
        scheduler.py       # RQ 队列封装
        registry.py        # Connector 注册中心
    worker/
      main.py              # 消费抓取任务，调用对应 Connector
  connectors/
    __init__.py
    base.py                # BaseConnector 抽象
    registry.py            # entrypoint-style 注册
    market/
      __init__.py
      cex/
        binance/
          __init__.py
          connector.py     # BinanceSpotConnector
          client.py        # REST/WebSocket 封装
          normalizers.py
          schemas.py
    news/
      ...
  pipeline/
    stages/
      normalize.py
      dedupe.py
      score.py
    runner.py
    schemas.py             # RawEvent/NormalizedEvent 等定义
  storage/
    db.py                  # SQLModel/SQLAlchemy 封装
    repositories.py
  tests/
    conftest.py             # 底座通用 fixture（Redis、数据库、事件工厂）
    connectors/
      market/
        cex/test_binance.py
    pipeline/test_normalize.py
    integration/
      test_binance_pipeline.py
  configs/
    sources.yml            # 各信息源配置
    pipelines.yml          # Stage 流程定义
  docker-compose.yml       # Redis、API、Worker、本地工具
```

> 先创建 `apps`, `connectors`, `pipeline` 等空目录，逐步填充模块。任何新信息源只需在 `connectors/` 下新建子目录并注册。

## 4. 模块接入工作流（示例：`market.cex.binance.spot`）

1. **规划接口**：在 `connectors/market/cex/binance/` 新建 `client.py`（访问 REST/WebSocket）、`schemas.py`（Pydantic 响应）、`connector.py`（继承 `BaseConnector`）。
2. **撰写配置**：在 `configs/sources.yml` 添加模块配置，包含 `mode`、抓取频率、交易对、鉴权参数占位符。
3. **注册入口**：在 `connectors/market/cex/binance/__init__.py` 调用 `registry.register("market.cex.binance.spot", BinanceSpotConnector)`，并在 `apps/orchestrator` 的加载流程中读取启用状态。
4. **编写测试**：
   - `tests/connectors/market/cex/test_binance.py`：Mock API，验证 `fetch()` 输出、checkpoint、错误重试。
   - `tests/integration/test_binance_pipeline.py`：使用录制样本或 fixture，通过 Pipeline Runner 验证 Normalize→Score→Delivery。
5. **单独验证**：
   - 启动底座服务后，仅启用该信息源：`poetry run python apps/orchestrator/cli.py enable market.cex.binance.spot`。
   - 运行针对性的测试：`pytest tests/connectors/market/cex/test_binance.py`。

> 每个新来源按以上流程落地，可做到“先接入、再扩展”，且测试只覆盖当前模块。

## 5. 底座运行流程

```text
┌──────────────┐          enqueue           ┌─────────────────┐
│ Orchestrator │ ─────────────────────────▶ │ RQ Queue (Redis) │
└─────┬────────┘                             └────────┬────────┘
      │HTTP/CLI 调控                                       │
┌─────▼────────┐ fetch(ctx) ┌──────────────────┐ process() ┌──────────────┐
│ Worker       │──────────▶│ Connector Module │──────────▶│ Pipeline      │
└─────┬────────┘            └──────────────────┘           └────┬─────────┘
      │ write                                                   │
      ▼                                                         ▼
┌──────────────┐                                        ┌────────────────┐
│ Storage Layer│◀───────────────────────────────────────│ Delivery Layer │
└──────────────┘                                        └────────────────┘
```

1. **Orchestrator** 根据 `sources.yml` 生成抓取任务，可通过 API/CLI 启停单个信息源（如 `market.cex.binance`）。
2. **Worker** 消费队列任务，加载注册表中指定的 Connector，并调用 `fetch(ctx)`。
3. **Pipeline** 将 `RawEvent` 进行标准化、去重、打分等处理，输出 `EnrichedEvent`。
4. **Storage Layer** 写入数据库/缓存；**Delivery Layer** 根据评分触发 Telegram、Webhook、邮件等推送。
5. **Feedback**（通过 Telegram Bot 等）写回数据库，供评分与权重更新。

## 6. Connector 模块设计

### 6.1 抽象基类

```python
# connectors/base.py
class BaseConnector(ABC):
    source: SourceMeta

    @abstractmethod
    async def fetch(self, ctx: FetchContext) -> list[RawEvent]:
        """抓取并返回统一 RawEvent 列表"""

    async def checkpoint(self, ctx: FetchContext, events: list[RawEvent]) -> None:
        """更新增量位点，可选"""

    async def healthcheck(self) -> HealthStatus:
        """用于调度层定期探活"""
```

- `SourceMeta`：分类路径（`market.cex.binance`）、优先级、默认轮询间隔、依赖凭证。
- `FetchContext`：调度器传入的 `since`, `until`, `retry`, `task_id` 等信息。
- `RawEvent`：统一原始事件 schema，字段包括 `id`, `source`, `occurred_at`, `payload`（JSON 字段），支持附加 `kind`（price/announcement 等）。

### 6.2 注册机制

- `connectors/registry.py` 维护一个 `ConnectorRegistry`，通过 Python entrypoints 或手动 `register("market.cex.binance", BinanceSpotConnector)`。
- Orchestrator 在启动时加载 registry，确保只加载启用的模块。
- 配置文件中每个源拥有独立段落，可热更新：

```yaml
market:
  cex:
    binance:
      spot:
        enabled: true
        mode: rest_poll
        symbols: ["BTCUSDT", "ETHUSDT"]
        interval: 2s
        auth:
          api_key: ${BINANCE_KEY}
          secret: ${BINANCE_SECRET}
```

### 6.3 Binance 模块示例

文件划分：

```text
connectors/market/cex/binance/
  connector.py       # BinanceSpotConnector、BinanceFuturesConnector
  client.py          # REST/WebSocket 客户端封装（aiohttp + websockets）
  normalizers.py     # 将 Binance payload 转为 RawEvent
  schemas.py         # Pydantic 模型，定义响应结构
  __init__.py        # register("market.cex.binance.spot", BinanceSpotConnector)
```

单元测试：

```bash
pytest tests/connectors/market/cex/test_binance.py
```

- 使用 `pytest.mark.asyncio` + `respx`/`aiohttp` Mock 仿真币安 API；必要时加入录制的 HTTP/WebSocket fixture。
- 仅启用 Binance 配置，即可独立验证该模块，不依赖其他信息源。

## 7. Pipeline 阶段划分

| 阶段            | 功能                                                         | 技术 |
|-----------------|--------------------------------------------------------------|------|
| Normalize       | 原始数据 -> `NormalizedEvent`，统一字段与文本处理           | Pydantic、`langdetect` |
| Language Detect | 识别语言，必要时调用 `DeepL API` 或本地 `fastText` 模型翻译 | `fasttext`, `httpx` |
| Entity Extract  | 使用 `spaCy`（zh/en 模型）抽取项目名、地址、交易对等实体   | spaCy |
| Classify        | 规则 + 轻量模型（`onnxruntime` 运行 TextCNN/BERT）          | regex / onnx |
| Dedupe          | `dedupe_hash`（来源+文本+窗口），SimHash 判断相似           | `datasketch` |
| Score           | 根据来源信誉、实体权重、反馈结果计算 `total_score`          | 自定义 |
| Aggregate       | 将同一事件多源信号聚合，生成最终推送 payload               | redis sorted set |

每个 Stage 都是一个实现 `StageProtocol` 的类，可在 `pipelines.yml` 中配置开关与顺序，便于只启用部分流程进行单测。

## 8. 触达与反馈层

- **触达**：
  - Telegram Bot（`aiogram`）作为首选；本地运行即可测试。
  - Webhook：FastAPI 提供 `/webhook`，可与 TradingView/自建系统联动。
  - 邮件：`fastapi-mail` 或 `SMTP` 脚本，适合低频重要事件。
- **模板**：`jinja2` 渲染不同事件类型的消息，包含标题、来源、评分、链接、快照。
- **反馈**：
  - Telegram 内支持“✅ 有效 / ⚠️ 无效”按钮，回写 `events_feedback` 表。
  - Worker 监听反馈队列，更新 Connector 与评分器权重。

## 9. 本地开发与测试流程

1. **初始化项目环境**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .[test]  # 如需 FastAPI/Redis 等扩展，可额外 pip install fastapi uvicorn redis rq
   ```
2. **启动基础服务**
   ```bash
   docker compose up redis -d
   python -m uvicorn xosint.apps.orchestrator.main:app --reload
   python -m xosint.apps.worker.main
   ```
3. **启用单个信息源**
   ```bash
   curl -X POST "http://localhost:8000/sources/market.cex.binance.spot/toggle" \
     -H "Content-Type: application/json" \
     -d '{"enabled": true}'
   ```
4. **运行单元测试（仅 Binance）**
   ```bash
   pytest tests/connectors/market/cex/test_binance.py
   ```
5. **端到端集成测试**
   ```bash
   pytest tests/integration/test_binance_pipeline.py
   ```

## 10. 逐步扩展路径

1. **阶段 A：底座搭建**
   - 完成 Orchestrator、Worker、BaseConnector、Pipeline Runner、SQLite 存储。
   - 接入首个信息源（Binance 公告/盘口）。
   - 实现 Telegram 推送与反馈。
2. **阶段 B：信息源扩容**
   - 按分类补充模块：`market.dex.uniswap`、`social.telegram.channel_x`、`news.odaily` 等。
   - 引入更多 Pipeline Stage（实体抽取、SimHash 去重）。
   - 为关键模块增加录制数据回放测试。
3. **阶段 C：性能 & 上云**
   - 切换数据库为 PostgreSQL，引入 Timescale/Redis Stream。
   - 通过 Docker Compose 托管在云服务器，扩展 Worker 副本。
   - 对接更复杂的反爬策略（代理池、Playwright）。

> 通过上述底座，可以在本地快速实现“采集层 → 信息源 → 交易所 → CEX → 币安”单模块验证，再逐步插入更多来源，保持结构清晰、测试友好。

## 11. 代码骨架速览（已提交）

- **配置文件**：`configs/sources.yml`，声明已注册的采集器与默认启用状态。
- **底座包结构**：`src/xosint/` 下包含 `connectors/`、`apps/`（`orchestrator` 与 `worker`）、`pipeline/`、`config_loader.py` 等核心模块。
- **全局注册中心**：`xosint.connectors.registry` 提供 `GLOBAL_REGISTRY`、`ConnectorRegistry` 与 `load_from_config()`，支持按配置动态导入模块。
- **示例信息源**：`xosint.connectors.market.cex.binance` 演示如何实现 `BaseConnector`、注入客户端依赖、覆盖默认交易对，并在包导入时自动完成注册。
- **FastAPI Orchestrator**：`xosint.apps.orchestrator.main:app`（运行时需自备 `fastapi`、`uvicorn` 等依赖）暴露 `/health`、`/sources`、`/sources/{key}/toggle` 接口，便于观察与控制单个信息源。
- **Worker 雏形**：`xosint.apps.worker.main` 提供一个 `async` 循环，可在启用的情况下逐个拉取事件并输出数量。
- **测试入口**：`tests/` 目录包含注册中心与 Binance 模块的独立测试示例，`pytest` 可按模块选择执行。

> 以上目录和代码用于“先搭底座、再按信息源迭代”策略，可直接在本地运行与单测验证。
