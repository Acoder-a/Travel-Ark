<template>
  <el-card shadow="never" class="panel">
    <template #header>
      <div class="head-row">
        <span class="title">用户与权限管理（共 {{ items.length }} 人）</span>
        <el-button size="small" plain @click="load">刷新列表</el-button>
      </div>
    </template>

    <el-table v-loading="loading" :data="items" stripe border>
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column prop="username" label="用户名" width="160" />
      <el-table-column prop="nickname" label="昵称" width="180" />
      <el-table-column label="角色权限" width="120" align="center">
        <template #default="{ row }">
          <el-tag :type="row.role === 'ADMIN' ? 'danger' : 'info'" size="small">
            {{ row.role === 'ADMIN' ? '系统管理员' : '普通用户' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="账号状态" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'" size="small">
            {{ row.status === 1 ? '正常' : '已禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="注册时间" min-width="180">
        <template #default="{ row }">{{ row.created_at?.slice(0, 19).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="管理操作" width="140" align="center">
        <template #default="{ row }">
          <el-button
            v-if="row.id !== currentUserId"
            size="small"
            :type="row.status === 1 ? 'warning' : 'success'"
            plain
            @click="toggleStatus(row)"
          >
            {{ row.status === 1 ? '禁用账号' : '恢复启用' }}
          </el-button>
          <span v-else style="font-size: 12px; color: #94a3b8">当前登录</span>
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const loading = ref(false)
const items = ref([])

const currentUserId = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('travel_user') || '{}').id
  } catch {
    return null
  }
})

async function load() {
  loading.value = true
  try {
    const res = await http.get('/users')
    items.value = res.items || []
  } finally {
    loading.value = false
  }
}

async function toggleStatus(row) {
  const nextStatus = row.status === 1 ? 0 : 1
  await http.patch(`/users/${row.id}/status`, { status: nextStatus })
  row.status = nextStatus
  ElMessage.success(nextStatus === 1 ? '已启用该账号' : '已禁用该账号')
}

onMounted(load)
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.head-row { display: flex; justify-content: space-between; align-items: center; }
.title { font-weight: 700; color: #0f172a; }
</style>
