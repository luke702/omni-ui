/**
 * Import Tasks API service
 */
import request from './request'

/**
 * Get import tasks list
 * @param {number} limit - Max number of tasks to return
 */
export function getImportTasks(limit = 10) {
  return request.get('/import-tasks', { params: { limit } })
}

/**
 * Create an import task (upload Excel file)
 * @param {FormData} formData - Form data with file and options
 */
export function createImportTask(formData) {
  return request.post('/import-tasks', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

/**
 * Get import task details
 * @param {string} taskId - Task ID
 */
export function getImportTask(taskId) {
  return request.get(`/import-tasks/${taskId}`)
}

/**
 * Cancel an import task
 * @param {string} taskId - Task ID
 */
export function cancelImportTask(taskId) {
  return request.post(`/import-tasks/${taskId}/cancel`)
}

/**
 * Get template download URL
 */
export function getTemplateUrl() {
  // Return the API URL for template download
  const baseURL = request.defaults?.baseURL || '/api/v1'
  return `${baseURL}/import-tasks/template`
}

/**
 * Download template
 */
export async function downloadTemplate() {
  const url = getTemplateUrl()
  const response = await fetch(url, {
    headers: {
      'Authorization': `Bearer ${localStorage.getItem('token')}`
    }
  })
  
  if (!response.ok) {
    throw new Error('Download failed')
  }
  
  const blob = await response.blob()
  const downloadUrl = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = downloadUrl
  a.download = '测试用例导入模板.xlsx'
  document.body.appendChild(a)
  a.click()
  window.URL.revokeObjectURL(downloadUrl)
  document.body.removeChild(a)
}

/**
 * Get export URL for test cases
 * @param {string} projectId - Project ID (optional, exports all if not provided)
 */
export function getExportUrl(projectId = null) {
  const baseURL = request.defaults?.baseURL || '/api/v1'
  let url = `${baseURL}/import-tasks/export`
  if (projectId) {
    url += `?project_id=${projectId}`
  }
  return url
}

/**
 * Export test cases to Excel
 * @param {string} projectId - Project ID (optional, exports all if not provided)
 */
export async function exportTestCases(projectId = null) {
  const url = getExportUrl(projectId)
  const response = await fetch(url, {
    headers: {
      'Authorization': `Bearer ${localStorage.getItem('token')}`
    }
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.message || '导出失败')
  }
  
  const blob = await response.blob()
  
  // Get filename from Content-Disposition header or generate one
  const contentDisposition = response.headers.get('Content-Disposition')
  let filename = '测试用例导出.xlsx'
  if (contentDisposition) {
    const match = contentDisposition.match(/filename\*=UTF-8''(.+)/) || 
                  contentDisposition.match(/filename="?(.+?)"?$/)
    if (match) {
      filename = decodeURIComponent(match[1])
    }
  }
  
  const downloadUrl = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = downloadUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  window.URL.revokeObjectURL(downloadUrl)
  document.body.removeChild(a)
}

/**
 * Get export URL for Qt test cases
 * @param {string} projectId - Qt Project ID (optional)
 */
export function getQtExportUrl(projectId = null) {
  const baseURL = request.defaults?.baseURL || '/api/v1'
  let url = `${baseURL}/import-tasks/export-qt`
  if (projectId) {
    url += `?qt_project_id=${projectId}`
  }
  return url
}

/**
 * Export Qt test cases to Excel
 * @param {string} projectId - Qt Project ID (optional)
 */
export async function exportQtTestCases(projectId = null) {
  const url = getQtExportUrl(projectId)
  const response = await fetch(url, {
    headers: {
      'Authorization': `Bearer ${localStorage.getItem('token')}`
    }
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.message || '导出失败')
  }
  
  const blob = await response.blob()
  
  const contentDisposition = response.headers.get('Content-Disposition')
  let filename = 'Qt测试用例导出.xlsx'
  if (contentDisposition) {
    const match = contentDisposition.match(/filename\*=UTF-8''(.+)/) || 
                  contentDisposition.match(/filename="?(.+?)"?$/)
    if (match) {
      filename = decodeURIComponent(match[1])
    }
  }
  
  const downloadUrl = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = downloadUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  window.URL.revokeObjectURL(downloadUrl)
  document.body.removeChild(a)
}

export default {
  getImportTasks,
  createImportTask,
  getImportTask,
  cancelImportTask,
  getTemplateUrl,
  downloadTemplate,
  getExportUrl,
  exportTestCases,
  getQtExportUrl,
  exportQtTestCases
}
