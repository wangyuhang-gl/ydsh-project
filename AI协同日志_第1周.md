# 第 1 周 AI 协同日志

- 团队：云购生活项目组　成员：王宇航　填写日期：2026-10-28

---

## 一、使用的 AI 工具 / 模型

- 工具名称：Trae IDE（内置 AI 编程助手）　模型版本：Kimi-K3
- 辅助：Beeline（Hive 4.0.0）、Docker Desktop、PowerShell 5

---

## 二、AI 协同记录表（共 8 条）

| 序号 | 提问 / 任务描述 | AI 产出摘要 | 人工修改与验证 | 是否采纳 |
|------|----------------|-------------|----------------|----------|
| 1 | 用 Docker Compose 编排 Hive + MySQL 环境，beeline 能连 Hive | 产出 docker-compose.yml：mysql / hive-metastore / hive-server 三服务，含 mysql healthcheck、warehouse volume、./data 挂载 | 人工执行 `docker compose up -d` 验证三容器全 Up，beeline 连通；发现默认 Derby 不持久化，后续单独修复 | 是 |
| 2 | 为 6 张业务表编写 ODS 建表与 LOAD 脚本，导入 CSV | 产出 create_ods.sql（含 DROP IF EXISTS、skip.header.line.count）、load_ods.sql（LOAD DATA LOCAL INPATH） | 人工在 beeline 执行并校验行数：ods_user 1000、ods_order 15600、ods_order_item 37549、ods_user_behavior 60000，与数据字典一致 | 是 |
| 3 | 五维度（完整性/唯一性/有效性/一致性/及时性）扫描 6 张表，量化脏数据 | 产出 quality_scan_5dim.sql（拆小查询规避 Tez counters 超限），扫描结果写入 scan_result.csv | 人工核对扫描结果：gender 8 种写法、member_level 12 种、order_id 重复 600 行、负价格 20 条等，全部与抽样一致，整理为《数据质量预评估表》 | 是 |
| 4 | 编写缺失值清洗脚本（dwd_user/dwd_product/dwd_store） | 产出 clean_missing_values.sql：age 均值填充、email 空→'unknown'、gender 中英→中文、register_date 统一 yyyy-MM-dd、phone 去横杠、price 取绝对值、launch_date 空→'2024-01-01' | 人工执行后验证 dwd_user=1000、dwd_product=600、dwd_store=60，抽查 gender 仅剩"男/女"，日期格式统一 | 是 |
| 5 | 编写去重与异常值清洗脚本（dwd_order/dwd_order_item/dwd_user_behavior） | 产出 clean_duplicates.sql：ROW_NUMBER OVER(PARTITION BY order_id ORDER BY order_time DESC) 去重；quantity ≤0 重置为 1 | 人工执行后验证 ods_order 15600 → dwd_order 15000（恰好剔除 600 重复），dwd_order 中 order_id 全部唯一 | 是 |
| 6 | 修复"容器重启丢元数据"问题 | 诊断出根因为 Hive 默认嵌入式 Derby 存于容器可写层；给出 MySQL 迁移方案：加 mysql-connector-j.jar 挂载、hive-metastore 配 DB_DRIVER=mysql 与 JDO 参数、hive-server 配 thrift URI 指向 metastore | 人工下载 mysql-connector-j-8.3.0.jar、修改 compose、重建容器，验证 schematool 自动 init 到 MySQL，rm hive-server 后数据仍在 | 是 |
| 7 | 修复"ODS 行数翻倍"问题 | 诊断根因为 hive-warehouse volume 残留上次 LOAD 的文件（Hive LOAD 生成 _copy_1 而非覆盖）；给出 DROP DATABASE CASCADE + 清空 warehouse + 单次 LOAD 的修复流程 | 人工执行后 warehouse 目录下每张表仅剩 1 个 csv，行数回归数据字典值 | 是 |
| 8 | 撰写 README.md、环境搭建笔记、数据质量预评估表，整理 Git 提交 | 产出三份文档，提交信息遵循 feat:/fix:/docs: 规范，推送 GitHub | 人工校对团队信息（王宇航一人）、提交规范、.gitignore 排除项，确认远程仓库可访问 | 是 |

---

## 三、AI 产出成果清单

- **由 AI 生成的内容**：
  - `docker-compose.yml`（含 MySQL Metastore 持久化配置）
  - `sql/ods/create_ods.sql`、`sql/ods/load_ods.sql`、`sql/ods/quality_scan_5dim.sql`
  - `sql/clean/clean_missing_values.sql`、`sql/clean/clean_duplicates.sql`
  - `README.md`、`docs/环境搭建笔记.md`、`docs/数据质量预评估表.md`
- **由人工编写的内容**：
  - `data/` 目录下 6 个模拟业务 CSV 源数据
  - 团队信息与项目计划的最终确认
- **人机协作完成的内容**：
  - 五维度数据质量扫描结果的人工核对与表格化整理
  - 两个运行时问题（Metastore 持久化、行数翻倍）的诊断—修复—验证闭环
  - Git 提交信息的规范性校验

---

## 四、问题与解决

- **遇到的问题 1**：`docker compose down && up` 后 Hive 中所有库表消失。
  - AI 是否有效解决：是，AI 诊断出根因为嵌入式 Derby 存于容器层，并给出完整 MySQL 迁移方案。
  - 最终如何解决：下载 mysql-connector-j.jar 挂载到 hive lib，hive-metastore 切到 MySQL（`DB_DRIVER=mysql` + JDO 连接参数），hive-server 通过 `SERVICE_OPTS=-Dhive.metastore.uris=thrift://hive-metastore:9083` 指向 metastore。验证 rm hive-server 重建后数据完整保留。

- **遇到的问题 2**：ODS 表 COUNT(*) 是 CSV 行数的 2 倍。
  - AI 是否有效解决：是，AI 定位到 warehouse 目录内存在 `xxx.csv` 与 `xxx_copy_1.csv` 两个文件，根因为重复 LOAD。
  - 最终如何解决：`DROP DATABASE CASCADE` + 手动清空 warehouse 目录 + 单次 LOAD，行数回归预期值。

- **遇到的问题 3**：大 UNION ALL 查询报 `Too many counters: 121 max=120`。
  - AI 是否有效解决：是。
  - 最终如何解决：拆为多个小 SELECT 分别执行，并在脚本开头 `SET tez.counters.max=2000`。

---

## 五、反思与总结

- **AI 协同带来的价值**：
  - 环境编排、建表 SQL、清洗 SQL 等标准化产出效率极高，避免手写大量重复 DDL；
  - 问题诊断能力突出，能从日志快速定位 Derby 持久化、warehouse 残留、Tez counters 等根因；
  - 文档撰写（README、笔记、评估表）结构化、要点齐全，显著节省整理时间。

- **AI 的局限与风险**：
  - Tez / Hive 配置类问题需要真实执行环境验证，AI 给出的 `SET tez.counters.max` 是否生效需实测；
  - AI 不直接知道本机 Docker 是否启动、容器内文件是否存在，需人工确认状态；
  - 生成的 SQL 默认值、枚举映射规则需人工结合业务字典核对，避免错误规则被采纳。

- **本次协作中我的能力提升**：
  - 掌握了 Docker Compose 编排 Hive + MySQL 及 Metastore 持久化的完整方案；
  - 理解了 Hive "读时模式"与 LOAD 行为（不覆盖、生成 _copy_N）；
  - 熟悉了数据质量五维度评估方法与 ROW_NUMBER 去重范式；
  - 提升了基于 AI 产出进行人工验证、根因定位的能力。

- **对 AI 协同的改进建议**：
  - 涉及容器状态、文件存在性等环境信息时，先让 AI 执行检查命令再决策；
  - 对 AI 生成的 SQL 必须在 beeline 中实测，尤其是含窗口函数、正则的语句；
  - 关键提交前人工核对团队信息、.gitignore 排除项，避免敏感或临时文件入库。
