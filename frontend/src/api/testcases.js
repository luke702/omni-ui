import request from './request'

export function getTestCases(params) {
  return request.get('/testcases', { params })
}

export function getTestCase(id) {
  return request.get(`/testcases/${id}`)
}

export function createTestCase(data) {
  return request.post('/testcases', data)
}

export function updateTestCase(id, data) {
  return request.put(`/testcases/${id}`, data)
}

export function deleteTestCase(id) {
  return request.delete(`/testcases/${id}`)
}

export function executeTestCase(id) {
  return request.post(`/testcases/${id}/execute`)
}

export function executeTestCaseAI(id) {
  return request.post(`/testcases/${id}/execute-ai`)
}
