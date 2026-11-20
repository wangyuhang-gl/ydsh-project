# 云购生活 · 企业级数据仓库与经营分析可视化系统

> Cloud Purchase Retail — Enterprise Data Warehouse & Analytics Platform

[![Hive](https://img.shields.io/badge/Engine-Apache%20Hive%204.0-orange)](https://hive.apache.org/)
[![ClickHouse](https://img.shields.io/badge/Accelerator-ClickHouse%2024.3-ffcc01)](https://clickhouse.com/)
[![Superset](https://img.shields.io/badge/BI-Apache%20Superset%204.0-blue)](https://superset.apache.org/)
[![Docker](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED)](https://docs.docker.com/compose/)

一套端到端企业级数据平台 —— 从 CSV 原始数据，经 4 层数仓（ODS → DWD → DWS → ADS），到 AI 赋能的 NL2SQL、Superset 仪表板、ECharts 大屏，再到 Docker Compose 一键部署。

**English version**: [README_EN.md](README_EN.md)

---

## 功能全景

| 模块 | 说明 | 状态 |
|------|------|------|
| 🗄️ 四层数仓 | ODS 贴源 / DWD 星型（分区+分桶）/ DWS 汇总 / ADS 指标 | ✅ |
| 🧹 数据清洗 | 五类脏数据（去重/异常/缺失/格式/关联），修复率 100% | ✅ |
| 📊 指标体系 | GMV、订单量、AOV、活跃用户、复购率、品类数 | ✅ |
| 📈 预测建模 | LSTM vs Prophet GMV 周级预测 | ✅ |
| 🤖 AI 问答 | NL2SQL（DeepSeek）+ 演示模式 | ✅ |
| 📋 Superset 仪表板 | 5 图（折线/2×饼/2×柱），一键 bootstrap | ✅ |
| 🎨 ECharts 大屏 | 1920×1080 深蓝科技风，6 图 + 5 KPI | ✅ |
| 🐳 一键部署 | Docker Compose 8 服务，`docker compose up -d` | ✅ |
| ⚡ 查询加速 | ClickHouse 承接 ADS 层，HTTP 8123 毫秒级 | ✅ |
| 🧪 端到端验证 | 40 项联调核对脚本（`scripts/e2e_verify.py`） | ✅ |
| 🏋️ 压力测试 | 10/20 并发，成功率 100%，P99 < 60ms | ✅ |

---

## 快速开始

### 1. 前置要求

- Docker Desktop 4.0+（Windows 需开启 WSL2）
- 内存 ≥ 8 GB，磁盘 ≥ 20 GB
- Python 3.11（仅本地脚本需要）

### 2. 一键拉起

```bash
git clone https://github.com/wangyuhang-gl/ydsh-project.git
cd ydsh-project

# 起主数仓 + ClickHouse + API + 大屏 + Streamlit
docker compose up -d mysql hive-metastore hive-server clickhouse api app web

# 等 2 分钟 Hive 初始化完成后，再起 Superset
docker compose up -d superset
```

### 3. Superset 初始化（首次）

```bash
docker exec ydsh-superset superset db upgrade
docker exec ydsh-superset superset init
docker exec ydsh-superset superset fab create-admin \
  --username admin --firstname YDSH --lastname Admin \
  --email admin@ydsh.local --password "Admin@12345"

# 一键生成 2 数据源 + 6 数据集 + 5 图表 + 仪表板
docker cp superset/bootstrap.py ydsh-superset:/tmp/bootstrap.py
docker exec ydsh-superset python /tmp/bootstrap.py
```

### 4. 数据同步 + 联调

```bash
python scripts/sync_to_clickhouse.py   # ADS → ClickHouse
python scripts/e2e_verify.py            # 40 项核对
python scripts/stress_test.py           # 压测
```

### 5. 访问入口

| 服务 | 地址 | 账号 |
|------|------|------|
| Superset 仪表板 | http://localhost:8088/superset/dashboard/ydsh-overview/ | admin / Admin@12345 |
| ECharts 大屏 | http://localhost:8090/ | — |
| Streamlit NL2SQL | http://localhost:8501/ | — |
| Flask API | http://localhost:5000/api/health | — |
| ClickHouse | http://localhost:8123/ping | — |

### 6. 停止与清理

```bash
docker compose down      # 停容器，保留数据卷
docker compose down -v   # 清除全部数据（恢复出厂）
```

---

## 联调结果（2026-11-20 实测）

| 环节 | 结果 |
|------|------|
| CSV 15,600 → ODS 15,600（零损失） | ✅ |
| ODS 15,600 → DWD 15,000（脏数据 600 行，3.85% ≤ 5%） | ✅ |
| DWD GMV = DWS GMV = ADS GMV = 979,947,019.46（0.0000% 差异） | ✅ |
| ClickHouse 6 表行数完全匹配 Hive ADS | ✅ |
| API / 大屏 / Streamlit / Superset 四个入口全部 HTTP 200 | ✅ |
| 压测 10/20 并发，成功率 100%，P99 < 60ms | ✅ |

完整报告见：[docs/e2e_check_result.csv](docs/e2e_check_result.csv)（40 项，14 PASS + 26 INFO + 0 FAIL）

---

## 技术栈

| 分类 | 技术 | 版本 |
|------|------|------|
| 数仓引擎 | Apache Hive | 4.0.0 |
| 元数据存储 | MySQL | 8.0 |
| OLAP 加速 | ClickHouse | 24.3 |
| BI 平台 | Apache Superset | 4.0.0（自建镜像） |
| API 框架 | Flask + Gunicorn | 3.0.3 / 22.0 |
| NL2SQL | Streamlit + pure-sasl | 1.44+ |
| 可视化 | Apache ECharts | 5.x |
| 反向代理 | Nginx | alpine |
| 容器编排 | Docker Compose | — |
| 语言 | Python | 3.11 |

---

## 项目结构

```
ydsh-project/
├── docker-compose.yml        # 8 服务编排
├── .env.example
├── api/                      # Flask REST API
├── app/                      # Streamlit NL2SQL
├── web/                      # Nginx + ECharts
├── superset/                 # 自建 Superset + bootstrap
├── sql/                      # clean/ + dwd/ + dws/ + ads/
├── python/                   # hive_client + nl2sql + forecast
├── scripts/                  # e2e_verify + sync_to_ck + stress_test
├── docs/                     # 8 份文档 + 2 CSV + 2 PDF
├── lib/mysql-connector-j.jar
├── data/                     # 原始 CSV（gitignored）
└── README.md / README_EN.md
```

---

## 已知坑位

| 问题 | 原因 | 解决 |
|------|------|------|
| 端口 10001 bind 失败 | Windows Hyper-V 保留 9925~10024 段 | 改 12001 |
| sasl 0.3.1 Python 3.11 编译失败 | C 扩展依赖 longintrepr.h（已删除） | pure-sasl + thrift_sasl --no-deps |
| Superset 镜像不自动建表 | run-server.sh 只起 gunicorn | 手动 db upgrade → init → fab create-admin |
| 容器内连不上 Hive | 误写 localhost | 写容器服务名 hive-server:10000 |
| ECharts CDN 国内超时 | jsdelivr 不可达 | 本地托管 echarts.min.js + china.json |
| Streamlit TypeError | 条件表达式被 magic 处理 | 改为标准 if/else |

---

## 文档索引

| 文档 | 位置 |
|------|------|
| 需求文档 | [docs/需求文档.md](docs/需求文档.md) |
| 数据质量清洗报告 | [docs/数据质量清洗报告.md](docs/数据质量清洗报告.md) |
| 数仓架构设计文档 | [docs/数仓架构设计文档.md](docs/数仓架构设计文档.md) |
| 部署手册 | [docs/部署手册.md](docs/部署手册.md) |
| API 配置指南 | [docs/API配置指南.md](docs/API配置指南.md) |
| 压力测试记录 | [docs/压力测试记录.md](docs/压力测试记录.md) |
| 预测建模分析报告 | [docs/预测建模分析报告.md](docs/预测建模分析报告.md) |
| AI 智能洞察与反思 | [docs/AI智能洞察与反思.md](docs/AI智能洞察与反思.md) |
| Git 协同记录 | [docs/Git协同记录.md](docs/Git协同记录.md) |

---

## 里程碑

| 周次 | 主题 | 交付 |
|------|------|------|
| 第 1 周 | 环境搭建 + Hive Metastore MySQL 迁移 | Hive 4.0 可用、第 1 周日志 |
| 第 2 周 | 五类清洗 + 四层数仓建模 | ODS/DWD/DWS/ADS 建表 + ETL |
| 第 3 周 | KPI + 预测 + NL2SQL + Git PR | 全链路分析能力、Git 分支工作流 |
| 第 4 周 | Docker 8 服务 + Superset + ECharts + Streamlit + 压测 | 可视化与部署 |
| 第 5 周 | 端到端联调 + 需求文档 + 英文 README + 答辩 | 全链路验证 + 国际化 |

---

## License

MIT License — 个人与教育用途免费。
