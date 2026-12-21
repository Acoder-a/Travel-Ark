<template>
  <el-card shadow="never" class="panel">
    <div class="toolbar">
      <el-select v-model="city" placeholder="全国榜单" clearable style="width: 140px" @change="load">
        <el-option v-for="c in cities" :key="c" :label="c" :value="c" />
      </el-select>
      <el-select v-model="category" placeholder="全部分类" clearable style="width: 140px" @change="load">
        <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
      </el-select>
      <el-tag type="info" effect="plain">热度公式 = 评分×20 + 浏览量×0.015 + 收藏量×0.05</el-tag>
    </div>

    <el-table v-loading="loading" :data="items" stripe style="margin-top: 14px">
      <el-table-column label="排名" width="82" align="center">
        <template #default="{ row }">
          <span v-if="row.rank === 1" class="medal gold">🥇 1</span>
          <span v-else-if="row.rank === 2" class="medal silver">🥈 2</span>
          <span v-else-if="row.rank === 3" class="medal bronze">🥉 3</span>
          <span v-else class="rank-num">#{{ row.rank }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="city" label="城市" width="90" />
      <el-table-column prop="name" label="热门景点" min-width="180" />
      <el-table-column prop="category" label="分类" width="100">
        <template #default="{ row }"><el-tag size="small">{{ row.category }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="rating" label="评分" width="76" />
      <el-table-column prop="view_count" label="浏览量" width="96" />
      <el-table-column prop="favorite_count" label="收藏量" width="96" />
      <el-table-column prop="hot_score" label="综合热度" width="110">
        <template #default="{ row }">
          <strong style="color: #ea580c">{{ row.hot_score }}</strong>
        </template>
      </el-table-column>
      <el-table-column label="实时热度演示" width="170">
        <template #default="{ row }">
          <el-button size="small" plain @click="interact(row, 'view')">浏览+10</el-button>
          <el-button size="small" type="warning" plain @click="interact(row, 'favorite')">收藏+5</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const loading = ref(false)
const items = ref([])
const cities = ref([])
const categories = ref([])
const city = ref('')
const category = ref('')

async function load() {
  loading.value = true
  try {
    const data = await http.get('/rankings/spots', { params: { city: city.value, category: category.value, limit: 25 } })
    items.value = data.items
  } finally {
    loading.value = false
  }
}

async function interact(row, action) {
  await http.post(`/spots/${row.id}/interact`, { action })
  ElMessage.success(action === 'favorite' ? '收藏数已增加，榜单已实时重排' : '浏览量已增加')
  load()
}

onMounted(async () => {
  const f = await http.get('/spots/filters')
  cities.value = f.cities
  categories.value = f.categories
  load()
})
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.toolbar { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.medal { font-weight: 800; font-size: 15px; }
.rank-num { color: #64748b; font-weight: 700; }
</style>
