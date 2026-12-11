# Flask 数据接口镜像
# 构建上下文为项目根目录，便于复用 python/hive_client.py
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 使用清华源加速；sasl 在 Python 3.11 下编译失败，改用纯 Python 的 pure-sasl
COPY api/requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt \
    && pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple --no-deps thrift_sasl==0.4.3

COPY python/hive_client.py /app/hive_client.py
COPY api/app.py /app/app.py
COPY api/seed_heatmap.json /app/seed_heatmap.json

EXPOSE 5000
CMD ["gunicorn", "-w", "1", "--threads", "4", "-b", "0.0.0.0:5000", "--timeout", "180", "app:app"]
