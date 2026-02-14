/**
 * 认证相关工具函数
 */

/**
 * 验证JWT token是否即将过期
 * @param {string} token - JWT token
 * @param {number} thresholdMinutes - 提前多少分钟检测过期，默认5分钟
 * @returns {boolean} 是否即将过期
 */
export function isTokenExpiringSoon(token, thresholdMinutes = 5) {
  if (!token) return true
  
  try {
    // 解析JWT payload (第二部分)
    const payload = JSON.parse(atob(token.split('.')[1]))
    const exp = payload.exp // 过期时间戳 (秒)
    const now = Math.floor(Date.now() / 1000) // 当前时间戳 (秒)
    const thresholdSeconds = thresholdMinutes * 60
    
    return (exp - now) < thresholdSeconds
  } catch (error) {
    console.error('解析token失败:', error)
    return true // 解析失败认为token无效
  }
}

/**
 * 获取token剩余有效时间(秒)
 * @param {string} token - JWT token
 * @returns {number|null} 剩余秒数，无效token返回null
 */
export function getTokenRemainingTime(token) {
  if (!token) return null
  
  try {
    const payload = JSON.parse(atob(token.split('.')[1]))
    const exp = payload.exp
    const now = Math.floor(Date.now() / 1000)
    
    return Math.max(0, exp - now)
  } catch (error) {
    return null
  }
}

/**
 * 检查token是否已过期
 * @param {string} token - JWT token
 * @returns {boolean} 是否已过期
 */
export function isTokenExpired(token) {
  const remainingTime = getTokenRemainingTime(token)
  return remainingTime === null || remainingTime <= 0
}

/**
 * 启动token过期监控
 * @param {Function} onExpire - token过期时的回调函数
 * @param {number} checkInterval - 检查间隔(毫秒)，默认30秒
 * @returns {Function} 停止监控的函数
 */
export function startTokenExpirationMonitor(onExpire, checkInterval = 30000) {
  let intervalId = null
  
  const checkToken = () => {
    const token = localStorage.getItem('token')
    if (isTokenExpired(token)) {
      stopMonitoring()
      if (onExpire && typeof onExpire === 'function') {
        onExpire()
      }
    }
  }
  
  const stopMonitoring = () => {
    if (intervalId) {
      clearInterval(intervalId)
      intervalId = null
    }
  }
  
  // 立即检查一次
  checkToken()
  
  // 设置定时检查
  intervalId = setInterval(checkToken, checkInterval)
  
  return stopMonitoring
}