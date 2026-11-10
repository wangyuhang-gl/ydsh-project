# Streamlit 问答应用镜像
# 构建上下文为项目根目录，复用第3周 nl2sql.py 与 python/hive_client.py
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true

WORKDIR /app

# 使用清华源加速；sasl 在 Python 3.11 下编译失败，改用纯 Python 的 pure-sasl
COPY app/requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt \
    && pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple --no-deps thrift_sasl==0.4.3

COPY python/hive_client.py /app/hive_client.py
COPY python/nl2sql.py /app/nl2sql.py
COPY python/hive_schema.json /app/hive_schema.json
COPY app/streamlit_app.py /app/streamlit_app.py

EXPOSE 8501
CMD ["streamlit", "run", "streamlit_app.py"]
