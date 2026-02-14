import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

request.interceptors.request.use((config) => {
  // 登录/注册接口不携带 token，避免过期 token 干扰
  const isAuth = /\/auth\/(login|register)$/.test(config.url)
  if (!isAuth) {
    const token = localStorage.getItem('token')
    if (token) config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (res) => {
    const data = res.data
    if (data && data.code !== undefined && data.code !== 0) {
      ElMessage.error(data.message || 'Error')
      return Promise.reject(new Error(data.message))
    }
    return res
  },
  (err) => {
    // 处理401认证错误
    if (err.response?.status === 401) {
      const isAuth = /\/auth\/(login|register)$/.test(err.config?.url ?? '')
      
      // 登录/注册返回 401 表示账号密码错误，只提示不跳转
      if (!isAuth) {
        // 清除本地存储的token
        localStorage.removeItem('token')
        
        // 使用Vue Router进行导航而不是直接修改location
        if (typeof window !== 'undefined' && window.location) {
          const currentPath = window.location.pathname + window.location.search
          window.location.href = `/login?expired=1&redirect=${encodeURIComponent(currentPath)}`
        }
      }
    } 
    // 处理其他错误
    else if (err.response?.status >= 500) {
      ElMessage.error('服务器内部错误，请稍后再试')
    } else {
      ElMessage.error(err.response?.data?.message || err.message || 'Request failed')
    }
    
    return Promise.reject(err)
  }
)

export default request
