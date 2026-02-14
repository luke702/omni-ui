# Playwright浏览器中文乱码解决方案

## 问题描述
在AI自动化测试平台中，使用Playwright执行UI测试时，浏览器内部显示中文出现乱码问题。

## 解决方案

### 1. 系统级别配置

#### Dockerfile优化
```dockerfile
# 安装更多中文字体
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-noto-cjk \
    fonts-wqy-zenhei \
    fonts-wqy-microhei \
    fonts-arphic-ukai \
    fonts-arphic-uming \
    language-pack-zh-hans \
    language-pack-zh-hant

# 设置中文环境变量
ENV LANG=zh_CN.UTF-8
ENV LC_ALL=zh_CN.UTF-8
ENV LANGUAGE=zh_CN:zh
```

### 2. Playwright浏览器配置

#### 浏览器上下文参数优化
在 `playwright_font_config.py` 中定义了完整的中文显示配置：

```python
def get_browser_context_args():
    return {
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai",
        "extra_http_headers": {
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7",
            "Accept-Charset": "utf-8;q=0.9,*;q=0.8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
        "permissions": ["clipboard-read", "clipboard-write"],
        "color_scheme": "light"
    }
```

#### 字体首选项配置
```python
def get_chinese_font_preferences():
    return {
        "webkit.webprefs.fonts.standard": "Microsoft YaHei,SimHei,PingFang SC,Hiragino Sans GB,Noto Sans CJK SC,sans-serif",
        "webkit.webprefs.fonts.fixed": "Consolas,Monaco,Microsoft YaHei Mono,Noto Sans Mono CJK SC,monospace",
        "webkit.webprefs.fonts.serif": "SimSun,宋体,Microsoft YaHei,PingFang SC,Noto Serif CJK SC,serif",
        "webkit.webprefs.fonts.sans-serif": "Microsoft YaHei,SimHei,PingFang SC,Hiragino Sans GB,Noto Sans CJK SC,sans-serif"
    }
```

### 3. 应用代码修改

#### executor.py 修改
在执行测试用例前设置中文环境：
```python
# 设置中文环境
setup_chinese_environment()

# 使用优化的浏览器上下文参数
context_args = get_browser_context_args()
```

### 4. Docker Compose 配置

确保所有服务都有正确的中文环境变量：
```yaml
environment:
  LANG: zh_CN.UTF-8
  LC_ALL: zh_CN.UTF-8
  LANGUAGE: zh_CN:zh
  TZ: Asia/Shanghai
```

### 5. 测试验证

使用提供的测试脚本验证中文显示效果：
```bash
python test_chinese_display.py
```

该脚本会：
- 启动带中文配置的浏览器
- 加载包含各种中文内容的测试页面
- 生成截图用于验证
- 提供交互式测试环境

## 实施步骤

1. **更新Dockerfile** - 添加中文字体和环境变量
2. **更新docker-compose.yml** - 配置服务环境变量  
3. **部署字体配置文件** - `playwright_font_config.py`
4. **更新executor.py** - 应用新的字体配置
5. **重建镜像并重启服务**：
   ```bash
   docker-compose down
   docker-compose build --no-cache
   docker-compose up -d
   ```

## 验证方法

1. **功能测试** - 执行测试用例观察控制台和生成报告的中文显示
2. **可视化测试** - 使用 `test_chinese_display.py` 脚本验证UI效果
3. **日志检查** - 确认环境变量和配置正确加载

## 预期效果

完成上述配置后，应该能够正常显示：
- 测试执行过程中UI页面的中文内容
- 测试报告中的中文结果
- 错误信息中的中文提示
- 录制扩展插件中的中文界面

这个综合性解决方案通过多层配置确保了中文在Playwright浏览器中正确渲染和显示。