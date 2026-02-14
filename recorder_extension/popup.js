async function getConfig() {
  return await chrome.runtime.sendMessage({ type: 'getConfig' })
}

async function setApiBase(apiBase) {
  return await chrome.runtime.sendMessage({ type: 'setApiBase', apiBase })
}

function render(cfg) {
  document.getElementById('apiBase').value = cfg.apiBase || ''
  const hasToken = !!(cfg.token && cfg.token.length > 20)
  document.getElementById('tokenStatus').innerHTML = hasToken
    ? `<span class="ok">已同步</span>（长度 ${cfg.token.length}）`
    : `<span class="bad">未同步</span>（请先打开平台页面登录）`
}

document.getElementById('save').addEventListener('click', async () => {
  const apiBase = document.getElementById('apiBase').value.trim()
  await setApiBase(apiBase)
  const resp = await getConfig()
  if (resp.ok) render(resp.config)
})

document.getElementById('help').addEventListener('click', () => {
  chrome.runtime.openOptionsPage()
})

;(async () => {
  const resp = await getConfig()
  if (resp.ok) render(resp.config)
})()

