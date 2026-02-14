FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
    libgbm1 libasound2 libpango-1.0-0 libcairo2 unzip fonts-noto-cjk \
    fonts-wqy-zenhei fonts-wqy-microhei fonts-arphic-ukai fonts-arphic-uming \
    locales \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium
# 跳过依赖安装，使用已安装的基础依赖
# RUN playwright install-deps chromium

COPY . .
# 复制扩展插件包
COPY recorder_extension.zip /tmp/recorder_extension.zip
RUN mkdir -p /recorder_extension && \
    cd /recorder_extension && \
    unzip /tmp/recorder_extension.zip && \
    rm /tmp/recorder_extension.zip
ENV PYTHONUNBUFFERED=1
ENV LANG=zh_CN.UTF-8
ENV LC_ALL=zh_CN.UTF-8
ENV LANGUAGE=zh_CN:zh

# 配置locale
RUN locale-gen zh_CN.UTF-8 && \
    update-locale LANG=zh_CN.UTF-8

RUN mkdir -p static/executions
EXPOSE 5000
# 默认使用单 worker；可通过环境变量自行调整。
CMD ["sh", "-c", "gunicorn -w ${GUNICORN_WORKERS:-1} --bind 0.0.0.0:5000 wsgi:app"]
