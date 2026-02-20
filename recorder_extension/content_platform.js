// Runs on the OmniUI Recorder Platform web app domain. Reads token from localStorage and stores it in extension storage.
;(async function () {
  try {
    const token = window.localStorage.getItem('token') || ''
    if (token) {
      chrome.runtime.sendMessage({ type: 'setToken', token })
    }
  } catch (e) {
    // ignore
  }
})()

