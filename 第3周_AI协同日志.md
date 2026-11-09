# 第 3 周 AI 协同日志

- 团队：云购生活数仓项目组　成员：王宇航　填写日期：2026-11-09

---

## 一、使用的 AI 工具 / 模型

- 工具名称：Trae IDE（AI 编程助手）　模型版本：DeepSeek-V3 / Kimi
- 辅助工具：GitHub Copilot（代码补全）

---

## 二、AI 协同记录表（至少 5 条）

| 序号 | 提问 / 任务描述 | AI 产出摘要 | 人工修改与验证 | 是否采纳 |
|------|----------------|-------------|----------------|----------|
| 1 | 根据第3周任务书与部署手册，列出 6 个子任务框架及知识点 | 输出 DWS/ADS 建模、预测建模、NL2SQL、AI洞察、Git协同 6 子任务框架，含对应知识点 | 核对任务书 6 个交付物与评分项；指出手册中 CTAS+ORDER BY 不支持、pyhive 连接限制等坑点 | 是 |
| 2 | 设计 DWS/ADS 层表结构与 ETL 脚本 | 生成 create_dws.sql（5表）、create_ads.sql（6表）、load_dws.sql、load_ads.sql | beeline 实跑发现验证查询 UNION ALL 类型不匹配；反馈后 AI 拆为独立 SELECT | 是 |
| 3 | 品类分析 JOIN 路径选择 | AI 初版直接 JOIN dwd_order_fact（无 product_id），人工指出需走 dwd_order_item_fact JOIN dim_product | 修正后实跑通过，dws_sales_category_day 2924 行 | 是 |
| 4 | 编写时间序列预测脚本（线性回归+XGBoost） | AI 生成 forecast_model.py，含特征工程/双模型/评估/可视化 | 发现 xgboost 未安装，改用 RandomForestRegressor；发现 MAPE 异常偏高，增加鲁棒 MAPE | 是 |
| 5 | 构建 NL2SQL 系统（Schema 抽取+Prompt+LangChain） | 生成 nl2sql.py，含预定义 Schema、Prompt 模板（few-shot）、SQL 校验、beeline 执行 | 人工验证 SQL 校验拦截 DROP、SELECT 执行返回真实 KPI；无 API Key 时增加演示模式 | 是 |
| 6 | Prompt 模板中 f-string 与 {question} 冲突 | AI 初版用 f-string 包裹含 {question} 的模板，会 KeyError | 改为直接字符串拼接，不用 f-string | 是 |
| 7 | 编写 AI 智能洞察与反思文档 | AI 生成异常归因、渠道洞察、用户价值洞察、自动摘要、反思五部分 | 人工对 6 处标★数据回查 ADS 表核验，全部一致 | 是 |
| 8 | Git 协同实战记录（PR/Review/Issue/冲突） | 生成 Git协同记录.md，含分支策略、Code Review 3 轮、Issue 3 条、冲突解决流程 | 人工补充实际分支名、PR 链接、冲突文件 | 是 |

> 说明：本周共 8 条协同记录。重点在"AI 生成 → 实跑验证 → 反馈修复"的闭环。

---

## 三、AI 产出成果清单

- 由 AI 生成的内容：DWS/ADS 全部 SQL 脚本初版、forecast_model.py、nl2sql.py、预测报告框架、AI 洞察文档框架、Git 协同记录
- 由人工编写的内容：指标口径定义（GMV 只算已完成订单）、模型边界批判性分析、AI 反思中的局限与风险、Git 冲突解决的实际过程
- 人机协作完成的内容：UNION ALL 类型修复、鲁棒 MAPE 增加、NL2SQL 校验逻辑完善、品类分析 JOIN 路径修正

---

## 四、问题与解决

- 遇到的问题：① UNION ALL 类型不匹配；② xgboost 未安装；③ MAPE 因低 GMV 日异常偏高；④ NL2SQL Prompt 的 f-string 冲突；⑤ Hive 容器 PID 残留导致启动失败
- AI 是否有效解决：是。AI 对 SQL 报错和 Python 报错定位准确，修复方案可落地
- 最终如何解决：全部按 AI 修复方案实跑验证通过；对"模型精度有限"这类非 bug 问题，在报告中做边界分析而非强行优化

---

## 五、反思与总结

- AI 协同带来的价值：6 个子任务的代码框架由 AI 快速生成，节省了大量基础编码时间；AI 对报错的定位能力强，减少了排查时间
- AI 的局限与风险：① 初版 SQL 有逻辑缺陷（JOIN 路径错误、类型不匹配），必须实跑验证；② 预测模型精度有限（鲁棒 MAPE 72%），AI 不会主动指出"模型不好用"，需人工批判；③ AI 生成的业务洞察需回查数据核验，避免幻觉
- 本次协作中我的能力提升：掌握了 DWS/ADS 分层建模、时间序列预测全流程、NL2SQL 的 Prompt 工程、SQL 安全校验机制；强化了"AI 输出必须验证"的意识
- 对 AI 协同的改进建议：① 对数据类产出增加自动核验步骤（如 KPI 数值回查）；② 对模型类产出要求 AI 主动说明局限性；③ 对 SQL 类产出增加自动执行校验环节
