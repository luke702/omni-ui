/**
 * Statistics API service
 */
import request from './request'

/**
 * Get global statistics for the organization
 */
export function getStatistics() {
  return request.get('/statistics')
}

/**
 * Get statistics for a specific project
 * @param {string} projectId - Project ID
 */
export function getProjectStatistics(projectId) {
  return request.get(`/statistics/project/${projectId}`)
}

export default {
  getStatistics,
  getProjectStatistics
}
