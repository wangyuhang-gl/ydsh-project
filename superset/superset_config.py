"""Superset 配置文件：密钥、元数据库、可视化默认参数"""
import os

# 密钥：优先读环境变量，禁止使用默认值上线
SECRET_KEY = os.environ.get("SUPERSET_SECRET_KEY", "ydsh-superset-secret-change-me")
if SECRET_KEY == "ydsh-superset-secret-change-me":
    print("[WARN] SUPERSET_SECRET_KEY 使用默认值，请通过 .env 注入生产密钥")

# 元数据库：SQLite 落在持久化卷 /app/superset_home 内
SQLALCHEMY_DATABASE_URI = "sqlite:////app/superset_home/superset.db"

# 安全
WTF_CSRF_ENABLED = True
TALISMAN_ENABLED = False          # 本地 HTTP 部署，关闭 HTTPS 强制
ENABLE_PROXY_FIX = True

# 查询与展示
ROW_LIMIT = 10000
DEFAULT_FEATURE_FLAGS = {
    "ENABLE_TEMPLATE_PROCESSING": True,
    "DASHBOARD_CROSS_FILTERS": True,   # 仪表板图表联动
}
FEATURE_FLAGS = DEFAULT_FEATURE_FLAGS

# 时区
DEFAULT_TIMEZONE = "Asia/Shanghai"
