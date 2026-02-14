const DEFAULTS = {
  apiBase: 'http://127.0.0.1:5001/api/v1',
  token: '',
}

async function getConfig() {
  const cfg = await chrome.storage.local.get(DEFAULTS)
  return { ...DEFAULTS, ...cfg }
}

async function setConfig(patch) {
  await chrome.storage.local.set(patch)
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  ;(async () => {
    try {
      if (msg?.type === 'setToken') {
        await setConfig({ token: msg.token || '' })
        sendResponse({ ok: true })
        return
      }
      if (msg?.type === 'getConfig') {
        sendResponse({ ok: true, config: await getConfig() })
        return
      }
      if (msg?.type === 'setApiBase') {
        await setConfig({ apiBase: msg.apiBase || DEFAULTS.apiBase })
        sendResponse({ ok: true })
        return
      }
      if (msg?.type === 'postStep') {
        const { apiBase, token } = await getConfig()
        const sessionId = msg.sessionId || ''
        const step = msg.step || null
        if (!apiBase) {
          sendResponse({ ok: false, error: 'apiBase missing' })
          return
        }
        if (!token) {
          sendResponse({ ok: false, error: 'token missing (open platform page to sync token)' })
          return
        }
        if (!sessionId || !step) {
          sendResponse({ ok: false, error: 'sessionId/step missing' })
          return
        }
        const url = `${String(apiBase).replace(/\/$/, '')}/recording/sessions/${sessionId}/steps`
        const r = await fetch(url, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`,
          },
          body: JSON.stringify(step),
        })
        if (!r.ok) {
          const text = await r.text().catch(() => '')
          sendResponse({ ok: false, error: `step post failed: ${r.status} ${text}` })
          return
        }
        sendResponse({ ok: true })
        return
      }
      sendResponse({ ok: false, error: 'unknown message' })
    } catch (e) {
      sendResponse({ ok: false, error: String(e?.message || e) })
    }
  })()
  return true
})

// 强制注入：当页面 URL 带 __recorder_session 时，确保 recorder 脚本被注入
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  try {
    const url = changeInfo.url || tab?.url || ''
    if (!url || !url.includes('__recorder_session=')) return
    chrome.scripting.executeScript({
      target: { tabId },
      files: ['content_recorder.js'],
    }).catch(() => {})
  } catch {
    // ignore
  }
})

