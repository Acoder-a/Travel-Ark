<template>
  <div>
    <el-card shadow="never" class="panel">
      <div class="toolbar">
        <el-input v-model="keyword" placeholder="搜索游记标题 / 内容 / 标签" clearable style="width: 240px" @keyup.enter="load" />
        <el-select v-model="auditStatus" placeholder="全部审核状态" clearable style="width: 150px" @change="load">
          <el-option label="待审核" value="PENDING" />
          <el-option label="已通过" value="APPROVED" />
          <el-option label="已驳回" value="REJECTED" />
        </el-select>
        <el-button type="primary" @click="load">查询</el-button>
        <el-button type="success" @click="postDialog = true">+ 发布旅游分享（AI自动提炼摘要）</el-button>
      </div>

      <el-table v-loading="loading" :data="items" stripe border style="margin-top: 14px">
        <el-table-column prop="title" label="游记标题" min-width="220">
          <template #default="{ row }">
            <el-tag v-if="row.is_pinned" size="small" type="danger" effect="dark" style="margin-right: 6px">置顶</el-tag>
            <strong>{{ row.title }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="author_name" label="作者" width="110" />
        <el-table-column prop="ai_summary" label="AI 自动摘要" min-width="220" show-overflow-tooltip />
        <el-table-column prop="tags" label="标签" width="150" show-overflow-tooltip />
        <el-table-column label="审核状态" width="96">
          <template #default="{ row }">
            <el-tag :type="statusType(row.audit_status)" size="small">{{ statusText(row.audit_status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="点赞/评论" width="100">
          <template #default="{ row }">👍 {{ row.like_count }} · 💬 {{ row.comment_count || 0 }}</template>
        </el-table-column>
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openComments(row)">详情/评论</el-button>
            <el-button link type="success" size="small" @click="audit(row, 'APPROVED')">通过</el-button>
            <el-button link type="warning" size="small" @click="audit(row, 'REJECTED')">驳回</el-button>
            <el-button link type="info" size="small" @click="togglePin(row)">{{ row.is_pinned ? '取消置顶' : '置顶' }}</el-button>
            <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="postDialog" title="发布旅游分享（自动生成 AI 摘要与标签）" width="540px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题"><el-input v-model="form.title" placeholder="例如：青岛3天2晚看海喝原浆攻略" /></el-form-item>
        <el-form-item label="正文"><el-input v-model="form.content" type="textarea" :rows="5" placeholder="写下你的真实行程、拍照机位与避坑建议…" /></el-form-item>
        <el-form-item label="标签"><el-input v-model="form.tags" placeholder="留空将由 AI 自动提炼标签" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="postDialog = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submitShare">发布</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="drawerVisible" :title="current?.title || '游记详情'" size="460px">
      <div v-if="current">
        <el-alert :title="'AI 摘要：' + current.ai_summary" type="success" :closable="false" style="margin-bottom: 12px" />
        <p style="line-height: 1.8; color: #334155">{{ current.content }}</p>
        <div style="margin: 12px 0">
          <el-button size="small" type="primary" plain @click="likeCurrent">👍 点赞 ({{ current.like_count }})</el-button>
        </div>
        <el-divider>评论区 ({{ comments.length }})</el-divider>
        <div style="display: flex; gap: 8px; margin-bottom: 14px">
          <el-input v-model="newComment" placeholder="写一条评论…" @keyup.enter="postComment" />
          <el-button type="primary" @click="postComment">发送</el-button>
        </div>
        <div v-for="c in comments" :key="c.id" class="comment-item">
          <strong>{{ c.author_name }}</strong>
          <p>{{ c.content }}</p>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api/http'

const loading = ref(false)
const items = ref([])
const keyword = ref('')
const auditStatus = ref('')

const postDialog = ref(false)
const posting = ref(false)
const form = reactive({ title: '', content: '', tags: '' })

const drawerVisible = ref(false)
const current = ref(null)
const comments = ref([])
const newComment = ref('')

const statusType = (s) => (s === 'APPROVED' ? 'success' : s === 'REJECTED' ? 'danger' : 'warning')
const statusText = (s) => (s === 'APPROVED' ? '已通过' : s === 'REJECTED' ? '已驳回' : '待审核')

async function load() {
  loading.value = true
  try {
    const data = await http.get('/shares', { params: { keyword: keyword.value, audit_status: auditStatus.value } })
    items.value = data.items
  } finally {
    loading.value = false
  }
}

async function submitShare() {
  if (!form.title.trim() || !form.content.trim()) return ElMessage.warning('请填写标题和正文')
  posting.value = true
  try {
    await http.post('/shares', form)
    ElMessage.success('发布成功，AI 已自动提炼摘要与标签')
    form.title = ''
    form.content = ''
    form.tags = ''
    postDialog.value = false
    load()
  } finally {
    posting.value = false
  }
}

async function audit(row, status) {
  await http.patch(`/shares/${row.id}/audit`, { audit_status: status })
  ElMessage.success('审核状态已更新')
  load()
}

async function togglePin(row) {
  await http.patch(`/shares/${row.id}/pin`, { is_pinned: !row.is_pinned })
  ElMessage.success(row.is_pinned ? '已取消置顶' : '已置顶精华')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除游记「${row.title}」吗？`, '提示', { type: 'warning' })
  await http.delete(`/shares/${row.id}`)
  ElMessage.success('已删除')
  load()
}

async function openComments(row) {
  current.value = row
  drawerVisible.value = true
  const data = await http.get(`/shares/${row.id}/comments`)
  comments.value = data.items
}

async function postComment() {
  if (!newComment.value.trim() || !current.value) return
  const saved = await http.post(`/shares/${current.value.id}/comments`, { content: newComment.value.trim() })
  comments.value.unshift(saved)
  newComment.value = ''
  load()
}

async function likeCurrent() {
  if (!current.value) return
  const res = await http.post(`/shares/${current.value.id}/like`)
  current.value.like_count = res.like_count
}

onMounted(load)
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.toolbar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.comment-item { padding: 10px 12px; background: #f8fafc; border-radius: 10px; margin-bottom: 8px; }
.comment-item p { margin: 4px 0 0; font-size: 13px; color: #475569; }
</style>
