import request from './request'

export function getExecutions(params) {
  return request.get('/executions', { params })
}

export function getExecution(id) {
  return request.get(`/executions/${id}`)
}

export function getExecutionLogs(id, params) {
  return request.get(`/executions/${id}/logs`, { params })
}
