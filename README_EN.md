# YDSH - Cloud Purchase Retail Enterprise Data Warehouse & Analytics Platform

> 云购生活新零售企业级数据仓库与经营分析可视化系统

[![Hive](https://img.shields.io/badge/Engine-Apache%20Hive%204.0-orange)](https://hive.apache.org/)
[![ClickHouse](https://img.shields.io/badge/Accelerator-ClickHouse%2024.3-ffcc01)](https://clickhouse.com/)
[![Superset](https://img.shields.io/badge/BI-Apache%20Superset%204.0-blue)](https://superset.apache.org/)
[![Docker](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED)](https://docs.docker.com/compose/)
[![Python](https://img.shields.io/badge/Language-Python%203.11-3776AB)](https://www.python.org/)

A complete enterprise-grade end-to-end data platform — from raw CSV ingestion through a 4-layer data warehouse (ODS → DWD → DWS → ADS), AI-powered NL2SQL, BI dashboards, ECharts data screens, to one-click Docker deployment.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Directory Structure](#directory-structure)
- [Quick Start](#quick-start)
- [Verification Checklist](#verification-checklist)
- [Roadmap](#roadmap)
- [License](#license)

---

## Project Overview

Cloud Purchase ("YunGou ShengHuo") is a community-oriented new-retail enterprise covering 8 product categories (food, daily goods, sports, maternity, home, beauty, apparel, groceries) across 60 offline stores in China, selling online via APP, MiniProgram, and PC web.

The project builds a **production-ready data warehouse and analytics system** addressing real pain points:
- Data silos across 3 MySQL databases (orders, products, users) with inconsistent definitions
- ~4%–8% dirty records requiring systematic cleaning
- No self-service analytics — business teams waited 3–5 days per ad-hoc query
- No forecasting — inventory management relied on gut feel

**Data Scale**: 15,600 orders, 37,549 order items, 1,000 users, 600 products, 60 stores. **Annual GMV**: ~980M RMB.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Browser / End Users                              │
│  ECharts Screen :8090  │  Streamlit NL2SQL :8501  │  Superset :8088     │
└────────┬───────────────┴─────────────┬────────────┴───────────┬─────────┘
         │ Nginx                       │ Streamlit pyhive       │ Superset SQLAlchemy
         ▼                             ▼                       ▼
  ┌─────────┐                    ┌─────────────┐          ┌─────────────┐
  │  Flask  │  pyhive            │ Hive Server │          │ ClickHouse  │
  │  API    │◀──────────────────▶│  :12001     │◀────────▶│  :8123      │
  │  :5000  │                    │  Main DW    │  HTTP    │  ADS Cache  │
  └────┬────┘                    └──────┬──────┘          └──────┬──────┘
       │                                │ metastore               │ sync script
       │                                ▼                        ▼
       │                          ┌──────────────┐          ┌──────────────┐
       │                          │ Hive Meta    │          │ sync_to_ck.py│
       │                          │ + MySQL 8.0  │          └──────────────┘
       │                          └──────────────┘
       ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │     4-Layer Data Warehouse (Hive)                                │
  │                                                                 │
  │   CSV ──▶ ODS (TextFile) ──▶ DWD (ORC / 星型 / 分区+分桶)       │
  │                                  │                              │
  │                                  ▼                              │
  │                              DWS (主题汇总)                     │
  │                                  │                              │
  │                                  ▼                              │
  │                              ADS (6 张指标表)                    │
  └─────────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Purpose | Naming | Storage |
|-------|---------|--------|---------|
| ODS  | Raw data landing, no transformation | `ods_*` | TextFile |
| DWD  | Cleaned, standardized, star-modeled | `dwd_*_fact` / `dim_*` | ORC + partitions + buckets |
| DWS  | Subject-level light aggregation | `dws_*` | ORC |
| ADS  | Metric-ready results for reports | `ads_*` | ORC |

---

## Tech Stack

| Category | Technology | Version | Purpose |
|----------|-----------|---------|---------|
| **Warehouse Engine** | Apache Hive | 4.0.0 | 主数仓，4 层建模 |
| **Metadata Store** | MySQL | 8.0 | Hive Metastore 持久化 |
| **OLAP Accelerator** | ClickHouse | 24.3 | ADS 层毫秒级聚合查询 |
| **BI Platform** | Apache Superset | 4.0.0 | 5 图仪表板（自定义镜像） |
| **API Framework** | Flask + Gunicorn | 3.0.3 / 22.0 | 9 REST endpoints + 30s cache |
| **NL2SQL** | Streamlit + pure-sasl | 1.44+ | 自然语言 → Hive SQL |
| **Data Viz** | Apache ECharts | 5.x | 1920×1080 数据大屏 |
| **Reverse Proxy** | Nginx | alpine | 静态托管 + /api/ 反代 |
| **Containerization** | Docker Compose | — | 8 services, one command |
| **Python** | — | 3.11 | 全部服务语言 |

### Key Dependencies (Hive Connectivity)

Superset / Flask / Streamlit all connect to Hive via **pyhive + pure-sasl** (sasl 0.3.1 fails to compile on Python 3.11 due to removed `longintrepr.h`).

---

## Features

- ✅ **4-Layer Data Warehouse** — ODS→DWD star model (partitioned + bucketed) → DWS → ADS with cross-layer GMV consistency (verified: 979,947,019.46 at all 3 levels)
- ✅ **5-Type Dirty Data Cleaning** — dedup / anomaly / missing value / format / foreign-key; 3.85% row loss (≤ 5% threshold)
- ✅ **ClickHouse Acceleration** — 6 ADS tables synchronized via HTTP 8123; millisecond-level aggregation for Superset
- ✅ **Superset BI Dashboard** — 5 charts (time-series line, 2× pie, 2× bar) on ClickHouse; one-click bootstrap script
- ✅ **ECharts Data Screen** — 1920×1080 dark-tech style; 6 charts (line / bar / pie / heatmap / scatter / China map) + 5 KPIs
- ✅ **NL2SQL with DeepSeek** — demo mode without API key; auto chart selection; SQL safety validation (SELECT-only)
- ✅ **Flask REST API** — 9 endpoints, 30s in-memory cache, unified JSON `{code, data, ts}`
- ✅ **Forecast Modeling** — LSTM vs Prophet comparison on daily GMV
- ✅ **One-Click Deploy** — `docker compose up -d` brings all 8 services up
- ✅ **End-to-End Verification** — 40-item e2e checklist (Python script in `scripts/e2e_verify.py`)
- ✅ **Pressure Testing** — 10/20 concurrent, 100% success, P99 < 60ms

---

## Directory Structure

```
ydsh-project/
├── docker-compose.yml        # 8 services
├── .env.example              # Secrets template
├── api/                      # Flask REST API
│   ├── app.py                # 9 endpoints + cache
│   ├── Dockerfile            # Custom image with pyhive
│   └── requirements.txt
├── app/                      # Streamlit NL2SQL
│   ├── streamlit_app.py      # Demo + auto chart
│   ├── Dockerfile
│   └── requirements.txt
├── web/                      # Nginx + ECharts
│   ├── screen.html
│   ├── css/screen.css
│   ├── js/screen.js
│   ├── js/echarts.min.js     # Local (jsdelivr blocked in CN)
│   ├── data/china.json       # Local map
│   └── nginx.conf
├── superset/                 # Custom Superset
│   ├── Dockerfile            # + pyhive + clickhouse-connect
│   ├── superset_config.py
│   └── bootstrap.py          # One-click datasources + 5 charts + dashboard
├── sql/
│   ├── clean/                # 5 cleaning SQL scripts
│   ├── dwd/                  # ODS→DWD star model ETL
│   ├── dws/                  # DWS subject aggregation
│   └── ads/                  # ADS metric layer
├── python/
│   ├── hive_client.py        # Dual-mode Hive connector
│   ├── nl2sql.py             # Schema + prompt + generator
│   └── forecast_model.py     # LSTM / Prophet
├── scripts/
│   ├── e2e_verify.py         # 40-item end-to-end checklist
│   ├── sync_to_clickhouse.py # ADS → ClickHouse HTTP sync
│   └── stress_test.py        # ThreadPoolExecutor load test
├── docs/
│   ├── 需求文档.md
│   ├── 数据质量清洗报告.md
│   ├── 数仓架构设计文档.md
│   ├── 部署手册.md
│   ├── API配置指南.md
│   ├── 压力测试记录.md
│   ├── 预测建模分析报告.md
│   ├── AI智能洞察与反思.md
│   ├── Git协同记录.md
│   ├── e2e_check_result.csv  # Week 5 verification output
│   └── README.md             # All-in-one project index
├── lib/
│   └── mysql-connector-j.jar # Metastore dependency
├── data/                     # Raw CSV (gitignored)
└── README.md
```

---

## Quick Start

### 1. Prerequisites

- Docker Desktop 4.0+ (Windows / macOS / Linux, with WSL2 on Windows)
- 8 GB free RAM, 20 GB disk
- Python 3.11 (for local scripts only)

### 2. Clone & Up

```bash
git clone https://github.com/wangyuhang-gl/ydsh-project.git
cd ydsh-project
docker compose up -d mysql hive-metastore hive-server clickhouse api app web
# Wait ~2 minutes for Hive to initialize
docker compose up -d superset
```

### 3. Initialize Superset (first time only)

```bash
docker exec ydsh-superset superset db upgrade
docker exec ydsh-superset superset init
docker exec ydsh-superset superset fab create-admin \
  --username admin --firstname YDSH --lastname Admin \
  --email admin@ydsh.local --password "Admin@12345"

# One-click datasources + 5 charts + dashboard
docker cp superset/bootstrap.py ydsh-superset:/tmp/bootstrap.py
docker exec ydsh-superset python /tmp/bootstrap.py
```

### 4. Data Sync + E2E Check

```bash
python scripts/sync_to_clickhouse.py   # ADS → ClickHouse
python scripts/e2e_verify.py            # 40-item verification
python scripts/stress_test.py           # 10/20 concurrency load test
```

### 5. Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| **Superset Dashboard** | http://localhost:8088/superset/dashboard/ydsh-overview/ | admin / Admin@12345 |
| **ECharts Screen** | http://localhost:8090/ | — |
| **Streamlit NL2SQL** | http://localhost:8501/ | — |
| **Flask API Health** | http://localhost:5000/api/health | — |
| **ClickHouse Ping** | http://localhost:8123/ping | — |

### 6. Stop & Clean

```bash
docker compose down                    # Stop containers, keep data volumes
docker compose down -v                 # Remove ALL data (factory reset)
```

---

## Verification Checklist

All verified on 2026-11-20:

| Check | Result |
|-------|--------|
| CSV 15,600 → ODS 15,600 (zero loss) | ✅ |
| ODS 15,600 → DWD 15,000 (600 dirty rows filtered, 3.85%) | ✅ |
| DWD GMV = DWS GMV = ADS GMV = 979,947,019.46 (0.0000% diff) | ✅ |
| DWS daily rows = ADS daily rows = 366 | ✅ |
| ClickHouse 6 tables all match Hive ADS row counts | ✅ |
| 4 entry points all HTTP 200 (API / screen / Streamlit / Superset) | ✅ |
| KPI endpoint returns real values (GMV 979M, orders 9.8K, AOV 99K) | ✅ |
| Stress test 10/20 concurrency, 100% success, P99 < 60ms | ✅ |

Full CSV: `docs/e2e_check_result.csv` (40 checks, 14 PASS + 26 INFO + 0 FAIL)

---

## Tech Notes (Known Pitfalls)

### Windows Port Reservation
Port 10001 falls into Hyper-V's reserved 9925–10024 range → changed to 12001. Check exclusions:
```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

### sasl 0.3.1 on Python 3.11
`sasl` is a C extension that removed `longintrepr.h` in Python 3.11. Fix:
```
pure-sasl==0.6.2           # Pure Python drop-in replacement
thrift_sasl==0.4.3 --no-deps  # Install separately to avoid pulling sasl
```

### Superset Official Image Won't Auto-Init
`run-server.sh` only starts gunicorn — **no automatic `db upgrade`**. Must manually run `superset db upgrade → init → fab create-admin`.

### Container Network Hostnames
From Superset / Flask / Streamlit containers, use service names (`hive-server:10000`, `clickhouse:8123`), **NOT `localhost`**.

### ECharts CDN Blocked in Mainland China
`cdn.jsdelivr.net` often times out → download `echarts.min.js` from `registry.npmmirror.com` and serve locally.

---

## Roadmap

### Done
- [x] Week 1: Dev environment + Hive Metastore MySQL migration
- [x] Week 2: 5-type data cleaning + ODS/DWD/DWS/ADS 4-layer modeling + star model
- [x] Week 3: DWS/ADS ETL + KPI + forecasting (LSTM/Prophet) + NL2SQL + Git PR workflow
- [x] Week 4: Docker Compose 8 services + Superset 5-chart dashboard + ECharts screen + Streamlit + ClickHouse sync + stress test + 3 deployment docs
- [x] Week 5: End-to-end integration verification + requirements doc + architecture doc updates + English README + defense prep

### Future
- [ ] Real-time pipeline (Kafka + Flink)
- [ ] Airflow/DolphinScheduler orchestration
- [ ] Prometheus + Grafana monitoring
- [ ] Multi-env (dev/staging/prod)
- [ ] Automated data lineage
- [ ] User behavior (ods_user_behavior) ETL

---

## Contributing

Pull requests welcome. Please follow conventional commits:
```
feat(scope): new feature
docs(scope): documentation update
fix(scope): bug fix
refactor(scope): refactoring without behavior change
```

Feature branches → merge to `main` via PR.

---

## License

MIT License — free for personal and educational use.

---

## Team

Built by 王宇航 as a 5-week industrial project under **企业项目实战实训** curriculum.

GitHub: https://github.com/wangyuhang-gl/ydsh-project
