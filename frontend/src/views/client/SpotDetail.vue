<template>
  <div class="detail-page" v-loading="loading">
    <div class="breadcrumb-row">
      <el-button plain round size="small" @click="router.push('/explore/spots')">← 返回景点列表</el-button>
      <span class="crumb-info">{{ spot.city }} / {{ spot.category }} / {{ spot.name }}</span>
    </div>

    <!-- 顶部景区信息卡 -->
    <section v-if="spot.id" class="spot-hero">
      <div class="hero-left">
        <div class="hero-tags">
          <el-tag type="primary" effect="dark" round>{{ spot.city }}</el-tag>
          <el-tag type="success" effect="light" round>{{ spot.category }}</el-tag>
          <el-tag type="warning" effect="light" round>评分 ★ {{ spot.rating }}</el-tag>
          <el-tag type="info" effect="plain" round>热度 {{ spot.hot_score }}</el-tag>
        </div>
        <h1>{{ spot.name }}</h1>
        <p class="hero-desc">{{ spot.description }}</p>
        <div class="meta-strip">
          <span>📍 地址：{{ spot.address || '见景区导览' }}</span>
          <span>🕒 开放：{{ spot.open_hours }}</span>
          <span>🎫 门票：<strong>{{ spot.ticket_price === 0 ? '免费开放' : `¥${spot.ticket_price}` }}</strong></span>
        </div>
      </div>

      <div class="hero-actions">
        <el-button
          :type="isFavorited ? 'warning' : 'default'"
          size="large"
          round
          @click="toggleFavorite"
        >
          {{ isFavorited ? '★ 已收藏' : '☆ 收藏景点' }} ({{ spot.favorite_count }})
        </el-button>
        <el-button type="success" size="large" round @click="checkinVisible = true">
          📍 打卡留念
        </el-button>
        <el-button type="primary" size="large" round @click="goPlanCity">
          ✨ 规划{{ spot.city }}行程
        </el-button>
      </div>
    </section>

    <!-- 核心亮点：交互式手绘漫画景区导览地图 -->
    <section v-if="map3d" class="block-section">
      <div class="sec-title-row">
        <div>
          <h2>手绘漫画景区导览与路线图</h2>
          <p>支持自由拖拽平移与滚轮缩放，点击任意手绘漫画景点查看详细介绍与拍照贴士，切换多条游览路线并支持观光车漫游</p>
        </div>
      </div>
      <ScenicComicMap
        :spot-id="spot.id"
        :spot-name="spot.name"
        :map3d="map3d"
        :weather="weather"
        :route-mcp="routeMcp"
      />
    </section>

    <!-- 深度实用游玩攻略 -->
    <section v-if="guide" class="block-section">
      <div class="sec-title-row">
        <div>
          <h2>深度实用游玩攻略</h2>
          <p>行前必看：季节、时长、交通、票务、美食与真实避坑建议</p>
        </div>
      </div>

      <div class="guide-grid">
        <div class="guide-card">
          <div class="g-title">🌤 最佳游览季节</div>
          <p>{{ guide.best_season }}</p>
        </div>
        <div class="guide-card">
          <div class="g-title">⏱ 建议游玩时长</div>
          <p>{{ guide.suggested_duration }}</p>
        </div>
        <div class="guide-card">
          <div class="g-title">🚇 交通到达指南</div>
          <p>{{ guide.transport }}</p>
        </div>
        <div class="guide-card">
          <div class="g-title">🎫 门票与预约贴士</div>
          <p>{{ guide.ticket_tips }}</p>
        </div>
        <div class="guide-card">
          <div class="g-title">🍜 周边地道美食</div>
          <p>{{ guide.food_tips }}</p>
        </div>
        <div class="guide-card highlight-card">
          <div class="g-title">💡 避坑与实用建议</div>
          <ul>
            <li v-for="(tip, idx) in guide.avoid_pitfalls || []" :key="idx">{{ tip }}</li>
          </ul>
        </div>
      </div>
    </section>

    <!-- 我的打卡记录 + 相关游记 + 同城推荐 -->
    <div class="bottom-two-col">
      <section class="panel-box">
        <h3>游客实测游记</h3>
        <div v-if="!relatedShares.length" class="empty-tip">暂无关联游记，去游记社区写下你的第一篇攻略吧！</div>
        <div v-for="sh in relatedShares" :key="sh.id" class="rel-share" @click="router.push('/explore/shares')">
          <div class="rel-title">{{ sh.title }}</div>
          <div class="rel-summary">{{ sh.ai_summary }}</div>
          <div class="rel-meta">{{ sh.author_name }} · 👍 {{ sh.like_count }}</div>
        </div>

        <div v-if="checkins.length" class="my-checkins">
          <h4>我在此景点的打卡足迹</h4>
          <div v-for="c in checkins" :key="c.id" class="checkin-item">
            <span>{{ c.note }}</span>
            <small>{{ c.created_at?.slice(0, 10) }}</small>
          </div>
        </div>
      </section>

      <section class="panel-box">
        <h3>{{ spot.city }}同城联动推荐</h3>
        <div v-if="!nearbySpots.length" class="empty-tip">暂无更多同城景点</div>
        <div
          v-for="ns in nearbySpots"
          :key="ns.id"
          class="nearby-item"
          @click="router.push(`/explore/spots/${ns.id}`)"
        >
          <div>
            <div class="nearby-name">{{ ns.name }}</div>
            <div class="nearby-sub">{{ ns.category }} · ★ {{ ns.rating }}</div>
          </div>
          <div class="nearby-right">
            <span class="nearby-price">{{ ns.ticket_price === 0 ? '免费' : `¥${ns.ticket_price}` }}</span>
            <span class="nearby-go">看手绘地图 →</span>
          </div>
        </div>
      </section>
    </div>

    <!-- 打卡弹窗 -->
    <el-dialog v-model="checkinVisible" title="记录我的旅行打卡足迹" width="440px">
      <el-input
        v-model="checkinNote"
        type="textarea"
        :rows="3"
        placeholder="写一句此刻的心情或游玩小感受..."
      />
      <template #footer>
        <el-button @click="checkinVisible = false">取消</el-button>
        <el-button type="primary" :loading="checkinLoading" @click="submitCheckin">确认打卡</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../api/http'
import ScenicComicMap from '../../components/ScenicComicMap.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const spot = ref({})
const guide = ref(null)
const map3d = ref(null)
const weather = ref(null)
const routeMcp = ref(null)
const isFavorited = ref(false)
const checkins = ref([])
const relatedShares = ref([])
const nearbySpots = ref([])

const checkinVisible = ref(false)
const checkinNote = ref('')
const checkinLoading = ref(false)

async function loadDetail() {
  const id = route.params.id
  if (!id) return
  loading.value = true
  try {
    const res = await http.get(`/spots/${id}/detail`)
    spot.value = res.spot || {}
    guide.value = res.guide || null
    map3d.value = res.map3d || null
    weather.value = res.weather || null
    routeMcp.value = res.route_mcp || null
    isFavorited.value = Boolean(res.is_favorited)
    checkins.value = res.checkins || []
    relatedShares.value = res.related_shares || []
    nearbySpots.value = res.nearby_spots || []
  } finally {
    loading.value = false
  }
}

async function toggleFavorite() {
  const res = await http.post(`/spots/${spot.value.id}/favorite`)
  isFavorited.value = res.is_favorited
  spot.value.favorite_count = res.favorite_count
  ElMessage.success(res.is_favorited ? '已加入我的收藏' : '已取消收藏')
}

async function submitCheckin() {
  checkinLoading.value = true
  try {
    const saved = await http.post(`/spots/${spot.value.id}/checkin`, { note: checkinNote.value })
    checkins.value.unshift(saved)
    checkinNote.value = ''
    checkinVisible.value = false
    ElMessage.success('打卡成功！已收录到你的旅行足迹')
  } finally {
    checkinLoading.value = false
  }
}

function goPlanCity() {
  router.push({ path: '/explore/advice', query: { destination: spot.value.city } })
}

watch(() => route.params.id, () => {
  loadDetail()
})

onMounted(() => {
  loadDetail()
})
</script>

<style scoped>
.detail-page { display: flex; flex-direction: column; gap: 24px; }
.breadcrumb-row { display: flex; align-items: center; gap: 12px; }
.crumb-info { font-size: 13px; color: #64748b; }

.spot-hero {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 20px;
  padding: 24px 28px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}
.hero-left { flex: 1; min-width: 300px; }
.hero-tags { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.spot-hero h1 { margin: 0 0 8px; font-size: 26px; color: #0f172a; }
.hero-desc { margin: 0 0 12px; font-size: 14px; color: #475569; line-height: 1.65; }
.meta-strip { display: flex; flex-wrap: wrap; gap: 18px; font-size: 13px; color: #334155; }
.meta-strip strong { color: #ea580c; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 10px; }

.block-section { display: flex; flex-direction: column; gap: 14px; }
.sec-title-row h2 { margin: 0; font-size: 20px; color: #0f172a; }
.sec-title-row p { margin: 4px 0 0; font-size: 13px; color: #64748b; }

.guide-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 14px; }
.guide-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 16px 18px;
}
.highlight-card { background: #fffbeb; border-color: #fde68a; }
.g-title { font-size: 15px; font-weight: 700; color: #0f172a; margin-bottom: 8px; }
.guide-card p { margin: 0; font-size: 13px; color: #475569; line-height: 1.65; }
.guide-card ul { margin: 0; padding-left: 18px; font-size: 13px; color: #78350f; line-height: 1.7; }

.bottom-two-col { display: grid; grid-template-columns: 1.2fr 1fr; gap: 18px; }
@media (max-width: 900px) { .bottom-two-col { grid-template-columns: 1fr; } }
.panel-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 18px 20px;
}
.panel-box h3 { margin: 0 0 14px; font-size: 17px; color: #0f172a; }
.empty-tip { font-size: 13px; color: #94a3b8; padding: 12px 0; }

.rel-share {
  padding: 12px 0;
  border-bottom: 1px solid #f1f5f9;
  cursor: pointer;
}
.rel-share:last-child { border-bottom: none; }
.rel-title { font-size: 14px; font-weight: 700; color: #0f172a; margin-bottom: 4px; }
.rel-summary { font-size: 12px; color: #475569; margin-bottom: 4px; }
.rel-meta { font-size: 12px; color: #94a3b8; }

.my-checkins { margin-top: 16px; padding-top: 14px; border-top: 1px dashed #e2e8f0; }
.my-checkins h4 { margin: 0 0 8px; font-size: 14px; color: #0f172a; }
.checkin-item {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: #334155;
  padding: 6px 10px;
  background: #f0fdf4;
  border-radius: 8px;
  margin-bottom: 6px;
}

.nearby-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid #f1f5f9;
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.2s;
}
.nearby-item:hover { background: #f8fafc; border-color: #93c5fd; }
.nearby-name { font-size: 14px; font-weight: 700; color: #0f172a; }
.nearby-sub { font-size: 12px; color: #64748b; margin-top: 2px; }
.nearby-right { text-align: right; display: flex; flex-direction: column; gap: 2px; }
.nearby-price { font-size: 14px; font-weight: 700; color: #ea580c; }
.nearby-go { font-size: 12px; color: #2563eb; font-weight: 600; }
</style>
