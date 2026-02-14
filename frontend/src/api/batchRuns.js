import request from './request'

export function getBatchRuns(params) {
  return request.get('/batch-runs', { params })
}

export function getBatchRun(id) {
  return request.get(`/batch-runs/${id}`)
}

export function createBatchRun(data) {
  return request.post('/batch-runs', data)
}

export function updateBatchRun(id, data) {
  return request.patch(`/batch-runs/${id}`, data)
}
