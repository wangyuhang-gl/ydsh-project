# Superset 定制镜像：官方镜像不含 Hive 驱动，需补装 pyhive 及 SASL 依赖
FROM apache/superset:4.0.0

USER root

# Hive 驱动：sasl 在 Python 3.11+ 编译失败，改用纯 Python 的 pure-sasl
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple \
        pyhive==0.7.0 \
        thrift==0.16.0 \
        pure-sasl==0.6.2 \
        clickhouse-connect==0.7.19 \
    && pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple --no-deps thrift_sasl==0.4.3

USER superset
WORKDIR /app
