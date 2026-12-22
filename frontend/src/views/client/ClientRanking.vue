<template>
  <div class="ranking-page">
    <div class="head-bar">
      <div>
        <h2>全国热门景点口碑榜</h2>
        <p>综合游客真实评分、人气热度与收藏口碑实时排序，点击任意景点直达手绘漫画导览</p>
      </div>
      <div class="filters">
        <el-select v-model="city" placeholder="全国总榜" clearable filterable style="width: 150px" @change="load">
          <el-option v-for="c in cities" :key="c" :label="c" :value="c" />
        </el-select>
        <el-select v-model="category" placeholder="全部主题" clearable style="width: 140px" @change="load">
          <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
        </el-select>
      </div>
    </div>

    <div v-loading="loading">
      <!-- Top 3 领奖台 -->
      <div v-if="items.length >= 3" class="podium-grid">
        <div
          v-for="item in items.slice(0, 3)"
          :key="item.id"
          class="podium-card"
          :class="`rank-${item.rank}`"
          @click="router.push(`/explore/spots/${item.id}`)"
        >
          <div class="medal-badge">
            {{ item.rank === 1 ? '🥇 TOP 1' : item.rank === 2 ? '🥈 TOP 2' : '🥉 TOP 3' }}
          </div>
          <div class="p-city">{{ item.city }} · {{ item.category }}</div>
          <h3>{{ item.name }}</h3>
          <p>{{ item.ai_recommend_reason || item.description }}</p>
          <div class="p-foot">
            <span>★ {{ item.rating }} · 热度 <strong>{{ item.hot_score }}</strong></span>
            <span class="go-3d">手绘路线导览 →</span>
          </div>
        </div>
      </div>

      <!-- 4 ~ 25 名榜单列表 -->
      <div class="rank-list">
        <div
          v-for="item in items.slice(3)"
          :key="item.id"
          class="rank-row"
          @click="router.push(`/explore/spots/${item.id}`)"
        >
          <div class="rank-index">#{{ item.rank }}</div>
          <div class="rank-info">
            <div class="rank-title-row">
              <strong>{{ item.name }}</strong>
              <el-tag size="small" effect="plain">{{ item.city }}</el-tag>
              <el-tag size="small" type="info" effect="light">{{ item.category }}</el-tag>
            </div>
            <div class="rank-desc">{{ item.description }}</div>
          </div>
          <div class="rank-metrics">
            <div class="m-score">★ {{ item.rating }}</div>
            <div class="m-hot">热度 {{ item.hot_score }}</div>
          </div>
          <div class="rank-price">{{ item.ticket_price === 0 ? '免费' : `¥${item.ticket_price}` }}</div>
          <el-button size="small" type="primary" plain round @click.stop="router.push(`/explore/spots/${item.id}`)">
            手绘导览
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../../api/http'

const router = useRouter()
const loading = ref(false)
const items = ref([])
const cities = ref([])
const categories = ref([])
const city = ref('')
const category = ref('')

async function load() {
  loading.value = true
  try {
    const res = await http.get('/rankings/spots', { params: { city: city.value, category: category.value, limit: 25 } })
    items.value = res.items || []
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  const f = await http.get('/spots/filters')
  cities.value = f.cities || []
  categories.value = f.categories || []
  load()
})
</script>

<style scoped>
.ranking-page { display: flex; flex-direction: column; gap: 20px; }
.head-bar {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 18px;
  padding: 20px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
}
.head-bar h2 { margin: 0; font-size: 20px; color: #0f172a; }
.head-bar p { margin: 4px 0 0; font-size: 13px; color: #64748b; }
.filters { display: flex; gap: 10px; }

.podium-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 20px; }
@media (max-width: 900px) { .podium-grid { grid-template-columns: 1fr; } }
.podium-card {
  border-radius: 18px;
  padding: 20px;
  color: #ffffff;
  cursor: pointer;
  transition: transform 0.2s;
  display: flex;
  flex-direction: column;
}
.podium-card:hover { transform: translateY(-4px); }
.rank-1 { background: linear-gradient(135deg, #b45309, #f59e0b); box-shadow: 0 14px 30px rgba(245, 158, 11, 0.28); }
.rank-2 { background: linear-gradient(135deg, #334155, #64748b); }
.rank-3 { background: linear-gradient(135deg, #7c2d12, #ea580c); }
.medal-badge { font-size: 13px; font-weight: 800; background: rgba(255, 255, 255, 0.22); align-self: flex-start; padding: 4px 12px; border-radius: 999px; margin-bottom: 10px; }
.p-city { font-size: 12px; opacity: 0.9; }
.podium-card h3 { margin: 6px 0 8px; font-size: 20px; }
.podium-card p { margin: 0 0 14px; font-size: 13px; opacity: 0.92; line-height: 1.55; flex: 1; }
.p-foot { display: flex; justify-content: space-between; align-items: center; font-size: 13px; border-top: 1px solid rgba(255, 255, 255, 0.24); padding-top: 10px; }
.go-3d { font-weight: 700; }

.rank-list { display: flex; flex-direction: column; gap: 10px; }
.rank-row {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px 18px;
  display: flex;
  align-items: center;
  gap: 16px;
  cursor: pointer;
  transition: all 0.2s;
}
.rank-row:hover { border-color: #93c5fd; background: #f8fafc; }
.rank-index { width: 42px; text-align: center; font-size: 17px; font-weight: 800; color: #64748b; flex-shrink: 0; }
.rank-info { flex: 1; min-width: 0; }
.rank-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 4px; }
.rank-title-row strong { font-size: 15px; color: #0f172a; }
.rank-desc { font-size: 12px; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rank-metrics { text-align: right; min-width: 90px; }
.m-score { font-size: 14px; font-weight: 700; color: #d97706; }
.m-hot { font-size: 12px; color: #64748b; }
.rank-price { font-size: 15px; font-weight: 800; color: #ea580c; min-width: 60px; text-align: right; }
</style>
