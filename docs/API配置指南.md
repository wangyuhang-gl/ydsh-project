# API 配置指南

> 本文说明第 4 周系统涉及的所有外部 API 与密钥配置，覆盖获取、注入、轮换与安全检查。

---

## 一、配置项总览

| 配置项 | 用途 | 存放位置 | 是否入库 |
|--------|------|---------|---------|
| `DEEPSEEK_API_KEY` | 大模型 NL2SQL 调用 | `.env` | 否 |
| `DEEPSEEK_BASE_URL` | 大模型接口地址 | `.env` | 否 |
| `LLM_MODEL` | 模型名 | `.env` | 否 |
| `SUPERSET_SECRET_KEY` | Superset 会话加密 | `.env` | 否 |
| `CLICKHOUSE_PASSWORD` | ClickHouse 默认用户密码 | `.env` | 否 |
| `MYSQL_ROOT_PASSWORD` | MySQL 元数据库密码 | `.env` / compose | 否 |
| `.env.example` | 配置模板（占位值） | 仓库根目录 | **是** |

## 二、获取 DeepSeek API Key

1. 访问 https://platform.deepseek.com/
2. 注册 / 登录后进入「API Keys」页面
3. 点击「创建 API Key」，复制生成的 `sk-` 开头字符串
4. **只显示一次**，请立即保存到密码管理器

> 若使用其它 OpenAI 兼容服务，只需同时修改 `DEEPSEEK_BASE_URL` 与 `LLM_MODEL` 即可，
> 代码通过 `openai` SDK 调用，不绑定特定厂商。

## 三、密钥注入方式

### 3.1 本地开发

```bash
copy .env.example .env
```

编辑 `.env`：

```
DEEPSEEK_API_KEY=sk-你的真实密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
SUPERSET_SECRET_KEY=请用下面命令生成
CLICKHOUSE_PASSWORD=自定义强密码
```

生成随机密钥：

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 3.2 Docker 部署

`docker-compose.yml` **只写变量引用**，不写明文：

```yaml
environment:
  DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY:-}
  SUPERSET_SECRET_KEY: ${SUPERSET_SECRET_KEY:-change-me}
```

Docker Compose 会自动读取同目录的 `.env` 并注入容器环境变量。

### 3.3 代码读取

统一通过环境变量读取，禁止硬编码：

```python
import os
api_key = os.environ.get("DEEPSEEK_API_KEY")
if not api_key:
    return None   # 进入演示模式，不崩溃
```

## 四、安全要点

| 风险 | 说明 | 措施 |
|------|------|------|
| 密钥误提交 Git | `.env` 被 `git add` | `.env` 已写入 `.gitignore`；提交前执行 `git status` 确认 |
| 密钥硬编码 | 源码中出现 `sk-xxx` | 全量搜索 `sk-`，只允许出现在 `.env`（不入库） |
| 密钥泄露到日志 | 打印包含密钥的 URL | 日志只打印「是否配置」，不打印值 |
| 容器镜像包含密钥 | `COPY .env` 进镜像 | Dockerfile 不 COPY `.env`，只用 build-arg 或运行时注入 |
| 数据库弱口令 | root/root 默认密码 | 生产环境改用强密码并限制端口绑定（仅 127.0.0.1） |

### 4.1 提交前自检

```bash
git status
git ls-files | Select-String "^\.env$"      # 应无输出
git grep -n "sk-" -- ":!*.md"               # 应无真实密钥
```

### 4.2 密钥轮换流程

1. 在平台控制台**先创建新 Key**（保证服务不中断）
2. 更新 `.env` 中的 `DEEPSEEK_API_KEY`
3. 重启相关容器：`docker compose up -d --force-recreate app`
4. 验证新 Key 可用后，**在控制台删除旧 Key**
5. 记录轮换时间到运维日志

建议每 90 天轮换一次；发生疑似泄露时立即轮换。

### 4.3 权限最小化

- DeepSeek Key：只授予「推理调用」权限，不授予账户管理权限
- MySQL：应用侧不使用 root，建议新建只读账号
- ClickHouse：默认用户仅内网访问，宿主机端口不对外暴露
- Superset：默认 `admin/admin` 首次登录后立即修改

## 五、Superset 数据源连接串

| 数据源 | 连接串 | 说明 |
|--------|--------|------|
| Hive | `hive://hive@hive-server:10000/ydsh_ads` | 容器内服务名，端口 10000 |
| ClickHouse | `clickhousedb://default:<密码>@clickhouse:8123/ydsh_ads` | 需先运行同步脚本 |
| MySQL | **不要连接** | 本项目 MySQL 仅存 Metastore 元数据 |

## 六、Flask 数据接口

| 接口 | 参数 | 返回内容 |
|------|------|---------|
| `GET /api/health` | — | 健康检查 |
| `GET /api/kpi` | — | GMV/订单量/AOV/活跃用户/复购率 |
| `GET /api/trend` | `days`（默认 30，最大 366） | 每日 GMV、订单量、用户数 |
| `GET /api/category` | — | 品类销售额、订单量、销量、客单价 |
| `GET /api/channel` | — | 渠道 GMV、订单量、AOV、占比 |
| `GET /api/region` | — | 省份 GMV、订单量、门店数 |
| `GET /api/user_segment` | — | 用户价值分层 |
| `GET /api/scatter` | — | 散点图数据 |
| `GET /api/heatmap` | — | 时段 × 品类订单量 |

统一返回格式：

```json
{"code": 0, "data": [...], "ts": 1730985600}
```

失败返回：

```json
{"code": 500, "msg": "错误原因"}
```

所有接口带 30 秒内存缓存（可用 `API_CACHE_TTL` 环境变量调整）。

## 七、环境变量完整清单

| 变量 | 默认值 | 作用域 | 说明 |
|------|--------|--------|------|
| `DEEPSEEK_API_KEY` | 空 | app | 留空则进入演示模式 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | app | OpenAI 兼容地址 |
| `LLM_MODEL` | `deepseek-chat` | app | 模型名 |
| `SUPERSET_SECRET_KEY` | 内置默认 | superset | 生产必须覆盖 |
| `CLICKHOUSE_PASSWORD` | `clickhouse` | clickhouse / superset | 默认用户密码 |
| `HIVE_HOST` | `hive-server` | api / app | 容器内 Hive 服务名 |
| `HIVE_PORT` | `10000` | api / app | 容器内端口 |
| `HIVE_DB` | `ydsh_ads` | api / app | 默认库 |
| `HIVE_AUTH` | `NONE` | api / app | 认证方式 |
| `API_CACHE_TTL` | `30` | api | 接口缓存秒数 |
| `API_PORT` | `5000` | api | 监听端口 |

## 八、验证配置是否生效

```bash
# 1. 检查容器内是否注入了 Key（不打印值）
docker compose exec app python -c "import os; print('KEY_SET' if os.environ.get('DEEPSEEK_API_KEY') else 'KEY_MISSING')"

# 2. 测试 NL2SQL 真实调用
start http://localhost:8501

# 3. 检查 .env 未被 Git 跟踪
git status --porcelain | Select-String "\.env"
```
