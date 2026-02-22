import request from './request'

/** Qt 项目 */
export function getQtProjects() {
  return request.get('/qt/projects')
}

export function getQtProject(id) {
  return request.get(`/qt/projects/${id}`)
}

export function createQtProject(data) {
  return request.post('/qt/projects', data)
}

export function updateQtProject(id, data) {
  return request.put(`/qt/projects/${id}`, data)
}

export function deleteQtProject(id) {
  return request.delete(`/qt/projects/${id}`)
}

/** Qt 用例 */
export function getQtTestCases(params) {
  return request.get('/qt/testcases', { params })
}

export function getQtTestCase(id) {
  return request.get(`/qt/testcases/${id}`)
}

export function createQtTestCase(data) {
  return request.post('/qt/testcases', data)
}

export function updateQtTestCase(id, data) {
  return request.put(`/qt/testcases/${id}`, data)
}

export function deleteQtTestCase(id, confirm = false) {
  const url = confirm ? `/qt/testcases/${id}?confirm=true` : `/qt/testcases/${id}`
  return request.delete(url)
}

export function executeQtTestCase(id, fastMode = false, stepDelay = 1) {
  return request.post(`/qt/testcases/${id}/execute`, { fast_mode: fastMode, step_delay: stepDelay })
}

export function executeQtTestCaseAI(id, fastMode = false, stepDelay = 1) {
  return request.post(`/qt/testcases/${id}/execute-ai`, { fast_mode: fastMode, step_delay: stepDelay })
}

/** Qt 录制 */
export function createQtRecordingSession(qt_project_id) {
  return request.post('/qt/recording/sessions', { qt_project_id })
}

export function getQtRecordingSession(sessionId) {
  return request.get(`/qt/recording/sessions/${sessionId}`)
}

export function putQtRecordingSteps(sessionId, steps) {
  return request.put(`/qt/recording/sessions/${sessionId}/steps`, { steps })
}

export function stopQtRecording(sessionId) {
  return request.post(`/qt/recording/sessions/${sessionId}/stop`)
}

/** 启动 Win32 录制器（pywinauto_recorder，不加载 UIA）。后端与录制端同机时由后端启动，否则返回命令行供本机执行。 */
export function startWin32Recorder(sessionId, payload) {
  return request.post(`/qt/recording/sessions/${sessionId}/start-win32-recorder`, payload)
}

export function convertQtRecording(sessionId, name) {
  return request.post(`/qt/recording/sessions/${sessionId}/convert`, { name })
}

/** Qt Runner：执行用例时自动启动 Runner（已运行则跳过） */
export function ensureQtRunner() {
  return request.post('/qt/runners/ensure')
}

/** Qt 执行 */
export function getQtExecutions(params) {
  return request.get('/qt/executions', { params })
}

export function getQtExecution(id) {
  return request.get(`/qt/executions/${id}`)
}

export function getQtExecutionLogs(id) {
  return request.get(`/qt/executions/${id}/logs`)
}

/** Qt批量执行 */
export function getQtBatchRuns(params) {
  return request.get('/qt/batch-runs', { params })
}

export function createQtBatchRun(data) {
  return request.post('/qt/batch-runs', data)
}

export function getQtBatchRun(id) {
  return request.get(`/qt/batch-runs/${id}`)
}

export function updateQtBatchRun(id, data) {
  return request.put(`/qt/batch-runs/${id}`, data)
}
