import request from './request'

export function downloadExtension() {
  return request.get('/recording/extension/download', { responseType: 'blob' })
}

export function createRecordingSession(projectId) {
  return request.post('/recording/sessions', { project_id: projectId })
}

export function getRecordingSession(sessionId) {
  return request.get(`/recording/sessions/${sessionId}`)
}

export function stopRecordingSession(sessionId) {
  return request.post(`/recording/sessions/${sessionId}/stop`)
}

export function convertRecordingToTestCase(sessionId, name) {
  return request.post(`/recording/sessions/${sessionId}/convert`, { name })
}

