<template>
  <div class="explore-page">
    <div class="filter-panel">
      <div class="filter-top">
        <div>
          <h2>全国热门景点探索</h2>
          <p>共收录 {{ total }} 个精选景区，每个景点均内置手绘漫画交互路线导览与实用出行攻略</p>
        </div>
        <div class="search-row">
          <el-input
            v-model="query.keyword"
            placeholder="搜景点名称 / 城市 / 特色"
            clearable
            style="width: 240px"
            @keyup.enter="search"
            @clear="search"
          />
          <el-select v-model="query.city" placeholder="全部城市" clearable filterable style="width: 150px" @change="search">
            <el-option v-for="c in cities" :key="c" :label="c" :value="c" />
          </el-select>
          <el-select v-model="query.category" placeholder="全部分类" clearable style="width: 140px" @change="search">
            <el-option v-for="cat in categories" :key="cat" :label="cat" :value="cat" />
          </el-select>
          <el-button type="primary" @click="search">筛选</el-button>
          <el-button plain @click="reset">重置</el-button>
        </div>
      </div>
    </div>

    <div v-loading="loading" class="cards-grid">
      <div
        v-for="s in items"
        :key="s.id"
        class="spot-card"
        @click="router.push(`/explore/spots/${s.id}`)"
      >
        <div class="card-banner" :style="getSpotCoverStyle(s)">
          <div class="banner-row">
            <span class="pill-dark">{{ s.city }} · {{ s.category }}</span>
            <span class="pill-light">实景路线图</span>
          </div>
          <div class="banner-row">
            <span class="open-time">{{ s.open_hours }}</span>
            <span class="score">★ {{ s.rating }}</span>
          </div>
        </div>

        <div class="card-content">
          <h3>{{ s.name }}</h3>
          <p class="desc">{{ s.description }}</p>
          <div v-if="s.ai_recommend_reason" class="tip-line">亮点：{{ s.ai_recommend_reason }}</div>
          <div class="card-footer">
            <div class="price-box">
              <span class="price">{{ s.ticket_price === 0 ? '免费' : `¥${s.ticket_price}` }}</span>
              <span class="hot-text">热度 {{ s.hot_score }}</span>
            </div>
            <el-button size="small" type="primary" round @click.stop="router.push(`/explore/spots/${s.id}`)">
              进入手绘导览
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <div class="pager-bar">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[12, 24, 36]"
        layout="total, sizes, prev, pager, next"
        @change="loadSpots"
      />
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import http from '../../api/http'
import { getSpotCoverStyle } from '../../utils/spotCover'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const items = ref([])
const total = ref(0)
const cities = ref([])
const categories = ref([])

const query = reactive({
  keyword: '',
  city: '',
  category: '',
  status: 1,
  page: 1,
  page_size: 12,
})

function bannerColor(cat) {
  const map = {
    自然风光: 'linear-gradient(135deg, #0284c7, #059669)',
    人文历史: 'linear-gradient(135deg, #9a3412, #dc2626)',
    网红打卡: 'linear-gradient(135deg, #4f46e5, #db2777)',
    美食街区: 'linear-gradient(135deg, #ea580c, #e11d48)',
    亲子休闲: 'linear-gradient(135deg, #0891b2, #2563eb)',
  }
  return map[cat] || 'linear-gradient(135deg, #2563eb, #4f46e5)'
}

async function loadFilters() {
  const res = await http.get('/spots/filters')
  cities.value = res.cities || []
  categories.value = res.categories || []
}

async function loadSpots() {
  loading.value = true
  try {
    const res = await http.get('/spots', { params: query })
    items.value = res.items || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

function search() {
  query.page = 1
  loadSpots()
}

function reset() {
  query.keyword = ''
  query.city = ''
  query.category = ''
  query.page = 1
  loadSpots()
}

function syncFromRoute() {
  query.keyword = String(route.query.keyword || '')
  query.city = String(route.query.city || '')
  query.category = String(route.query.category || '')
  query.page = 1
}

watch(() => route.query, () => {
  syncFromRoute()
  loadSpots()
})

onMounted(async () => {
  syncFromRoute()
  await Promise.all([loadFilters(), loadSpots()])
})
</script>

<style scoped>
.explore-page { display: flex; flex-direction: column; gap: 20px; }
.filter-panel {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 18px;
  padding: 20px 24px;
}
.filter-top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; }
.filter-top h2 { margin: 0; font-size: 20px; color: #0f172a; }
.filter-top p { margin: 4px 0 0; font-size: 13px; color: #64748b; }
.search-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 18px;
  min-height: 240px;
}
.spot-card {
  background: #ffffff;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  cursor: pointer;
  transition: all 0.22s;
  display: flex;
  flex-direction: column;
}
.spot-card:hover { transform: translateY(-4px); box-shadow: 0 16px 30px rgba(15, 23, 42, 0.09); border-color: #93c5fd; }
.card-banner {
  height: 98px;
  padding: 12px 14px;
  color: #fff;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.banner-row { display: flex; justify-content: space-between; align-items: center; }
.pill-dark { background: rgba(15, 23, 42, 0.38); padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.pill-light { background: rgba(255, 255, 255, 0.92); color: #1d4ed8; padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 800; }
.open-time { font-size: 12px; opacity: 0.92; }
.score { font-weight: 800; color: #fef08a; }

.card-content { padding: 14px 16px 16px; flex: 1; display: flex; flex-direction: column; }
.card-content h3 { margin: 0 0 8px; font-size: 16px; color: #0f172a; }
.desc {
  margin: 0 0 10px;
  font-size: 13px;
  color: #475569;
  line-height: 1.55;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.tip-line {
  background: #f0f9ff;
  color: #0369a1;
  font-size: 12px;
  padding: 6px 10px;
  border-radius: 8px;
  margin-bottom: 12px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
}
.price-box { display: flex; align-items: baseline; gap: 8px; }
.price { font-size: 17px; font-weight: 800; color: #ea580c; }
.hot-text { font-size: 12px; color: #94a3b8; }

.pager-bar { display: flex; justify-content: center; padding: 8px 0 16px; }
</style>
