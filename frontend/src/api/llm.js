/**
 * LLM Configuration API service
 */
import request from './request'

/**
 * Get all LLM configurations
 */
export function getLLMConfigs() {
  return request.get('/llm-configs')
}

/**
 * Get default LLM configuration
 */
export function getDefaultLLMConfig() {
  return request.get('/llm-configs/default')
}

/**
 * Get a specific LLM configuration
 * @param {string} configId - Configuration ID
 */
export function getLLMConfig(configId) {
  return request.get(`/llm-configs/${configId}`)
}

/**
 * Create a new LLM configuration
 * @param {Object} data - Configuration data
 */
export function createLLMConfig(data) {
  return request.post('/llm-configs', data)
}

/**
 * Update an LLM configuration
 * @param {string} configId - Configuration ID
 * @param {Object} data - Configuration data to update
 */
export function updateLLMConfig(configId, data) {
  return request.put(`/llm-configs/${configId}`, data)
}

/**
 * Delete an LLM configuration
 * @param {string} configId - Configuration ID
 */
export function deleteLLMConfig(configId) {
  return request.delete(`/llm-configs/${configId}`)
}

/**
 * Get all prompt configurations
 */
export function getPromptConfigs() {
  return request.get('/llm-configs/prompts')
}

/**
 * Create a new prompt configuration
 * @param {Object} data - Prompt data
 */
export function createPromptConfig(data) {
  return request.post('/llm-configs/prompts', data)
}

/**
 * Update a prompt configuration
 * @param {string} promptId - Prompt ID
 * @param {Object} data - Prompt data to update
 */
export function updatePromptConfig(promptId, data) {
  return request.put(`/llm-configs/prompts/${promptId}`, data)
}

/**
 * Delete a prompt configuration
 * @param {string} promptId - Prompt ID
 */
export function deletePromptConfig(promptId) {
  return request.delete(`/llm-configs/prompts/${promptId}`)
}

export default {
  getLLMConfigs,
  getDefaultLLMConfig,
  getLLMConfig,
  createLLMConfig,
  updateLLMConfig,
  deleteLLMConfig,
  getPromptConfigs,
  createPromptConfig,
  updatePromptConfig,
  deletePromptConfig
}
