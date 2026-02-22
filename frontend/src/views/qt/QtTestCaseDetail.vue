<template>
  <div class="page qt-testcase-detail">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <button type="button" class="back-btn" @click="goBack">
          <span class="back-icon">←</span>
          <span>返回</span>
        </button>
        <div class="header-title">
          <h1 class="page-title">{{ caseName || '用例步骤' }}</h1>
        </div>
      </div>
      <div class="header-right">
        <el-button type="primary" :loading="saving" @click="save">
          <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M5 13l4 4L19 7"/>
          </svg>
          保存
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon stat-total">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ steps.length }}</span>
          <span class="stat-label">总步骤数</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-action">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ actionStepsCount }}</span>
          <span class="stat-label">操作步骤</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon stat-assert">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <div class="stat-content">
          <span class="stat-value">{{ assertStepsCount }}</span>
          <span class="stat-label">断言步骤</span>
        </div>
      </div>
    </div>

    <div class="card steps-card">
      <div class="card-header">
        <h3 class="card-title">步骤列表</h3>
        <span class="card-count">共 {{ steps.length }} 个步骤</span>
      </div>
      <div v-if="!steps.length" class="empty-steps">
        <svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
        </svg>
        <p class="empty-text">暂无步骤，请先录制或添加断言</p>
      </div>
      <ul v-else class="steps-list">
        <!-- 表头 -->
        <li class="step-header">
          <span class="col-idx">#</span>
          <span class="col-action">动作</span>
          <span class="col-content">内容</span>
          <span class="col-coords">坐标</span>
          <span class="col-visual">截图</span>
          <span class="col-actions">操作</span>
        </li>
        <li v-for="(s, i) in steps" :key="i" class="step-row">
          <!-- 序号 -->
          <span class="col-idx">{{ i + 1 }}</span>
          
          <!-- 动作类型 -->
          <span class="col-action">{{ actionLabel(s.action) }}</span>
          
          <!-- 内容/值 -->
          <span class="col-content">
            <template v-if="s.action === 'fill'">
              <el-input v-model="s.value" placeholder="输入内容" size="small" class="val-input" clearable />
            </template>
            <template v-else-if="s.action === 'assert_text' || s.action === 'assert_window_title'">
              <span class="val-text">"{{ s.assertion ?? s.value ?? '—' }}"</span>
            </template>
            <template v-else-if="s.action === 'assert_visible'">
              <span class="val-text muted">检查元素可见</span>
            </template>
            <template v-else>
              <span class="val-text muted">—</span>
            </template>
          </span>
          
          <!-- 坐标信息 -->
          <span class="col-coords">
            <template v-if="s.selector_qt?.value?.click_point_screen">
              📍{{ s.selector_qt.value.click_point_screen[0] }}, {{ s.selector_qt.value.click_point_screen[1] }}
            </template>
            <template v-else><span class="muted">—</span></template>
          </span>
          
          <!-- 截图缩略图 -->
          <span class="col-visual">
            <img
              v-if="s.visual?.template"
              :src="'data:image/png;base64,' + s.visual.template"
              class="visual-thumb"
              title="点击查看大图"
              @click="showVisualPreview(s.visual)"
            />
            <span v-else class="muted">—</span>
          </span>
          
          <!-- 断言信息 -->
          <span class="col-assertion">
          </span>
          
          <!-- 操作按钮 -->
          <span class="col-actions">
              <template v-if="s.assertion || s.ai_assertion">
              <span v-if="s.assertion" class="assert-tag traditional" title="传统断言">传统</span>
              <span v-if="s.ai_assertion" class="assert-tag ai" title="AI断言">AI</span>
            </template>
            <span v-else class="muted">—</span>
            <el-button type="primary" link size="small" class="assert-edit-btn" @click="openAssertionDialog(s, i)">AI断言</el-button>
          
            <el-dropdown v-if="!isAssertAction(s.action)" trigger="click">
              <el-button type="primary" link size="small">+断言</el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="showAddAssertForStep(i, 'assert_visible')">元素可见</el-dropdown-item>
                  <el-dropdown-item @click="showAddAssertForStep(i, 'assert_text')">文本验证</el-dropdown-item>
                  <el-dropdown-item @click="showAddAssertForStep(i, 'assert_window_title')">窗口标题</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <el-button type="info" link size="small" @click="showStepDetail(s)">详情</el-button>
            <el-button type="danger" link size="small" @click="removeStep(i)">删除</el-button>
          </span>
        </li>
      </ul>

      <el-dialog v-model="addDialogVisible" :title="'添加断言：' + assertTypeLabel" width="520" align-center>
        <el-form label-width="100px">
          <!-- 窗口标题断言不需要选择器 -->
          <template v-if="addType !== 'assert_window_title'">
            <el-form-item label="选择器来源">
              <el-select v-model="addForm.copyFromIndex" placeholder="从某一步复制" clearable class="full-width">
                <el-option v-for="(s, idx) in steps" :key="idx" :label="`第 ${idx + 1} 步 (${actionLabel(s.action)})`" :value="idx" />
              </el-select>
            </el-form-item>
          </template>
          
          <!-- 文本断言配置 -->
          <template v-if="addType === 'assert_text'">
            <el-form-item label="预期文本">
              <el-input v-model="addForm.value" placeholder="期望显示的文本" class="full-width" />
            </el-form-item>
            <el-form-item label="匹配模式">
              <el-select v-model="addForm.mode" class="full-width">
                <el-option label="包含" value="contains" />
                <el-option label="等于" value="equals" />
                <el-option label="开头匹配" value="startswith" />
                <el-option label="结尾匹配" value="endswith" />
                <el-option label="正则匹配" value="match" />
              </el-select>
            </el-form-item>
          </template>
          
          <!-- 窗口标题断言配置 -->
          <template v-if="addType === 'assert_window_title'">
            <el-form-item label="预期标题">
              <el-input v-model="addForm.value" placeholder="期望窗口标题包含的文本" class="full-width" />
            </el-form-item>
            <el-form-item label="匹配模式">
              <el-select v-model="addForm.mode" class="full-width">
                <el-option label="包含" value="contains" />
                <el-option label="等于" value="equals" />
                <el-option label="正则匹配" value="match" />
              </el-select>
            </el-form-item>
          </template>
          
          <!-- 像素颜色断言配置 -->
          <template v-if="addType === 'assert_pixel_color'">
            <el-form-item label="期望颜色">
              <div class="color-input-row">
                <el-input v-model="addForm.colorRGB" placeholder="R,G,B 如: 255,0,0" class="color-text-input" />
                <span class="color-preview" :style="{ backgroundColor: colorPreviewStyle }"></span>
              </div>
            </el-form-item>
            <el-form-item label="容差">
              <el-input-number v-model="addForm.tolerance" :min="0" :max="100" :step="5" />
            </el-form-item>
          </template>
          
          <!-- 高级配置 -->
          <el-collapse class="assert-advanced">
            <el-collapse-item title="高级配置" name="advanced">
              <el-form-item label="超时时间">
                <el-input-number v-model="addForm.timeout_ms" :min="1000" :max="30000" :step="1000" />
                <span class="input-unit">毫秒</span>
              </el-form-item>
              <el-form-item label="重试次数">
                <el-input-number v-model="addForm.retry_count" :min="1" :max="10" />
              </el-form-item>
              <el-form-item label="失败处理">
                <el-select v-model="addForm.on_fail" class="full-width">
                  <el-option label="停止执行" value="stop" />
                  <el-option label="记录警告并继续" value="warn" />
                  <el-option label="静默继续" value="continue" />
                </el-select>
              </el-form-item>
              <el-form-item label="错误提示">
                <el-input v-model="addForm.error_message" placeholder="自定义断言失败时的提示信息" class="full-width" />
              </el-form-item>
            </el-collapse-item>
          </el-collapse>
          
          <!-- 手动填写选择器 -->
          <el-form-item v-if="!hasSelectorFromStep && addType !== 'assert_window_title'" label="选择器(JSON)">
            <el-input v-model="addForm.selectorJson" type="textarea" :rows="3" placeholder='{"strategy":"win32","value":{...}}' />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="addDialogVisible = false">取消</el-button>
          <el-button type="primary" :disabled="!canAdd" @click="applyAdd">添加</el-button>
        </template>
      </el-dialog>

      <!-- Visual预览对话框 -->
      <el-dialog v-model="visualPreviewVisible" title="截图模板预览" width="auto" align-center>
        <div v-if="visualPreviewData?.template" class="visual-preview">
          <img :src="'data:image/png;base64,' + visualPreviewData.template" class="visual-preview-img" />
          <div class="visual-info">
            <p><strong>点击位置:</strong> {{ visualPreviewData.click_point?.join(', ') || '-' }}</p>
            <p v-if="visualPreviewData.ocr_text?.length"><strong>OCR文字:</strong> {{ visualPreviewData.ocr_text.join(', ') }}</p>
          </div>
        </div>
      </el-dialog>

      <!-- 步骤详情对话框 -->
      <el-dialog v-model="stepDetailVisible" title="步骤详情" width="600" align-center>
        <div v-if="stepDetailData" class="step-detail">
          <div class="detail-section">
            <h4>基本信息</h4>
            <p><strong>动作:</strong> {{ stepDetailData.action }}</p>
            <p v-if="stepDetailData.value"><strong>输入值:</strong> {{ stepDetailData.value }}</p>
            <p v-if="stepDetailData.content"><strong>内容:</strong> {{ stepDetailData.content }}</p>
          </div>
          <div v-if="stepDetailData.selector_qt?.value" class="detail-section">
            <h4>定位信息</h4>
            <p v-if="stepDetailData.selector_qt.value.click_point_screen">
              <strong>点击坐标:</strong> {{ stepDetailData.selector_qt.value.click_point_screen?.join(', ') }}
            </p>
            <p v-if="stepDetailData.selector_qt.value.click_point_rel">
              <strong>相对坐标:</strong> {{ stepDetailData.selector_qt.value.click_point_rel?.map(v => v?.toFixed(4)).join(', ') }}
            </p>
            <p v-if="stepDetailData.selector_qt.value.rect">
              <strong>控件区域:</strong> {{ stepDetailData.selector_qt.value.rect?.join(', ') }}
            </p>
            <p v-if="stepDetailData.selector_qt.value.title">
              <strong>标题:</strong> {{ stepDetailData.selector_qt.value.title }}
            </p>
            <p v-if="stepDetailData.selector_qt.value.class_name">
              <strong>类名:</strong> {{ stepDetailData.selector_qt.value.class_name }}
            </p>
          </div>
          <div v-if="stepDetailData.delay_before_ms" class="detail-section">
            <h4>延迟</h4>
            <p><strong>前置延迟:</strong> {{ stepDetailData.delay_before_ms }}ms</p>
          </div>
        </div>
      </el-dialog>

      <!-- 断言编辑对话框 -->
      <el-dialog v-model="assertionDialogVisible" :title="`编辑断言 · 步骤 ${(assertionEditIndex || 0) + 1}`" width="560" align-center>
        <div class="assertion-dialog-content">
          <div class="assertion-field-block">
            <label>传统断言</label>
            <el-input
              v-model="assertionEditForm.assertion"
              type="textarea"
              :rows="2"
              placeholder="传统执行时的预期文本，如：登录成功"
            />
            <p class="field-hint">传统执行时检查界面是否包含此文本</p>
          </div>
          <div class="assertion-field-block">
            <label>AI 断言</label>
            <el-input
              v-model="assertionEditForm.ai_assertion"
              type="textarea"
              :rows="5"
              placeholder="自然语言描述；支持 @api(path)、@txt(url)、@markdown(url)、@docs(url)、@pdf(url)"
            />
            <div class="field-hint">
              <p>AI 执行时根据此描述与界面内容判断是否通过。</p>
              <p class="hint-tools">
                <span class="hint-label">支持的 @ 引用工具：</span>
                <code>@api(path)</code> <code>@txt(url)</code> <code>@markdown(url)</code> <code>@docs(url)</code> <code>@pdf(url)</code>
              </p>
              <p class="hint-example">示例：检查接口@api(/api/user)返回的用户名是否显示在界面上</p>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="assertionDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="confirmAssertionEdit">确定</el-button>
        </template>
      </el-dialog>
    </div>

    <!-- 用例级提示词配置 -->
    <div class="card prompt-card">
      <div class="card-header">
        <h3 class="card-title">用例提示词</h3>
        <el-button size="small" text type="primary" @click="showPromptHelp = !showPromptHelp">
          {{ showPromptHelp ? '隐藏说明' : '使用说明' }}
        </el-button>
      </div>
      <div v-if="showPromptHelp" class="prompt-help">
        <p><strong>用例提示词</strong>会在 AI 执行此用例时注入到系统提示中，用于定制化测试行为。</p>
        <p>优先级：<span class="highlight">用例提示词</span> > 组织级提示词 > 默认提示词</p>
      </div>
      <div class="prompt-content">
        <el-input
          v-model="promptConfig"
          type="textarea"
          :rows="4"
          placeholder="在此输入用例级别的自定义提示词（可选）"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getQtTestCase, updateQtTestCase } from '@/api/qt'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.projectId || '')
const caseId = computed(() => route.params.caseId || '')
const caseName = ref('')
const steps = ref([])
const saving = ref(false)
const promptConfig = ref('')
const showPromptHelp = ref(false)

// 统计数据
const actionStepsCount = computed(() => steps.value.filter(s => !isAssertAction(s.action)).length)
const assertStepsCount = computed(() => steps.value.filter(s => isAssertAction(s.action)).length)
const addDialogVisible = ref(false)
const addType = ref('assert_visible')
const addForm = ref({ 
  copyFromIndex: null, 
  value: '', 
  selectorJson: '',
  mode: 'contains',
  timeout_ms: 5000,
  retry_count: 3,
  on_fail: 'stop',
  error_message: '',
  colorRGB: '',
  tolerance: 15
})
const addAfterIndex = ref(null) // 在哪个步骤后添加断言

// 断言类型标签
const assertTypeLabel = computed(() => {
  const map = {
    assert_visible: '元素可见',
    assert_text: '文本验证',
    assert_window_title: '窗口标题',
    assert_pixel_color: '像素颜色',
    assert_hidden: '元素隐藏',
    assert_enabled: '元素可用'
  }
  return map[addType.value] || addType.value
})

// 颜色预览
const colorPreviewStyle = computed(() => {
  const rgb = addForm.value.colorRGB?.split(',').map(v => parseInt(v.trim()))
  if (rgb && rgb.length >= 3 && rgb.every(v => !isNaN(v))) {
    return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`
  }
  return 'transparent'
})

function normalizeCaseSteps(data) {
  const raw = data?.steps ?? data?.data?.steps
  return Array.isArray(raw) ? raw.map(s => ({ ...s })) : []
}

// 判断是否为断言类型的动作
function isAssertAction(action) {
  const assertActions = ['assert_visible', 'assert_text', 'assert_window_title', 'assert_pixel_color', 'assert_hidden', 'assert_enabled', 'assert_window_exists']
  return assertActions.includes(action)
}

onMounted(async () => {
  if (!caseId.value) return
  try {
    const res = await getQtTestCase(caseId.value)
    const data = res.data?.data ?? res.data
    caseName.value = data?.name ?? ''
    steps.value = normalizeCaseSteps(data)
    promptConfig.value = data?.prompt_config || ''
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || '加载失败')
  }
})

function goBack() {
  router.back()
}

function actionLabel(action) {
  const map = { 
    click: '点击', 
    fill: '输入', 
    assert_visible: '断言-可见', 
    assert_text: '断言-文本', 
    assert_window_title: '断言-标题', 
    assert_pixel_color: '断言-颜色',
    navigate: '导航', 
    get_text: '取文本', 
    wait_for_selector: '等待', 
    screenshot: '截图' 
  }
  return map[action] || action
}

function stepContent(s) {
  const c = s.content ?? s.content_value ?? ''
  if (typeof c === 'string' && c.trim()) return c.trim()
  if (s.action === 'fill' && (s.value != null && String(s.value).trim())) return String(s.value).trim()
  return '—'
}

function selectorSummary(s) {
  const q = s.selector_qt
  if (!q || typeof q !== 'object') return '—'
  const v = q.value
  if (typeof v === 'object' && v !== null) {
    // 支持 UIA (Name/AutomationId) 和 win32 (title/class_name) 两种策略
    return v.Name || v.title || v.AutomationId || v.class_name || v.path || JSON.stringify(v).slice(0, 50)
  }
  return String(v).slice(0, 50) || '—'
}

function removeStep(i) {
  steps.value.splice(i, 1)
}

// 为指定步骤添加断言
function showAddAssertForStep(stepIndex, assertType) {
  addType.value = assertType
  addAfterIndex.value = stepIndex // 记录在哪个步骤后添加
  // 默认从当前步骤复制选择器
  addForm.value = { 
    copyFromIndex: stepIndex, 
    value: '', 
    selectorJson: '',
    mode: 'contains',
    timeout_ms: 5000,
    retry_count: 3,
    on_fail: 'stop',
    error_message: '',
    colorRGB: '',
    tolerance: 15
  }
  addDialogVisible.value = true
}

function showAddAssertVisible() {
  addType.value = 'assert_visible'
  addAfterIndex.value = null
  addForm.value = { copyFromIndex: steps.value.length ? 0 : null, value: '', selectorJson: '' }
  addDialogVisible.value = true
}

function showAddAssertText() {
  addType.value = 'assert_text'
  addAfterIndex.value = null
  addForm.value = { copyFromIndex: steps.value.length ? 0 : null, value: '', selectorJson: '' }
  addDialogVisible.value = true
}

const hasSelectorFromStep = computed(() => {
  const idx = addForm.value.copyFromIndex
  if (idx == null || idx < 0 || idx >= steps.value.length) return false
  const s = steps.value[idx]
  return s?.selector_qt && typeof s.selector_qt === 'object'
})

function parseSelector(jsonStr) {
  if (!jsonStr?.trim()) return null
  try {
    const o = JSON.parse(jsonStr)
    if (o && typeof o === 'object' && o.strategy && o.value) return o
  } catch (_) {}
  return null
}

const canAdd = computed(() => {
  // 窗口标题断言只需要预期标题
  if (addType.value === 'assert_window_title') {
    return !!addForm.value.value?.trim()
  }
  // 像素颜色断言需要有效的RGB值
  if (addType.value === 'assert_pixel_color') {
    const rgb = addForm.value.colorRGB?.split(',').map(v => parseInt(v.trim()))
    return rgb && rgb.length >= 3 && rgb.every(v => !isNaN(v) && v >= 0 && v <= 255)
  }
  // 文本断言需要预期文本
  if (addType.value === 'assert_text' && !addForm.value.value?.trim()) return false
  // 其他断言需要选择器
  if (hasSelectorFromStep.value) return true
  return !!parseSelector(addForm.value.selectorJson)
})

function applyAdd() {
  const step = {
    action: addType.value,
    delay_before_ms: 0,
  // 断言配置
    timeout_ms: addForm.value.timeout_ms || 5000,
    retry_count: addForm.value.retry_count || 3,
    on_fail: addForm.value.on_fail || 'stop',
  }
  
  // 错误提示
  if (addForm.value.error_message?.trim()) {
    step.error_message = addForm.value.error_message.trim()
  }
  
  // 窗口标题断言特殊处理
  if (addType.value === 'assert_window_title') {
    step.value = addForm.value.value?.trim() || ''
    step.mode = addForm.value.mode || 'contains'
  }
  // 像素颜色断言特殊处理
  else if (addType.value === 'assert_pixel_color') {
    const rgb = addForm.value.colorRGB?.split(',').map(v => parseInt(v.trim()))
    step.expected_color = rgb
    step.tolerance = addForm.value.tolerance || 15
    // 需要选择器（坐标）
    let selector_qt = null
    if (hasSelectorFromStep.value) {
      const idx = addForm.value.copyFromIndex
      selector_qt = steps.value[idx]?.selector_qt ? { ...steps.value[idx].selector_qt } : null
    } else {
      selector_qt = parseSelector(addForm.value.selectorJson)
    }
    if (selector_qt) {
      step.selector_qt = selector_qt
    }
  }
  // 文本断言
  else if (addType.value === 'assert_text') {
    step.value = addForm.value.value?.trim() || ''
    step.mode = addForm.value.mode || 'contains'
    // 需要选择器
    let selector_qt = null
    if (hasSelectorFromStep.value) {
      const idx = addForm.value.copyFromIndex
      selector_qt = steps.value[idx]?.selector_qt ? { ...steps.value[idx].selector_qt } : null
    } else {
      selector_qt = parseSelector(addForm.value.selectorJson)
    }
    if (selector_qt) {
      step.selector_qt = selector_qt
    }
  }
  // 其他断言（assert_visible等）
  else {
    let selector_qt = null
    if (hasSelectorFromStep.value) {
      const idx = addForm.value.copyFromIndex
      selector_qt = steps.value[idx]?.selector_qt ? { ...steps.value[idx].selector_qt } : null
    } else {
      selector_qt = parseSelector(addForm.value.selectorJson)
    }
    if (!selector_qt) {
      ElMessage.warning('请从某一步复制选择器或填写有效选择器 JSON')
      return
    }
    step.selector_qt = selector_qt
  }
  
  // 在指定步骤后插入，否则添加到末尾
  if (addAfterIndex.value !== null && addAfterIndex.value >= 0) {
    steps.value.splice(addAfterIndex.value + 1, 0, step)
  } else {
    steps.value.push(step)
  }
  addDialogVisible.value = false
  ElMessage.success('已添加断言步骤')
}

async function save() {
  try {
    await updateQtTestCase(caseId.value, { 
      steps: steps.value,
      prompt_config: promptConfig.value.trim() || null
    })
    ElMessage.success('已保存')
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || '保存失败')
  }
}

// Visual预览
const visualPreviewVisible = ref(false)
const visualPreviewData = ref(null)

function showVisualPreview(visual) {
  if (!visual?.template) return
  visualPreviewData.value = visual
  visualPreviewVisible.value = true
}

// 步骤详情
const stepDetailVisible = ref(false)
const stepDetailData = ref(null)

function showStepDetail(step) {
  stepDetailData.value = step
  stepDetailVisible.value = true
}

// 断言编辑
const assertionDialogVisible = ref(false)
const assertionEditIndex = ref(0)
const assertionEditForm = ref({ assertion: '', ai_assertion: '' })

function openAssertionDialog(step, index) {
  assertionEditIndex.value = index
  assertionEditForm.value = {
    assertion: step.assertion || '',
    ai_assertion: step.ai_assertion || '',
  }
  assertionDialogVisible.value = true
}

function confirmAssertionEdit() {
  const index = assertionEditIndex.value
  if (index >= 0 && index < steps.value.length) {
    steps.value[index].assertion = assertionEditForm.value.assertion || null
    steps.value[index].ai_assertion = assertionEditForm.value.ai_assertion || null
  }
  assertionDialogVisible.value = false
  ElMessage.success('断言已更新')
}
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.15s ease;
}

.back-btn:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-bg);
}

.back-icon {
  font-size: 14px;
}

.header-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

.btn-icon {
  width: 16px;
  height: 16px;
  margin-right: 6px;
}

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  transition: box-shadow 0.2s ease;
}

.stat-card:hover {
  box-shadow: var(--shadow-sm);
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-icon svg {
  width: 22px;
  height: 22px;
}

.stat-icon.stat-total {
  background: var(--primary-bg);
  color: var(--primary);
}

.stat-icon.stat-action {
  background: #dbeafe;
  color: #2563eb;
}

.stat-icon.stat-assert {
  background: var(--success-bg);
  color: var(--success);
}

.stat-content {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 2px;
}

/* 步骤卡片 */
.steps-card {
  padding: 0;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  background: var(--page-bg);
}

.card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.card-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.empty-steps {
  padding: 48px 24px;
  text-align: center;
}

.empty-icon {
  width: 48px;
  height: 48px;
  color: var(--text-tertiary);
  margin-bottom: 12px;
}

.empty-text {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.section-title { font-weight: 600; margin: 0 0 12px 0; }

/* 步骤列表表格布局 */
.steps-list { list-style: none; padding: 0; margin: 0 0 16px 0; }
.step-header, .step-row { display: grid; grid-template-columns: 40px 100px 1fr 110px 70px 180px 160px; align-items: center; gap: 10px; padding: 10px 12px; }
.step-header { background: var(--el-fill-color-light); font-weight: 600; font-size: 13px; color: var(--el-text-color-regular); border-radius: 4px 4px 0 0; }
.step-row { border-bottom: 1px solid var(--el-border-color-lighter); }
.step-row:hover { background: var(--el-fill-color-lighter); }

/* 列宽定义 */
.col-idx { text-align: center; font-weight: 600; color: var(--el-text-color-secondary); }
.col-action { font-weight: 500; }
.col-content { overflow: hidden; }
.col-content .val-input { width: 100%; max-width: 200px; }
.col-content .val-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.col-coords { font-size: 12px; color: var(--el-color-primary); text-align: center; }
.col-visual { text-align: center; }
.col-actions { text-align: right; white-space: nowrap; }

.muted { color: var(--el-text-color-placeholder); }

/* 截图缩略图 */
.visual-thumb { width: 32px; height: 32px; border-radius: 4px; cursor: pointer; border: 1px solid var(--el-border-color-lighter); object-fit: cover; vertical-align: middle; }
.visual-thumb:hover { border-color: var(--el-color-primary); }

.full-width { width: 100%; }

/* 断言配置样式 */
.assert-advanced { margin: 16px 0; border: 1px solid var(--el-border-color-lighter); border-radius: 4px; }
.color-input-row { display: flex; align-items: center; gap: 12px; }
.color-text-input { flex: 1; }
.color-preview { width: 32px; height: 32px; border-radius: 4px; border: 1px solid var(--el-border-color-lighter); }
.input-unit { margin-left: 8px; color: var(--el-text-color-secondary); font-size: 13px; }

.visual-preview { text-align: center; }
.visual-preview-img { max-width: 320px; border-radius: 8px; border: 1px solid var(--el-border-color-lighter); }
.visual-info { margin-top: 12px; text-align: left; font-size: 13px; }
.visual-info p { margin: 4px 0; color: var(--el-text-color-secondary); }

.step-detail { text-align: left; }
.step-detail .detail-section { margin-bottom: 16px; }
.step-detail .detail-section h4 { margin: 0 0 8px 0; font-size: 14px; color: var(--el-text-color-primary); border-bottom: 1px solid var(--el-border-color-lighter); padding-bottom: 4px; }
.step-detail .detail-section p { margin: 4px 0; font-size: 13px; color: var(--el-text-color-secondary); }
.step-detail .detail-section p strong { color: var(--el-text-color-primary); min-width: 80px; display: inline-block; }

/* 断言标签样式 */
.col-assertion { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.assert-tag { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 11px; font-weight: 500; }
.assert-tag.traditional { background: var(--el-fill-color); color: var(--el-text-color-secondary); }
.assert-tag.ai { background: #f5f3ff; color: #6d28d9; }
.assert-edit-btn { margin-left: 4px; }

/* 断言编辑对话框 */
.assertion-dialog-content { display: flex; flex-direction: column; gap: 18px; }
.assertion-field-block label { display: block; margin-bottom: 8px; font-size: 13px; font-weight: 500; color: var(--el-text-color-primary); }
.assertion-field-block .field-hint { margin-top: 6px; font-size: 12px; color: var(--el-text-color-secondary); }
.assertion-field-block .field-hint p { margin: 0 0 4px; }
.assertion-field-block .hint-tools { margin-top: 6px; }
.assertion-field-block .hint-label { font-weight: 500; }
.assertion-field-block .hint-tools code { 
  display: inline-block; 
  padding: 2px 6px; 
  margin: 2px; 
  background: var(--el-fill-color-light); 
  border-radius: 4px; 
  font-size: 11px; 
  color: var(--el-color-primary); 
}
.assertion-field-block .hint-example { 
  margin-top: 6px; 
  padding: 6px 10px; 
  background: var(--el-fill-color-lighter); 
  border-radius: 4px; 
  font-size: 11px; 
  color: var(--el-text-color-secondary);
}

/* 提示词配置卡片 */
.prompt-card {
  margin-top: 16px;
  padding: 0;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
}

.prompt-card .card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}

.prompt-help {
  padding: 12px 20px;
  background: var(--primary-bg, #eff6ff);
  border-bottom: 1px solid var(--border);
  font-size: 13px;
  color: var(--text-secondary);
}

.prompt-help p {
  margin: 0 0 6px 0;
}

.prompt-help .highlight {
  color: var(--primary, #3b82f6);
  font-weight: 600;
}

.prompt-content {
  padding: 16px 20px;
}
</style>
