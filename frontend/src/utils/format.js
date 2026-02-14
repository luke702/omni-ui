/**
 * 统一时间显示格式：yyyy-MM-dd HH:mm:ss
 * @param {string|number|Date} value - ISO 字符串、时间戳或 Date
 * @returns {string}
 */
export function formatDateTime(value) {
  if (value == null || value === '') return '—'
  try {
    const d = value instanceof Date ? value : new Date(value)
    if (isNaN(d.getTime())) return '—'
    const y = d.getFullYear()
    const M = String(d.getMonth() + 1).padStart(2, '0')
    const D = String(d.getDate()).padStart(2, '0')
    const h = String(d.getHours()).padStart(2, '0')
    const m = String(d.getMinutes()).padStart(2, '0')
    const s = String(d.getSeconds()).padStart(2, '0')
    return `${y}-${M}-${D} ${h}:${m}:${s}`
  } catch {
    return '—'
  }
}
