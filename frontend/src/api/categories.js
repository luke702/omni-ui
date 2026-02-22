/**
 * Categories API service
 */
import request from './request'

/**
 * Get all categories (flat list)
 * @param {Object} params - Query parameters
 * @param {string} params.parent_id - Filter by parent ID
 * @param {boolean} params.include_inactive - Include inactive categories
 */
export function getCategories(params = {}) {
  return request.get('/categories', { params })
}

/**
 * Get categories as tree structure
 * @param {boolean} includeInactive - Include inactive categories
 */
export function getCategoryTree(includeInactive = false) {
  return request.get('/categories/tree', { 
    params: { include_inactive: includeInactive } 
  })
}

/**
 * Get a single category
 * @param {string} categoryId - Category ID
 */
export function getCategory(categoryId) {
  return request.get(`/categories/${categoryId}`)
}

/**
 * Create a new category
 * @param {Object} data - Category data
 * @param {string} data.name - Category name
 * @param {string} data.description - Category description
 * @param {string} data.parent_id - Parent category ID
 * @param {number} data.sort_order - Sort order
 */
export function createCategory(data) {
  return request.post('/categories', data)
}

/**
 * Update a category
 * @param {string} categoryId - Category ID
 * @param {Object} data - Category data to update
 */
export function updateCategory(categoryId, data) {
  return request.put(`/categories/${categoryId}`, data)
}

/**
 * Delete a category
 * @param {string} categoryId - Category ID
 */
export function deleteCategory(categoryId) {
  return request.delete(`/categories/${categoryId}`)
}

/**
 * Get test cases in a category
 * @param {string} categoryId - Category ID
 * @param {boolean} includeChildren - Include child categories
 */
export function getCategoryTestcases(categoryId, includeChildren = false) {
  return request.get(`/categories/${categoryId}/testcases`, {
    params: { include_children: includeChildren }
  })
}

export default {
  getCategories,
  getCategoryTree,
  getCategory,
  createCategory,
  updateCategory,
  deleteCategory,
  getCategoryTestcases
}
