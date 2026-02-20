import { formatDateTime } from './format'

/**
 * 批量执行可视化报告：生成 HTML 并触发下载
 * @param {Object} opts - { title, projectName, items }
 * @param {Array} opts.items - [{ testcase_name, status, execution_id, start_time, end_time, error_message }]
 */
export function buildReportHtml(opts) {
  const { title = '批量执行报告', projectName = '', items = [] } = opts
  const total = items.length
  const passed = items.filter((i) => i.status === 'passed').length
  const failed = items.filter((i) => i.status === 'failed').length
  const other = total - passed - failed
  const now = new Date()
  const dateStr = formatDateTime(now)
  const baseUrl = typeof window !== 'undefined' ? window.location.origin + (import.meta.env.BASE_URL || '/').replace(/\/$/, '') : ''

  const statusText = (s) => ({ passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }[s] || s || '—')
  const fmt = (t) => formatDateTime(t)

  const rows = items
    .map(
      (r, i) => `
    <tr class="row-${r.status || 'unknown'}">
      <td>${i + 1}</td>
      <td>${escapeHtml(r.testcase_name || r.name || '—')}</td>
      <td><span class="badge badge-${r.status || 'unknown'}">${statusText(r.status)}</span></td>
      <td>${fmt(r.start_time)}</td>
      <td>${fmt(r.end_time)}</td>
      <td class="err-cell">${escapeHtml(r.error_message || '') || '—'}</td>
      <td>${r.execution_id ? `<a href="${baseUrl}/#/executions/${r.execution_id}" target="_blank">详情</a>` : '—'}</td>
    </tr>`
    )
    .join('')

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; margin: 0; padding: 24px; background: #f1f5f9; color: #1e293b; line-height: 1.5; }
    .container { max-width: 960px; margin: 0 auto; background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,.08); overflow: hidden; }
    .header { padding: 24px 28px; background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #f8fafc; }
    .header h1 { margin: 0 0 8px; font-size: 20px; font-weight: 600; }
    .header .meta { font-size: 13px; opacity: .85; }
    .summary { display: flex; gap: 20px; padding: 20px 28px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; flex-wrap: wrap; }
    .summary-item { padding: 12px 20px; background: #fff; border-radius: 8px; border: 1px solid #e2e8f0; min-width: 100px; }
    .summary-item .num { font-size: 24px; font-weight: 700; }
    .summary-item.total .num { color: #64748b; }
    .summary-item.passed .num { color: #16a34a; }
    .summary-item.failed .num { color: #dc2626; }
    .summary-item .label { font-size: 12px; color: #64748b; margin-top: 2px; }
    .table-wrap { padding: 20px 28px 28px; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 10px 12px; background: #f1f5f9; color: #475569; font-weight: 600; }
    td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    .err-cell { max-width: 240px; word-break: break-all; color: #b91c1c; font-size: 12px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
    .badge-passed { background: #dcfce7; color: #166534; }
    .badge-failed { background: #fee2e2; color: #991b1b; }
    .badge-running, .badge-pending { background: #fef9c3; color: #854d0e; }
    .badge-cancelled { background: #f1f5f9; color: #475569; }
    .row-failed { background: #fef2f2; }
    a { color: #2563eb; text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>${escapeHtml(title)}</h1>
      <div class="meta">${projectName ? `项目：${escapeHtml(projectName)} · ` : ''}生成时间：${dateStr}</div>
    </div>
    <div class="summary">
      <div class="summary-item total"><div class="num">${total}</div><div class="label">总用例数</div></div>
      <div class="summary-item passed"><div class="num">${passed}</div><div class="label">通过</div></div>
      <div class="summary-item failed"><div class="num">${failed}</div><div class="label">失败</div></div>
      ${other > 0 ? `<div class="summary-item"><div class="num">${other}</div><div class="label">其他</div></div>` : ''}
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>序号</th>
            <th>用例名称</th>
            <th>状态</th>
            <th>开始时间</th>
            <th>结束时间</th>
            <th>错误信息</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  </div>
</body>
</html>`
}

function escapeHtml(s) {
  if (s == null) return ''
  const str = String(s)
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

/**
 * 触发浏览器下载 HTML 报告
 */
export function downloadReport(html, filename) {
  const name = filename || `执行报告_${new Date().toISOString().slice(0, 10)}.html`
  const blob = new Blob(['\ufeff' + html], { type: 'text/html;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  URL.revokeObjectURL(url)
}

/**
 * Qt批量执行可视化报告：生成 HTML 并触发下载
 * @param {Object} opts - { title, projectName, items }
 * @param {Array} opts.items - [{ testcase_name, status, execution_id, start_time, end_time, error_message }]
 */
export function buildQtReportHtml(opts) {
  const { title = 'Qt批量执行报告', projectName = '', items = [], executionMode = 'traditional' } = opts
  const total = items.length
  const passed = items.filter((i) => i.status === 'passed').length
  const failed = items.filter((i) => i.status === 'failed').length
  const other = total - passed - failed
  const now = new Date()
  const dateStr = formatDateTime(now)
  const baseUrl = typeof window !== 'undefined' ? window.location.origin + (import.meta.env.BASE_URL || '/').replace(/\/$/, '') : ''
  const modeText = executionMode === 'ai' ? 'AI执行' : '传统执行'

  const statusText = (s) => ({ passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }[s] || s || '—')
  const fmt = (t) => formatDateTime(t)

  const rows = items
    .map(
      (r, i) => `
    <tr class="row-${r.status || 'unknown'}">
      <td>${i + 1}</td>
      <td>${escapeHtml(r.testcase_name || r.name || '—')}</td>
      <td><span class="badge badge-${r.status || 'unknown'}">${statusText(r.status)}</span></td>
      <td>${fmt(r.start_time)}</td>
      <td>${fmt(r.end_time)}</td>
      <td class="err-cell">${escapeHtml(r.error_message || '') || '—'}</td>
      <td>${r.execution_id ? `<a href="${baseUrl}/#/qt/executions/${r.execution_id}" target="_blank">详情</a>` : '—'}</td>
    </tr>`
    )
    .join('')

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; margin: 0; padding: 24px; background: #f1f5f9; color: #1e293b; line-height: 1.5; }
    .container { max-width: 960px; margin: 0 auto; background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,.08); overflow: hidden; }
    .header { padding: 24px 28px; background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%); color: #f8fafc; }
    .header h1 { margin: 0 0 8px; font-size: 20px; font-weight: 600; }
    .header .meta { font-size: 13px; opacity: .85; }
    .header .mode-tag { display: inline-block; padding: 2px 10px; border-radius: 4px; font-size: 12px; font-weight: 500; margin-left: 8px; }
    .header .mode-tag.ai { background: #a855f7; color: #fff; }
    .header .mode-tag.traditional { background: rgba(255,255,255,0.2); color: #fff; }
    .summary { display: flex; gap: 20px; padding: 20px 28px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; flex-wrap: wrap; }
    .summary-item { padding: 12px 20px; background: #fff; border-radius: 8px; border: 1px solid #e2e8f0; min-width: 100px; }
    .summary-item .num { font-size: 24px; font-weight: 700; }
    .summary-item.total .num { color: #64748b; }
    .summary-item.passed .num { color: #16a34a; }
    .summary-item.failed .num { color: #dc2626; }
    .summary-item .label { font-size: 12px; color: #64748b; margin-top: 2px; }
    .table-wrap { padding: 20px 28px 28px; overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 10px 12px; background: #f1f5f9; color: #475569; font-weight: 600; }
    td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    .err-cell { max-width: 240px; word-break: break-all; color: #b91c1c; font-size: 12px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
    .badge-passed { background: #dcfce7; color: #166534; }
    .badge-failed { background: #fee2e2; color: #991b1b; }
    .badge-running, .badge-pending { background: #fef9c3; color: #854d0e; }
    .badge-cancelled { background: #f1f5f9; color: #475569; }
    .row-failed { background: #fef2f2; }
    a { color: #2563eb; text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>${escapeHtml(title)}<span class="mode-tag ${executionMode === 'ai' ? 'ai' : 'traditional'}">${modeText}</span></h1>
      <div class="meta">${projectName ? `项目：${escapeHtml(projectName)} · ` : ''}生成时间：${dateStr}</div>
    </div>
    <div class="summary">
      <div class="summary-item total"><div class="num">${total}</div><div class="label">总用例数</div></div>
      <div class="summary-item passed"><div class="num">${passed}</div><div class="label">通过</div></div>
      <div class="summary-item failed"><div class="num">${failed}</div><div class="label">失败</div></div>
      ${other > 0 ? `<div class="summary-item"><div class="num">${other}</div><div class="label">其他</div></div>` : ''}
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>序号</th>
            <th>用例名称</th>
            <th>状态</th>
            <th>开始时间</th>
            <th>结束时间</th>
            <th>错误信息</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  </div>
</body>
</html>`
}
