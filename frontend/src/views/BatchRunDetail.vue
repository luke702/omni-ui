<template>
  <div class="page batch-run-detail">
    <div class="page-head">
      <button type="button" class="back-btn" @click="goBack">
        <span class="back-arrow">←</span> 返回
      </button>
      <h1 class="page-title">全部执行报告</h1>
      <span v-if="record" class="subtitle">{{ record.project_name }} · {{ strategyLabel(record.strategy) }} · {{ executionModeLabel(record.execution_mode) }}</span>
    </div>
    <div v-if="loading" class="card detail-card">加载中…</div>
    <div v-else-if="record" class="card detail-card">
      <div class="report-summary">
        <div class="summary-item total">
          <span class="num">{{ record.total_count }}</span>
          <span class="label">总用例数</span>
        </div>
        <div class="summary-item passed">
          <span class="num">{{ record.passed_count }}</span>
          <span class="label">通过</span>
        </div>
        <div class="summary-item failed">
          <span class="num">{{ record.failed_count }}</span>
          <span class="label">失败</span>
        </div>
        <div class="summary-meta">
          开始 {{ record.start_time }} — 结束 {{ record.end_time || '—' }}
        </div>
      </div>
      <div class="report-table-wrap">
        <table class="report-table">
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
          <tbody>
            <tr v-for="(it, i) in record.items" :key="it.id || i" :class="['row-' + (it.status || '')]">
              <td>{{ i + 1 }}</td>
              <td>{{ it.testcase_name || '—' }}</td>
              <td><span :class="['badge', 'badge-' + (it.status || '')]">{{ statusText(it.status) }}</span></td>
              <td>{{ fmtTime(it.start_time) }}</td>
              <td>{{ fmtTime(it.end_time) }}</td>
              <td class="err-cell">{{ it.error_message || '—' }}</td>
              <td>
                <router-link v-if="it.execution_id" :to="`/executions/${it.execution_id}`" class="link">详情</router-link>
                <span v-else>—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="report-actions">
        <el-button type="primary" plain @click="exportReport">导出报告</el-button>
      </div>
    </div>
    <div v-else class="card detail-card">未找到该记录</div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getBatchRun } from '@/api/batchRuns'
import { buildReportHtml, downloadReport } from '@/utils/executionReport'

const route = useRoute()
const router = useRouter()
const record = ref(null)
const loading = ref(true)

function goBack() {
  router.push('/batch-runs')
}

function strategyLabel(s) {
  return s === 'skip' ? '跳过错误' : '错误终止'
}

function executionModeLabel(mode) {
  return mode === 'ai' ? 'AI执行' : '传统执行'
}

function statusText(s) {
  const map = { passed: '通过', failed: '失败', running: '运行中', pending: '等待', cancelled: '已取消' }
  return map[s] || s || '—'
}

function fmtTime(t) {
  if (!t) return '—'
  try {
    return new Date(t).toLocaleString('zh-CN', { dateStyle: 'short', timeStyle: 'short' })
  } catch {
    return t
  }
}

const reportItems = computed(() => {
  const r = record.value
  if (!r?.items) return []
  return r.items.map((it) => ({
    testcase_name: it.testcase_name,
    status: it.status,
    execution_id: it.execution_id,
    start_time: it.start_time,
    end_time: it.end_time,
    error_message: it.error_message,
  }))
})

function exportReport() {
  const r = record.value
  if (!r) return
  const html = buildReportHtml({
    title: '全部执行报告',
    projectName: r.project_name,
    items: reportItems.value,
  })
  const name = `全部执行报告_${r.project_name || '未命名'}_${(r.start_time || '').slice(0, 10)}.html`
  downloadReport(html, name)
}

onMounted(async () => {
  const id = route.params.batchId || route.params.id
  if (!id) {
    loading.value = false
    return
  }
  try {
    const res = await getBatchRun(id)
    record.value = res.data?.data ?? res.data
  } catch (e) {
    record.value = null
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: 13px;
  color: var(--text-secondary);
  background: none;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
.back-btn:hover {
  color: var(--primary);
  background: var(--hover-bg);
}
.back-arrow { font-size: 14px; }
.page-title { margin: 0; font-size: 18px; font-weight: 600; color: var(--text-primary); }
.subtitle {
  font-size: 13px;
  color: var(--text-secondary);
}
.card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid var(--border);
  overflow: hidden;
}
.detail-card { padding: 24px; }
.report-summary {
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.summary-item {
  padding: 12px 20px;
  background: #f8fafc;
  border-radius: 8px;
  border: 1px solid var(--border);
  min-width: 80px;
  text-align: center;
}
.summary-item .num { font-size: 22px; font-weight: 700; display: block; }
.summary-item .label { font-size: 12px; color: var(--text-secondary); }
.summary-item.total .num { color: #64748b; }
.summary-item.passed .num { color: #16a34a; }
.summary-item.failed .num { color: #dc2626; }
.summary-meta {
  font-size: 13px;
  color: var(--text-secondary);
  margin-left: auto;
}
.report-table-wrap { overflow-x: auto; margin-bottom: 16px; }
.report-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.report-table th {
  text-align: left;
  padding: 10px 12px;
  background: #f1f5f9;
  color: #475569;
  font-weight: 600;
}
.report-table td { padding: 10px 12px; border-bottom: 1px solid var(--border); }
.report-table .err-cell { max-width: 240px; word-break: break-all; color: #b91c1c; font-size: 12px; }
.report-table .row-failed { background: #fef2f2; }
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}
.badge-passed { background: #dcfce7; color: #166534; }
.badge-failed { background: #fee2e2; color: #991b1b; }
.badge-running, .badge-pending { background: #fef9c3; color: #854d0e; }
.badge-cancelled { background: #f1f5f9; color: #475569; }
.link { color: var(--primary); text-decoration: none; }
.link:hover { text-decoration: underline; }
.report-actions { margin-top: 8px; }
</style>
