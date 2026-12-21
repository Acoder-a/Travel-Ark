<template>
  <div>
    <el-card shadow="never" class="panel">
      <div class="toolbar">
        <el-input v-model="query.keyword" placeholder="搜索景点名称 / 城市 / 描述" clearable style="width: 240px" @keyup.enter="search" />
        <el-select v-model="query.city" placeholder="全部城市" clearable style="width: 130px" @change="search">
          <el-option v-for="c in filters.cities" :key="c" :label="c" :value="c" />
        </el-select>
        <el-select v-model="query.category" placeholder="全部分类" clearable style="width: 130px" @change="search">
          <el-option v-for="c in filters.categories" :key="c" :label="c" :value="c" />
        </el-select>
        <el-button type="primary" @click="search">查询</el-button>
        <el-button type="success" @click="openDialog()">+ 新增景点</el-button>
        <el-button type="warning" plain @click="syncDialog = true">百度地图同步城市景点</el-button>
      </div>

      <el-table v-loading="loading" :data="items" stripe border style="margin-top: 14px">
        <el-table-column prop="city" label="城市" width="84" />
        <el-table-column prop="name" label="景点名称" min-width="170" />
        <el-table-column prop="category" label="分类" width="100">
          <template #default="{ row }"><el-tag size="small">{{ row.category }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="ticket_price" label="门票(元)" width="88">
          <template #default="{ row }">{{ row.ticket_price > 0 ? `¥${row.ticket_price}` : '免费' }}</template>
        </el-table-column>
        <el-table-column prop="rating" label="评分" width="70" />
        <el-table-column prop="hot_score" label="热度分" width="84" />
        <el-table-column prop="ai_recommend_reason" label="AI 推荐语" min-width="240" show-overflow-tooltip />
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" :loading="aiBusyId === row.id" @click="genAi(row)">AI推荐语</el-button>
            <el-button link type="success" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="query.page"
          v-model:page-size="query.page_size"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="load"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑旅游景点' : '新增旅游景点'" width="560px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="景点名称"><el-input v-model="form.name" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="所属城市"><el-input v-model="form.city" /></el-form-item></el-col>
          <el-col :span="12">
            <el-form-item label="分类">
              <el-select v-model="form.category" style="width: 100%">
                <el-option v-for="c in ['自然风光','人文历史','美食街区','亲子休闲','网红打卡']" :key="c" :label="c" :value="c" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item label="门票价格"><el-input-number v-model="form.ticket_price" :min="0" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="评分"><el-input-number v-model="form.rating" :min="1" :max="5" :step="0.1" style="width: 100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="开放时间"><el-input v-model="form.open_hours" /></el-form-item>
        <el-form-item label="详细地址"><el-input v-model="form.address" /></el-form-item>
        <el-form-item label="景点简介"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="AI 推荐语"><el-input v-model="form.ai_recommend_reason" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="syncDialog" title="从百度地图实时同步城市热门景点" width="420px">
      <el-input v-model="syncCity" placeholder="输入任意国内城市，如：大连、威海、洛阳、扬州" />
      <template #footer>
        <el-button @click="syncDialog = false">取消</el-button>
        <el-button type="primary" :loading="syncing" @click="doSync">立即同步</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api/http'

const loading = ref(false)
const items = ref([])
const total = ref(0)
const filters = reactive({ cities: [], categories: [] })
const query = reactive({ keyword: '', city: '', category: '', page: 1, page_size: 12 })

const dialogVisible = ref(false)
const form = reactive({
  id: null, name: '', city: '', category: '自然风光', address: '',
  ticket_price: 0, open_hours: '08:30-17:30', rating: 4.8, description: '', ai_recommend_reason: '', status: 1,
})
const aiBusyId = ref(null)
const syncDialog = ref(false)
const syncCity = ref('大连')
const syncing = ref(false)

async function loadFilters() {
  const data = await http.get('/spots/filters')
  filters.cities = data.cities
  filters.categories = data.categories
}

async function load() {
  loading.value = true
  try {
    const data = await http.get('/spots', { params: query })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  query.page = 1
  load()
}

function openDialog(row) {
  Object.assign(form, row || {
    id: null, name: '', city: '', category: '自然风光', address: '',
    ticket_price: 0, open_hours: '08:30-17:30', rating: 4.8, description: '', ai_recommend_reason: '', status: 1,
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.name || !form.city) return ElMessage.warning('请填写景点名称和城市')
  if (form.id) {
    await http.put(`/spots/${form.id}`, form)
    ElMessage.success('更新成功')
  } else {
    await http.post('/spots', form)
    ElMessage.success('新增成功')
  }
  dialogVisible.value = false
  loadFilters()
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除景点「${row.name}」吗？`, '提示', { type: 'warning' })
  await http.delete(`/spots/${row.id}`)
  ElMessage.success('已删除')
  load()
}

async function genAi(row) {
  aiBusyId.value = row.id
  try {
    const updated = await http.post(`/spots/${row.id}/ai-recommend`)
    row.ai_recommend_reason = updated.ai_recommend_reason
    ElMessage.success('已生成最新 AI 推荐语')
  } finally {
    aiBusyId.value = null
  }
}

async function doSync() {
  if (!syncCity.value.trim()) return
  syncing.value = true
  try {
    const res = await http.post('/spots/sync-poi', { city: syncCity.value.trim() })
    ElMessage.success(`同步完成：检索 ${res.fetched} 个，新入库 ${res.added} 个景点`)
    syncDialog.value = false
    loadFilters()
    load()
  } finally {
    syncing.value = false
  }
}

onMounted(() => {
  loadFilters()
  load()
})
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>
