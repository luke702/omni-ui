// Records user actions on real pages when __recorder_session is present in URL.

// 防止重复注入导致多次监听
if (globalThis.__aiTestRecorderInstalled) {
  // already installed
} else {
  globalThis.__aiTestRecorderInstalled = true
}

function getSessionId() {
  try {
    const u = new URL(window.location.href)
    return u.searchParams.get('__recorder_session') || ''
  } catch {
    return ''
  }
}

function cssEscape(s) {
  try {
    return CSS.escape(s)
  } catch {
    // 兜底：把非字母数字/下划线/连字符都用反斜杠转义，生成可用的 CSS selector
    return String(s).replace(/[^\w-]/g, (c) => '\\' + c)
  }
}

function buildSelector(el) {
  if (!el || el.nodeType !== 1) return ''

  const testid = el.getAttribute('data-testid') || el.getAttribute('data-test')
  if (testid) return `[data-testid="${testid}"], [data-test="${testid}"]`

  const id = el.getAttribute('id')
  if (id && !/^\d/.test(id)) return `#${cssEscape(id)}`

  const tag = (el.tagName || '').toLowerCase()
  const name = el.getAttribute('name')
  if (name) return `${tag}[name="${cssEscape(name)}"]`

  const aria = el.getAttribute('aria-label')
  if (aria && aria.length <= 60) return `${tag}[aria-label="${cssEscape(aria)}"]`

  const placeholder = el.getAttribute('placeholder')
  if (placeholder && (tag === 'input' || tag === 'textarea')) return `${tag}[placeholder="${cssEscape(placeholder)}"]`

  if (tag === 'button' || tag === 'a') {
    const text = (el.textContent || '').trim().replace(/\s+/g, ' ')
    if (text && text.length <= 40) return `${tag}:has-text("${text.replace(/"/g, '\\"')}")`
  }

  // fallback: unique css path with nth-of-type
  const parts = []
  let n = el
  while (n && n.nodeType === 1 && parts.length < 6) {
    const t = n.tagName.toLowerCase()
    const cls = (n.className && typeof n.className === 'string')
      ? n.className.trim().split(/\s+/).filter(c => c && !/^el-|^vue-/.test(c)).slice(0, 2)
      : []
    let part = t
    if (cls.length) part += '.' + cls.map(cssEscape).join('.')
    // nth-of-type
    let nth = 1
    let p = n
    while ((p = p.previousElementSibling)) {
      if (p.tagName === n.tagName) nth += 1
    }
    part += `:nth-of-type(${nth})`
    parts.unshift(part)
    const candidate = parts.join(' > ')
    try {
      if (document.querySelectorAll(candidate).length === 1) return candidate
    } catch {}
    n = n.parentElement
  }
  return parts.join(' > ')
}

async function getConfig() {
  const resp = await chrome.runtime.sendMessage({ type: 'getConfig' })
  if (!resp?.ok) throw new Error(resp?.error || 'config error')
  return resp.config
}

function stepPayload(action, selector, value, assertion, ai_assertion) {
  return {
    action,
    selector: selector ?? null,
    value: value ?? null,
    assertion: assertion ?? null,
    ai_assertion: ai_assertion ?? null,
    timestamp: Date.now()
  }
}

async function postStep(sessionId, step) {
  // 重要：不要在 content script 里直接 fetch（会遇到 CORS/混合内容限制）
  // 由 background/service worker 代发请求，保证可用。
  const resp = await chrome.runtime.sendMessage({ type: 'postStep', sessionId, step })
  if (!resp?.ok) throw new Error(resp?.error || 'postStep failed')
}

function toast(msg) {
  try {
    // minimal toast overlay
    let el = document.getElementById('__recorder_toast')
    if (!el) {
      el = document.createElement('div')
      el.id = '__recorder_toast'
      el.style.cssText = 'position:fixed;z-index:2147483647;right:12px;bottom:12px;max-width:60vw;padding:10px 12px;background:#111;color:#fff;border-radius:8px;font-size:12px;opacity:.92;'
      const parent = document.documentElement || document.body || document.head
      if (parent) parent.appendChild(el)
    }
    el.textContent = msg
    clearTimeout(window.__recorderToastTimer)
    window.__recorderToastTimer = setTimeout(() => { el.remove() }, 1800)
  } catch {}
}

;(function main() {
  const sessionId = getSessionId()
  if (!sessionId) return

  // 立即提示：确认脚本确实注入成功
  toast('Recorder loaded')

  let lastFillTimer = null
  let lastFillSel = ''
  let lastFillValue = ''
  // 同一元素短时间内的重复 click 只录一条（防抖，避免双击/冒泡导致重复步骤）
  const CLICK_DEBOUNCE_MS = 500
  let lastClickSelector = ''
  let lastClickTime = 0

  // Record initial navigate（带 timestamp，供后端计算步骤间隔）
  postStep(sessionId, stepPayload('navigate', null, window.location.href, null, null))
    .then(() => toast('录制已开始（扩展）'))
    .catch((e) => toast('录制启动失败：' + String(e.message || e)))

  // Patch history for navigation recording
  const _pushState = history.pushState
  history.pushState = function (...args) {
    _pushState.apply(this, args)
    postStep(sessionId, stepPayload('navigate', null, window.location.href, null, null)).catch(() => {})
  }
  const _replaceState = history.replaceState
  history.replaceState = function (...args) {
    _replaceState.apply(this, args)
    postStep(sessionId, stepPayload('navigate', null, window.location.href, null, null)).catch(() => {})
  }
  window.addEventListener('popstate', () => {
    postStep(sessionId, stepPayload('navigate', null, window.location.href, null, null)).catch(() => {})
  })

  document.addEventListener('click', (e) => {
    const t = e.target && e.target.closest ? e.target.closest('*') : e.target
    const sel = buildSelector(t)
    if (!sel) return
    const now = Date.now()
    if (sel === lastClickSelector && now - lastClickTime < CLICK_DEBOUNCE_MS) return
    lastClickSelector = sel
    lastClickTime = now
    postStep(sessionId, stepPayload('click', sel, null, null, null))
      .catch((err) => toast('录制 click 失败：' + String(err.message || err)))
  }, true)

  document.addEventListener('input', (e) => {
    const t = e.target
    if (!t) return
    const tag = (t.tagName || '').toLowerCase()
    if (tag !== 'input' && tag !== 'textarea') return
    const type = (t.getAttribute('type') || '').toLowerCase()
    const isPassword = type === 'password'
    const sel = buildSelector(t)
    if (!sel) return
    // 密码不记录明文：写入占位符，执行时由后端用项目配置解密填充
    const v = isPassword ? '__PASSWORD__' : (t.value ?? '')
    lastFillSel = sel
    lastFillValue = v
    if (lastFillTimer) clearTimeout(lastFillTimer)
    lastFillTimer = setTimeout(() => {
      postStep(sessionId, stepPayload('fill', lastFillSel, lastFillValue, null, null))
        .catch((err) => toast('录制 fill 失败：' + String(err.message || err)))
    }, 500)
  }, true)
})()

