import request from './request'

export function similarSteps(data) {
  return request.post('/vector/similar-steps', data)
}
