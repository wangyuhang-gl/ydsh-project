# 云购生活数据仓库与经营分析可视化系统

> 基于 Docker + Hive + MySQL 的企业级数据仓库实训项目

## 一、团队信息

| 角色 | 姓名 | 职责分工 |
|------|------|----------|
| 组长 / 数据工程师 | 王宇航 | 环境搭建、ODS 层建模、数据导入、质量评估、数据清洗、Git 仓库管理（全部工作） |

> 本项目由王宇航一人独立完成，承担架构设计、开发与文档撰写全部职责。

## 二、项目背景

云购生活是一家连锁超市集团，业务系统（ERP / POS / 线上商城）每天产生用户、商品、门店、订单、订单明细、用户行为六类数据。本项目搭建分层数据仓库（ODS → DWD → DWS → ADS），对原始数据进行清洗加工，为经营分析、会员运营与销售看板提供可靠数据支撑。

## 三、技术栈

| 组件 | 版本 | 用途 |
|------|------|------|
| Docker Desktop | WSL2 backend | 容器化运行环境 |
| Apache Hive | 4.0.0 | 数据仓库引擎（HiveServer2 + Metastore） |
| MySQL | 8.0 | Hive Metastore 元数据持久化 |
| Beeline | 4.0.0 | Hive JDBC 客户端 |
| Git / GitHub | - | 版本管理与协作 |

## 四、项目计划（第 1 周）

| 子任务 | 内容 | 状态 |
|--------|------|------|
| 1 | 环境搭建：docker-compose 编排 MySQL + Hive Metastore + HiveServer2 | ✅ 已完成 |
| 2 | Git 仓库初始化：.gitignore、规范提交信息、推送 GitHub | ✅ 已完成 |
| 3 | ODS 层建表与数据导入：6 张业务表、11 万+ 行 CSV | ✅ 已完成 |
| 4 | 数据质量预评估：五维度（完整性/唯一性/有效性/一致性/及时性）扫描 | ✅ 已完成 |
| 5 | 缺失值处理：dwd_user / dwd_product / dwd_store | ✅ 已完成 |
| 6 | 重复值与异常值处理：dwd_order / dwd_order_item / dwd_user_behavior | ✅ 已完成 |

## 五、目录结构

```
PyCharmMiscProject/
├── docker-compose.yml               # Docker 编排（MySQL + Hive，Metastore 已切换 MySQL 持久化）
├── lib/mysql-connector-j.jar        # MySQL JDBC 驱动（Metastore 依赖，不入库）
├── data/                            # 6 个源数据 CSV（不入库，见 .gitignore）
├── sql/
│   ├── ods/
│   │   ├── create_ods.sql               # ODS 层 6 张表建表脚本
│   │   ├── load_ods.sql                 # CSV 数据导入脚本
│   │   ├── data_quality_assessment.sql  # 数据质量初步评估脚本
│   │   └── quality_scan_5dim.sql        # 五维度质量扫描脚本（预评估表数据源）
│   └── clean/
│       ├── clean_missing_values.sql     # 缺失值/格式/业务逻辑清洗 → dwd_user/dwd_product/dwd_store
│       └── clean_duplicates.sql         # 去重/异常值清洗 → dwd_order/dwd_order_item/dwd_user_behavior
└── docs/
    ├── 环境搭建笔记.md               # Docker/Hive/MySQL 启动问题与解决记录
    └── 数据质量预评估表.md           # 五维度扫描结果汇总
```

## 六、快速开始

```powershell
# 1. 启动全部容器
docker compose up -d

# 2. 连接 Hive
docker exec -it ydsh-hive-server beeline -u "jdbc:hive2://localhost:10000"

# 3. 查看数据
show databases;
use ydsh_dwd;
select count(*) from dwd_order;   -- 15000
```

> 详细排障步骤见 [docs/环境搭建笔记.md](docs/环境搭建笔记.md)。

## 七、本周成果一览

| 层 | 表 | 行数 | 说明 |
|----|----|------|------|
| ODS | ods_user | 1,000 | 用户原始数据（含脏数据） |
| ODS | ods_product | 600 | 商品原始数据 |
| ODS | ods_store | 60 | 门店原始数据 |
| ODS | ods_order | 15,600 | 订单原始数据（含 600 条重复） |
| ODS | ods_order_item | 37,549 | 订单明细原始数据 |
| ODS | ods_user_behavior | 60,000 | 用户行为原始数据 |
| DWD | dwd_user | 1,000 | 清洗后用户（年龄/性别/日期/会员等级已标准化） |
| DWD | dwd_order | 15,000 | 去重后订单（600 条重复已剔除） |
| DWD | dwd_order_item | 37,549 | 异常数量已修正 |

## 八、Git 提交规范

采用 Conventional Commits：

- `feat:` 新功能 / 新脚本
- `fix:` 问题修复
- `docs:` 文档变更
- `chore:` 配置 / 杂项
