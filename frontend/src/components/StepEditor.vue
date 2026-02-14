<template>
  <div class="step-editor">
    <h4 class="section-title">步骤</h4>
    <el-table :data="modelValue" class="steps-table" border>
      <el-table-column label="步骤" width="72" align="center">
        <template #default="{ $index }">{{ $index + 1 }}</template>
      </el-table-column>
      <el-table-column label="操作类型" width="140">
        <template #default="{ row }">
          <el-select v-model="row.action" placeholder="操作" size="small" style="width: 120px">
            <el-option label="navigate" value="navigate" />
            <el-option label="click" value="click" />
            <el-option label="fill" value="fill" />
            <el-option label="get_text" value="get_text" />
            <el-option label="wait_for_selector" value="wait_for_selector" />
            <el-option label="assert_visible" value="assert_visible" />
            <el-option label="assert_text" value="assert_text" />
            <el-option label="screenshot" value="screenshot" />
            <el-option label="login" value="login" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="选择器" width="180">
        <template #default="{ row }">
          <el-input v-model="row.selector" size="small" placeholder="CSS/XPath" />
        </template>
      </el-table-column>
      <el-table-column label="值" width="140">
        <template #default="{ row }">
          <el-input v-model="row.value" size="small" placeholder="URL/输入值" />
        </template>
      </el-table-column>
      <el-table-column label="断言" min-width="200">
        <template #default="{ row, $index }">
          <div class="assertion-cell">
            <div class="assertion-preview">
              <span v-if="row.assertion" class="preview-tag traditional">传统</span>
              <span class="preview-text">{{ previewAssertion(row) }}</span>
              <span v-if="row.ai_assertion" class="preview-tag ai">AI</span>
              <span class="preview-text">{{ previewAiAssertion(row) }}</span>
              <span v-if="!row.assertion && !row.ai_assertion" class="preview-empty">未设置</span>
            </div>
            <el-button size="small" type="primary" link @click="openAssertionDialog(row, $index)">编辑断言</el-button>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="备注" width="120">
        <template #default="{ row }">
          <el-input v-model="row.remark" size="small" placeholder="备注" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button size="small" type="danger" link @click="remove($index)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" plain size="small" class="add-step-btn" @click="add">添加步骤</el-button>

    <el-dialog
      v-model="assertionDialogVisible"
      :title="`编辑断言 · 步骤 ${assertionEditIndex + 1}`"
      width="560px"
      class="form-dialog assertion-dialog"
      destroy-on-close
      @closed="assertionEditRow = null"
    >
      <div class="assertion-fields">
        <div class="field-block">
          <label>断言规则（传统模式）</label>
          <el-input
            v-model="assertionEditForm.assertion"
            type="textarea"
            :rows="3"
            placeholder="传统执行时的预期文本，如：登录成功"
          />
          <div class="field-row">
            <div class="field-inline">
              <label>断言范围</label>
              <el-select v-model="assertionEditForm.assertion_scope" placeholder="范围" size="default" style="width: 140px">
                <el-option label="当前元素" value="element" />
                <el-option label="附近节点" value="nearby" />
                <el-option label="全部DOM" value="dom" />
              </el-select>
            </div>
            <div v-if="assertionEditForm.assertion_scope === 'nearby'" class="field-inline">
              <label>节点数</label>
              <el-input-number v-model="assertionEditForm.assertion_scope_nodes" :min="1" :max="50" size="default" style="width: 100px" />
            </div>
          </div>
          <div class="field-hint">传统执行时在所选范围内检查是否包含上述预期文本；附近节点=当前元素+前后兄弟+父节点，最多 N 个</div>
        </div>
        <div class="field-block">
          <label>AI断言规则</label>
          <el-input
            v-model="assertionEditForm.ai_assertion"
            type="textarea"
            :rows="4"
            placeholder="自然语言描述；支持 @api(path)、@txt(url)、@markdown(url)、@docs(url)、@pdf(url)"
          />
          <div class="field-hint">AI 执行时根据此描述与页面内容判断是否通过。@ 引用括号可用英文 () 或中文（），如 @api(/接口路径)</div>
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="assertionDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="confirmAssertionEdit">确定</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['update:modelValue'])

const assertionDialogVisible = ref(false)
const assertionEditRow = ref(null)
const assertionEditIndex = ref(0)
const assertionEditForm = ref({ assertion: '', assertion_scope: 'nearby', assertion_scope_nodes: 10, ai_assertion: '' })

function previewAssertion(row) {
  const s = row.assertion
  if (!s) return ''
  return String(s).length > 18 ? String(s).slice(0, 18) + '…' : s
}

function previewAiAssertion(row) {
  const s = row.ai_assertion
  if (!s) return ''
  return String(s).length > 22 ? String(s).slice(0, 22) + '…' : s
}

function openAssertionDialog(row, index) {
  assertionEditRow.value = row
  assertionEditIndex.value = index
  let scope = (row.assertion_scope || 'nearby').toLowerCase()
  if (!['element', 'nearby', 'dom', 'all'].includes(scope)) scope = 'nearby'
  let nodes = parseInt(row.assertion_scope_nodes, 10)
  if (Number.isNaN(nodes) || nodes < 1 || nodes > 50) nodes = 10
  assertionEditForm.value = {
    assertion: row.assertion ?? '',
    assertion_scope: scope,
    assertion_scope_nodes: nodes,
    ai_assertion: row.ai_assertion ?? '',
  }
  assertionDialogVisible.value = true
}

function confirmAssertionEdit() {
  const index = assertionEditIndex.value
  const list = [...(props.modelValue || [])]
  const step = index >= 0 && index < list.length ? list[index] : null
  if (step) {
    step.assertion = assertionEditForm.value.assertion || null
    step.assertion_scope = (assertionEditForm.value.assertion_scope || 'nearby').toLowerCase()
    if (!['element', 'nearby', 'dom', 'all'].includes(step.assertion_scope)) step.assertion_scope = 'nearby'
    step.assertion_scope_nodes = Math.min(50, Math.max(1, parseInt(assertionEditForm.value.assertion_scope_nodes, 10) || 10))
    step.ai_assertion = assertionEditForm.value.ai_assertion || null
    emit('update:modelValue', list)
  }
  assertionDialogVisible.value = false
  assertionEditRow.value = null
}

function add() {
  const next = [...(props.modelValue || []), { action: 'click', selector: null, value: null, assertion: null, assertion_scope: 'nearby', assertion_scope_nodes: 10, ai_assertion: null, remark: null }]
  emit('update:modelValue', next)
}

function remove(index) {
  const next = (props.modelValue || []).filter((_, i) => i !== index)
  emit('update:modelValue', next)
}
</script>

<style scoped>
.section-title {
  margin: 0 0 14px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.steps-table :deep(.el-table__header th) {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}
.steps-table :deep(.el-table__body td) {
  font-size: 13px;
}
.add-step-btn {
  margin-top: 12px;
}
.assertion-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 32px;
}
.assertion-preview {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--text-secondary);
}
.preview-tag {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 4px;
  margin-right: 6px;
  font-weight: 500;
}
.preview-tag.traditional { background: var(--info-bg); color: var(--info); }
.preview-tag.ai { background: #f5f3ff; color: #6d28d9; }
.preview-text { margin-right: 8px; }
.preview-empty { color: var(--text-tertiary); }
.assertion-dialog :deep(.el-dialog__body) { padding-top: 12px; }
.assertion-fields { display: flex; flex-direction: column; gap: 18px; }
.field-block label {
  display: block;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}
.field-row { display: flex; align-items: center; gap: 16px; margin-top: 10px; flex-wrap: wrap; }
.field-inline label { margin-right: 6px; font-size: 13px; color: var(--text-secondary); }
.field-hint { margin-top: 6px; font-size: 12px; color: var(--text-secondary); }
</style>
