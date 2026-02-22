# 项目日志使用说明

## 已添加日志的核心模块

### 1. 认证模块 (app/api/auth.py)

**登录流程日志：**
- INFO: 收到登录请求、登录成功
- WARNING: 缺少参数、邮箱密码错误、用户已禁用

```log
[2024-01-15 10:30:45] INFO in auth: [登录] 收到登录请求: email=user@example.com
[2024-01-15 10:30:45] INFO in auth: [登录] 登录成功: user_id=xxx, email=user@example.com, org_id=yyy
```

---

### 2. Web用例执行 (app/api/testcases.py, app/api/executions.py)

**传统执行流程：**
- INFO: 收到执行请求、执行已启动
- DEBUG: 用例详情（名称、步骤数）
- ERROR: 参数错误、用例不存在、启动失败

**AI执行流程：**
- INFO: 收到执行请求、执行已启动
- DEBUG: 用例详情、提示词配置状态
- ERROR: 启动失败

```log
[2024-01-15 10:31:00] INFO in testcases: [Web传统执行] 收到执行请求: case_id=xxx, org_id=yyy
[2024-01-15 10:31:00] DEBUG in testcases: [Web传统执行] 用例详情: name=登录测试, steps=5
[2024-01-15 10:31:01] INFO in testcases: [Web传统执行] 已启动: execution_id=zzz, testcase=登录测试
```

---

### 3. Qt用例执行 (app/api/qt_testcases.py)

**Qt传统/AI执行：**
- INFO: 收到执行请求、执行记录已创建
- DEBUG: 用例详情、fast_mode、step_delay参数
- ERROR: 用例不存在或无权限

```log
[2024-01-15 10:32:00] INFO in qt_testcases: [Qt AI执行] 收到执行请求: case_id=xxx, org_id=yyy
[2024-01-15 10:32:00] DEBUG in qt_testcases: [Qt AI执行] 用例详情: name=窗口操作, steps=8, fast_mode=True, step_delay=1.0, prompt=True
[2024-01-15 10:32:01] INFO in qt_testcases: [Qt AI执行] 执行记录已创建: execution_id=zzz, testcase=窗口操作
```

---

### 4. 分类管理 (app/api/categories.py) - 新增

**分类CRUD操作：**
- INFO: 查询分类列表、创建分类、分类已创建
- DEBUG: 查询结果、父分类详情
- WARNING: 分类名称为空、父分类ID无效
- ERROR: 父分类不存在

```log
[2024-01-15 10:33:00] INFO in categories: [分类管理] 查询分类列表: org_id=xxx, parent_id=None, include_inactive=False
[2024-01-15 10:33:00] DEBUG in categories: [分类管理] 查询结果: org_id=xxx, count=15
[2024-01-15 10:33:10] INFO in categories: [分类管理] 创建分类: org_id=xxx, name=登录用例, parent_id=yyy
[2024-01-15 10:33:10] INFO in categories: [分类管理] 分类已创建: category_id=zzz, name=登录用例, level=1
```

---

### 5. LLM配置管理 (app/api/llm_configs.py) - 新增

**LLM配置操作：**
- INFO: 创建LLM配置
- DEBUG: 使用模板、API密钥数量
- WARNING: provider_id为空

```log
[2024-01-15 10:34:00] INFO in llm_configs: [LLM配置] 创建LLM配置: org_id=xxx, provider_id=deepseek
[2024-01-15 10:34:00] DEBUG in llm_configs: [LLM配置] 使用模板: provider_id=deepseek, has_template=True
[2024-01-15 10:34:00] DEBUG in llm_configs: [LLM配置] API密钥数量: org_id=xxx, key_count=2
```

---

### 6. 统计数据 (app/api/statistics.py) - 新增

**统计查询：**
- INFO: 查询组织统计数据、汇总数据
- DEBUG: Web统计、Qt统计

```log
[2024-01-15 10:35:00] INFO in statistics: [统计] 查询组织统计数据: org_id=xxx
[2024-01-15 10:35:00] DEBUG in statistics: [统计] Web统计: cases=25, executions=150, passed=140, failed=10
[2024-01-15 10:35:00] DEBUG in statistics: [统计] Qt统计: cases=18, executions=80, passed=75, failed=5
[2024-01-15 10:35:00] INFO in statistics: [统计] 汇总: total_cases=43, total_executions=230, success_rate=93.48%
```

---

### 7. 步骤映射器 (app/services/step_mapper.py) - 新增

**规则执行步骤：**
- INFO: AI操作指令
- DEBUG: 规则执行步骤、导航、点击、填充、获取文本、等待元素、断言、截图、自动登录、等待
- WARNING: 密码解密失败

```log
[2024-01-15 10:36:00] DEBUG in step_mapper: [步骤映射] 规则执行步骤: execution_id=xxx, step=1, action=navigate, selector=None
[2024-01-15 10:36:00] DEBUG in step_mapper: [步骤映射] 导航: url=https://example.com/login
[2024-01-15 10:36:01] DEBUG in step_mapper: [步骤映射] 规则执行步骤: execution_id=xxx, step=2, action=fill, selector=#username
[2024-01-15 10:36:01] DEBUG in step_mapper: [步骤映射] 填充: selector=#username, value_len=8
[2024-01-15 10:36:02] DEBUG in step_mapper: [步骤映射] 规则执行步骤: execution_id=xxx, step=3, action=click, selector=#submit
[2024-01-15 10:36:02] DEBUG in step_mapper: [步骤映射] 点击: selector=#submit
[2024-01-15 10:36:03] DEBUG in step_mapper: [步骤映射] 断言文本: selector=.success, scope=nearby
[2024-01-15 10:36:04] DEBUG in step_mapper: [步骤映射] 截图: step=5
[2024-01-15 10:36:04] DEBUG in step_mapper: [步骤映射] 截图已保存: url=/static/executions/xxx/5.png
```

---

### 4. 批量执行 (app/api/batch_runs.py)

**批量执行创建：**
- INFO: 创建批量执行、批量执行记录已创建
- DEBUG: 项目信息
- WARNING: 无效的project_id
- ERROR: 项目不存在或无权限

```log
[2024-01-15 10:33:00] INFO in batch_runs: [Web批量执行] 创建批量执行: project_id=xxx, strategy=stop, mode=ai, org_id=yyy
[2024-01-15 10:33:00] DEBUG in batch_runs: [Web批量执行] 项目信息: name=电商测试项目
[2024-01-15 10:33:01] INFO in batch_runs: [Web批量执行] 批量执行记录已创建: batch_id=zzz, project=电商测试项目
```

---

### 5. 执行启动器 (app/services/executor/runner.py)

**执行启动流程：**
- INFO: testcase信息、执行记录已创建、后台线程已启动、浏览器已启动、用例执行完成
- DEBUG: 用例信息、启动浏览器、浏览器已关闭
- ERROR: 用例不存在或无权限、执行异常、更新失败状态时出错
- WARNING: 执行状态已更新为失败

```log
[2024-01-15 10:34:00] INFO in runner: [执行启动] testcase_id=xxx, org_id=yyy, mode=traditional
[2024-01-15 10:34:00] DEBUG in runner: [执行启动] 用例信息: name=登录测试, steps=5, project_id=zzz
[2024-01-15 10:34:01] INFO in runner: [执行启动] 执行记录已创建: execution_id=aaa
[2024-01-15 10:34:01] INFO in runner: [执行启动] 后台线程已启动: execution_id=aaa
[2024-01-15 10:34:02] DEBUG in runner: [执行线程] 启动浏览器: execution_id=aaa
[2024-01-15 10:34:03] INFO in runner: [执行线程] 浏览器已启动(headless=True): execution_id=aaa
[2024-01-15 10:34:15] INFO in runner: [执行线程] 用例执行完成: execution_id=aaa
[2024-01-15 10:34:15] DEBUG in runner: [执行线程] 浏览器已关闭: execution_id=aaa
```

---

### 6. Celery任务 (app/tasks/execution.py)

**Celery异步执行：**
- INFO: 开始执行用例、用例执行完成
- DEBUG: Playwright浏览器已就绪
- ERROR: Playwright浏览器不可用、用例执行异常
- WARNING: 执行记录已更新为失败状态

```log
[2024-01-15 10:35:00] INFO in execution: [Celery任务] 开始执行用例: execution_id=xxx
[2024-01-15 10:35:01] DEBUG in execution: [Celery任务] Playwright浏览器已就绪: execution_id=xxx
[2024-01-15 10:35:20] INFO in execution: [Celery任务] 用例执行完成: execution_id=xxx
```

---

### 7. 应用启动 (app/__init__.py)

**应用初始化日志：**
```log
[2024-01-15 10:00:00] INFO in logging_config: 日志系统已初始化，日志目录: E:\ClaudeProject\logs
[2024-01-15 10:00:00] INFO in logging_config: 日志级别: INFO
[2024-01-15 10:00:01] INFO in __init__: ============================================================
[2024-01-15 10:00:01] INFO in __init__: 应用启动: config=DevelopmentConfig, env=development
[2024-01-15 10:00:01] INFO in __init__: 数据库: localhost:5432/ai_test_platform
[2024-01-15 10:00:01] INFO in __init__: Redis: redis://localhost:6379/0
[2024-01-15 10:00:01] INFO in __init__: ============================================================
```

---

## 日志查询技巧

### 1. 按功能模块查询

```bash
# Web执行相关
grep "Web执行" logs/app.log
grep "Web传统执行" logs/app.log
grep "Web AI执行" logs/app.log
grep "Web批量执行" logs/app.log

# Qt执行相关
grep "Qt执行" logs/app.log
grep "Qt传统执行" logs/app.log
grep "Qt AI执行" logs/app.log

# 认证相关
grep "登录" logs/app.log

# 执行流程
grep "执行启动\|执行线程" logs/app.log

# Celery任务
grep "Celery任务" logs/app.log
```

### 2. 按执行ID追踪

```bash
# 追踪特定执行的完整流程
grep "execution_id=your-execution-id" logs/app.log

# 查看特定用例的执行历史
grep "case_id=your-case-id" logs/app.log
```

### 3. 按日志级别查询

```bash
# 只看错误
grep "ERROR" logs/app.log
tail -f logs/error.log

# 只看警告
grep "WARNING" logs/app.log

# 调试信息
grep "DEBUG" logs/app.log
```

### 4. 实时监控

```bash
# 实时查看所有日志
tail -f logs/app.log

# 实时查看错误日志
tail -f logs/error.log

# 实时查看Celery日志
tail -f logs/celery.log

# 过滤特定关键词
tail -f logs/app.log | grep "执行"
```

### 5. 按时间段查询

```bash
# 查看今天的日志
grep "2024-01-15" logs/app.log

# 查看特定时间段
grep "2024-01-15 10:3" logs/app.log

# 查看历史日志
cat logs/app.log.2024-01-14
```

---

## 日志级别说明

| 级别 | 使用场景 | 示例 |
|------|---------|------|
| **INFO** | 关键操作的入口和完成 | 收到执行请求、执行已启动、登录成功 |
| **DEBUG** | 详细的调试信息 | 用例详情、配置参数、浏览器状态 |
| **WARNING** | 需要关注但不影响功能 | 参数缺失、权限问题、用户已禁用 |
| **ERROR** | 操作失败和异常 | 执行失败、数据库错误、启动失败 |

---

## 日志配置

日志配置文件：`backend/app/utils/logging_config.py`

修改日志级别：在 `.env` 文件中设置
```bash
LOG_LEVEL=DEBUG  # DEBUG/INFO/WARNING/ERROR/CRITICAL
```

日志文件位置：`logs/`
- `app.log` - 应用日志
- `error.log` - 错误日志
- `celery.log` - Celery Worker日志
- `celery_error.log` - Celery错误日志
