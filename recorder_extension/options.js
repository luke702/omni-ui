const DEFAULTS = { apiBase: 'http://127.0.0.1:5001/api/v1', token: '' }

async function load() {
  const cfg = await chrome.storage.local.get(DEFAULTS)
  document.getElementById('apiBase').value = cfg.apiBase || DEFAULTS.apiBase
  document.getElementById('token').value = cfg.token || ''
}

async function save() {
  const apiBase = document.getElementById('apiBase').value.trim() || DEFAULTS.apiBase
  const token = document.getElementById('token').value.trim()
  await chrome.storage.local.set({ apiBase, token })
  alert('已保存')
}

async function clearToken() {
  await chrome.storage.local.set({ token: '' })
  document.getElementById('token').value = ''
  alert('已清空')
}

document.getElementById('save').addEventListener('click', save)
document.getElementById('clear').addEventListener('click', clearToken)
load()

