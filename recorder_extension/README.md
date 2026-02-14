# 脚本录制（方案A：浏览器扩展）使用说明

目标：**记录用户在真实页面中的操作**（点击/输入/跳转），上报到平台并转换为可复刻执行的测试步骤。

## 1. 安装扩展（开发模式）

以 Chrome/Edge 为例：

1. 打开扩展管理页
   - Chrome: `chrome://extensions/`
   - Edge: `edge://extensions/`
2. 打开「开发者模式」
3. 点击「加载已解压的扩展程序」
4. 选择本仓库目录：`e:\ClaudeProject\recorder_extension`

## 2. 配置 API Base

点击扩展图标 → 在弹窗里确认 `API Base`，默认：

- `http://127.0.0.1:5001/api/v1`

如你的后端端口不同，请改成实际地址。

## 3. 同步 Token（必须登录平台）

1. 打开平台前端 `http://localhost:5173` 并登录
2. 扩展会在该页面自动读取 `localStorage.token` 并同步到扩展
3. 扩展弹窗会显示「Token 状态：已同步」

若无法自动同步，可打开扩展 Options 手工粘贴 token。

## 4. 开始录制

1. 平台进入：项目 → 用例列表 → 点击「脚本录制（扩展）」
2. 点击「打开并开始录制」按钮，会打开目标系统 URL，并带上参数：
   - `__recorder_session=<uuid>`
3. 扩展在检测到该参数后开始监听并上报动作：
   - click → `{action:'click', selector:'...'}`
   - input(非 password) → 去抖后 `{action:'fill', selector:'...', value:'...'}`
   - navigation → `{action:'navigate', value: location.href}`
4. 回到平台「脚本录制（扩展）」页，可实时看到步骤累积

## 5. 生成测试用例（可复刻执行）

录制完成后：

1. 点击「停止录制」
2. 点击「生成测试用例」
3. 后端会在转换时自动为 click/fill 插入 `wait_for_selector`，提高稳定性

## 密码录制说明（保证登录可复刻执行）

- 对于 `type=password` 的输入框，扩展**不会保存明文密码**，而是写入占位符：`__PASSWORD__`
- 执行时后端会把 `__PASSWORD__` 替换为项目配置中的加密密码（解密后填充）
- 因此要复刻登录，项目需在平台中配置好密码（项目设置里填写密码即可）

## 稳定性建议（保证可用的关键）

- **强烈建议被测系统提供稳定定位属性**，例如 `data-testid` / `data-test`
- 避免依赖动态 class / nth-of-type 的长路径（易漂）

