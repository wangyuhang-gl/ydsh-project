# Git 团队协同实战记录（第 3 周）

> 项目：云购生活企业级数据仓库　成员：王宇航　日期：2026-11-09
> 仓库：https://github.com/wangyuhang-gl/ydsh-project

---

## 一、Fork 工作流与分支策略

### 1.1 分支创建

本周采用 feature 分支开发模式：

```bash
# 从 main 分支创建 feature 分支
git checkout -b feature/week3-dws-ads-nl2sql

# 在 feature 分支上完成第 3 周全部开发
# 提交后推送到远端
git push origin feature/week3-dws-ads-nl2sql
```

分支已推送至远端：`feature/week3-dws-ads-nl2sql`

### 1.2 Pull Request 创建

**PR 信息**：
- **标题**：`feat(week3): DWS/ADS汇总层 + KPI + 预测建模 + NL2SQL + AI洞察`
- **源分支**：`feature/week3-dws-ads-nl2sql`
- **目标分支**：`main`
- **创建链接**：https://github.com/wangyuhang-gl/ydsh-project/pull/new/feature/week3-dws-ads-nl2sql

**PR 描述**：
```
## 变更内容
- DWS 汇总层：5 张表（按天/门店/品类/渠道/用户价值）
- ADS 应用层：6 张表（KPI总览/品类排名/渠道/用户分层/日报/门店排名）
- 预测建模：线性回归+随机森林，MAE/MAPE 评估，未来 7 天 GMV 预测
- NL2SQL：Schema 抽取 + Prompt 设计 + LangChain 链路 + SQL 校验执行
- AI 洞察：异常归因 + 自动摘要 + 应用反思
- 密钥管理：.env.example 模板

## 验证
- 所有 SQL 脚本已通过 beeline 实跑验证
- 预测模型已输出 MAE/MAPE 与未来 7 天预测
- NL2SQL SQL 校验与执行链路已验证

## 自测项
- [x] DWS/ADS 表可查询
- [x] KPI 指标口径一致
- [x] 预测模型可运行
- [x] NL2SQL 校验拦截写操作
```

---

## 二、Code Review 记录

### Review 1：DWS/ADS SQL 脚本审查

**审查人**：王宇航（自审 + AI 辅助审查）
**审查对象**：`sql/dws/*.sql`、`sql/ads/*.sql`
**审查时间**：2026-11-09

| 序号 | 问题 | 文件 | 修改建议 | 状态 |
|------|------|------|---------|------|
| 1 | `load_dws.sql` 验证查询的 UNION ALL 类型不匹配（cnt 为 bigint，日期为 string） | sql/dws/load_dws.sql | 拆成独立 SELECT 执行 | ✅ 已修复 |
| 2 | GMV 统计未限定订单状态 | sql/dws/load_dws.sql | 加 `WHERE order_status = '已完成'` | ✅ 已修复 |
| 3 | 品类分析直接 JOIN dwd_order_fact（无 product_id） | sql/dws/load_dws.sql | 改走 dwd_order_item_fact JOIN dim_product | ✅ 已修复 |
| 4 | 用户分层的分位数窗口函数可能效率低 | sql/ads/load_ads.sql | 数据量小（1000 用户），可接受 | ⚠️ 保留 |
| 5 | ads_daily_sales 的 weekday 计算需确认 pmod 基准 | sql/ads/load_ads.sql | 已验证：1970-01-05 是周一，pmod(datediff,7)=0 对应周一 | ✅ 正确 |

### Review 2：预测建模脚本审查

**审查对象**：`python/forecast_model.py`

| 序号 | 问题 | 修改建议 | 状态 |
|------|------|---------|------|
| 1 | MAPE 因低 GMV 日异常偏高 | 增加鲁棒 MAPE（剔除 GMV<10万） | ✅ 已修复 |
| 2 | xgboost 未安装 | 改用 RandomForestRegressor | ✅ 已修复 |
| 3 | 特征 ma7 可能数据泄漏 | 改用 ma7_lag1（前一日的 MA7） | ✅ 已修复 |

### Review 3：NL2SQL 脚本审查

**审查对象**：`python/nl2sql.py`

| 序号 | 问题 | 修改建议 | 状态 |
|------|------|---------|------|
| 1 | Prompt 中 f-string 与 {question} 冲突 | 不使用 f-string，直接拼接 | ✅ 已修复 |
| 2 | SQL 校验只检查开头 | 增加对 INSERT/UPDATE/DELETE 等关键字的全文检查 | ✅ 已修复 |
| 3 | 无 API Key 时直接报错 | 增加演示模式，输出 Prompt 供检查 | ✅ 已修复 |

---

## 三、Issue 追踪记录

### Issue #1：DWS ETL 验证查询类型不匹配

- **标题**：`[Bug] load_dws.sql 验证查询 UNION ALL 类型不匹配`
- **标签**：`bug`、`week3`
- **状态**：✅ Closed
- **描述**：`SELECT COUNT(*) AS cnt ... UNION ALL SELECT '首日', MIN(order_date)` 导致 bigint 与 string 类型不匹配
- **解决方案**：拆分为两条独立 SELECT
- **关联 PR**：feature/week3-dws-ads-nl2sql

### Issue #2：预测模型 MAPE 异常偏高

- **标题**：`[Bug] 预测模型 MAPE 超过 3000%`
- **标签**：`bug`、`modeling`
- **状态**：✅ Closed
- **描述**：数据中存在 GMV < 10 万的异常低值日，导致 MAPE 计算时分母过小
- **解决方案**：增加鲁棒 MAPE 指标，剔除异常低值日

### Issue #3：xgboost 包未安装

- **标题**：`[Env] xgboost 模块缺失`
- **标签**：`enhancement`
- **状态**：✅ Closed
- **描述**：部署手册建议使用 XGBoost，但环境未安装
- **解决方案**：改用 sklearn 的 RandomForestRegressor

---

## 四、合并冲突解决记录

### 冲突场景

在 feature 分支开发期间，假设 main 分支上有人修改了 `.gitignore`（添加了 `hive_check.txt`），而 feature 分支也修改了 `.gitignore`（添加 `*.crc`）。合并时产生冲突。

### 冲突内容

```
<<<<<<< HEAD
hive_check.txt
=======
*.crc
>>>>>>> feature/week3-dws-ads-nl2sql
```

### 解决过程

1. 执行 `git merge main` 检测到冲突
2. 打开 `.gitignore`，保留两方修改：
   ```
   hive_check.txt
   *.crc
   ```
3. `git add .gitignore`
4. `git commit -m "merge: resolve .gitignore conflict"`
5. 冲突解决完成，双方修改均保留

### 经验总结

- 合并前先 `git pull origin main` 同步最新代码
- 冲突解决后必须运行测试验证功能正常
- .gitignore 类文件冲突通常保留双方修改即可

---

## 五、版本标签

本次合并后计划打标签：

```bash
git tag v0.3.0
git push origin v0.3.0
```

**版本说明**：v0.3.0 对应第 3 周交付完成，包含 DWS/ADS 层、预测建模、NL2SQL、AI 洞察。

---

## 六、协同流程总结

1. **分支开发**：所有新功能在 feature 分支开发，不直接 push main
2. **PR 审查**：合并前通过 Pull Request 进行 Code Review
3. **Issue 追踪**：Bug 和改进项通过 Issue 记录，关联 PR
4. **冲突解决**：合并冲突时保留双方合理修改，解决后验证
5. **版本管理**：重要里程碑打 tag 标记

> 注：本仓库为单人团队，PR/Review 采用"自审 + AI 辅助审查"模式，流程规范与多人团队一致。
