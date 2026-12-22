<template>
  <div class="home-page" v-loading="loading">
    <!-- 顶部文旅发现 Hero -->
    <section class="hero-banner">
      <div class="hero-content">
        <div class="hero-pill">手绘漫画导览图 · 深度游玩攻略</div>
        <h1>探索下一站心动风景</h1>
        <p>
          收录全国 <strong>{{ stats.city_total || 50 }}+</strong> 热门旅游城市、
          <strong>{{ stats.spot_total || 130 }}+</strong> 精选景区，点击任意景点即可交互查看手绘漫画路线图与实用避坑攻略。
        </p>

        <div class="hero-search">
          <el-input
            v-model="searchKeyword"
            size="large"
            placeholder="搜索你想去的城市或景点，如：钟山风景区、故宫、西湖、张家界、北戴河..."
            clearable
            @keyup.enter="goSearch"
          >
            <template #append>
              <el-button type="primary" @click="goSearch">搜索景点</el-button>
            </template>
          </el-input>
        </div>

        <div class="hero-quick-tags">
          <span>热门直达：</span>
          <button v-for="city in ['南京', '北京', '杭州', '成都', '秦皇岛', '西安', '张家界', '敦煌']" :key="city" @click="goCity(city)">
            {{ city }}
          </button>
        </div>
      </div>

      <div class="hero-stats-panel">
        <div class="mini-stat" @click="router.push('/explore/profile')">
          <div class="mini-num">{{ stats.my_favorites || 0 }}</div>
          <div class="mini-label">我收藏的景点</div>
        </div>
        <div class="mini-stat" @click="router.push('/explore/profile')">
          <div class="mini-num">{{ stats.my_checkins || 0 }}</div>
          <div class="mini-label">我的打卡足迹</div>
        </div>
        <div class="mini-stat" @click="router.push('/explore/advice')">
          <div class="mini-num">{{ stats.my_plans || 0 }}</div>
          <div class="mini-label">我的智能行程</div>
        </div>
      </div>
    </section>

    <!-- 主题玩法快捷入口 -->
    <section class="section-block">
      <div class="cat-strip">
        <div
          v-for="cat in categories"
          :key="cat.name"
          class="cat-pill"
          @click="goCategory(cat.name)"
        >
          <span class="cat-title">{{ cat.name }}</span>
          <span class="cat-count">{{ cat.count }} 个景区</span>
        </div>
      </div>
    </section>

    <!-- 精选 3D 立体导览推荐 -->
    <section class="section-block">
      <div class="sec-head">
        <div>
          <h2>必去精选 · 内置手绘漫画路线图</h2>
          <p>点击任意景区卡片，立即打开手绘漫画交互地图查看子景点与多条推荐游览路线</p>
        </div>
        <el-button type="primary" plain round @click="router.push('/explore/spots')">查看全部 {{ stats.spot_total }} 个景点 →</el-button>
      </div>

      <div class="spot-grid">
        <div
          v-for="s in featuredSpots"
          :key="s.id"
          class="spot-card"
          @click="router.push(`/explore/spots/${s.id}`)"
        >
          <div class="spot-cover" :style="getSpotCoverStyle(s)">
            <div class="cover-top">
              <span class="city-badge">{{ s.city }}</span>
              <span class="tag-3d">实景导览</span>
            </div>
            <div class="cover-bottom">
              <span class="cat-badge">{{ s.category }}</span>
              <span class="rating-badge">★ {{ s.rating }}</span>
            </div>
          </div>
          <div class="spot-body">
            <h3>{{ s.name }}</h3>
            <p class="spot-desc">{{ s.description }}</p>
            <div class="spot-foot">
              <span class="price">{{ s.ticket_price === 0 ? '免费开放' : `¥${s.ticket_price}` }}</span>
              <span class="enter-link">看手绘路线与攻略 →</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 热门目的地城市 -->
    <section class="section-block">
      <div class="sec-head">
        <div>
          <h2>热门旅游目的地</h2>
          <p>按城市一键探索当地必去景区与路线</p>
        </div>
      </div>
      <div class="city-grid">
        <div v-for="c in hotCities" :key="c.city" class="city-card" @click="goCity(c.city)">
          <div class="city-card-top">
            <span class="city-name">{{ c.city }}</span>
            <span class="city-cnt">{{ c.count }} 景点</span>
          </div>
          <div class="city-top-spot">人气代表：{{ c.top_spot }}</div>
        </div>
      </div>
    </section>

    <!-- 社区精选游记 -->
    <section class="section-block">
      <div class="sec-head">
        <div>
          <h2>游客实测精选游记</h2>
          <p>真实出行经验与路线避坑分享</p>
        </div>
        <el-button plain round @click="router.push('/explore/shares')">逛游记社区 →</el-button>
      </div>
      <div class="share-grid">
        <div v-for="sh in featuredShares" :key="sh.id" class="share-card" @click="router.push('/explore/shares')">
          <div class="share-meta">
            <el-tag v-if="sh.is_pinned" size="small" type="warning" effect="dark">精华</el-tag>
            <span class="share-spot">{{ sh.spot_city || '旅行' }} · {{ sh.spot_name || '自由行' }}</span>
          </div>
          <h4>{{ sh.title }}</h4>
          <p>{{ sh.ai_summary || sh.content }}</p>
          <div class="share-foot">
            <span>作者：{{ sh.author_name || '旅行者' }}</span>
            <span>👍 {{ sh.like_count }}</span>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../../api/http'
import { getSpotCoverStyle } from '../../utils/spotCover'

const router = useRouter()
const loading = ref(false)
const searchKeyword = ref('')
const stats = ref({})
const featuredSpots = ref([])
const hotCities = ref([])
const categories = ref([])
const featuredShares = ref([])

function coverGradient(cat) {
  const map = {
    自然风光: 'linear-gradient(135deg, #0ea5e9, #10b981)',
    人文历史: 'linear-gradient(135deg, #b45309, #dc2626)',
    网红打卡: 'linear-gradient(135deg, #6366f1, #ec4899)',
    美食街区: 'linear-gradient(135deg, #f97316, #ef4444)',
    亲子休闲: 'linear-gradient(135deg, #06b6d4, #3b82f6)',
  }
  return map[cat] || 'linear-gradient(135deg, #3b82f6, #1d4ed8)'
}

function goSearch() {
  router.push({ path: '/explore/spots', query: { keyword: searchKeyword.value.trim() } })
}
function goCity(city) {
  router.push({ path: '/explore/spots', query: { city } })
}
function goCategory(category) {
  router.push({ path: '/explore/spots', query: { category } })
}

onMounted(async () => {
  loading.value = true
  try {
    const res = await http.get('/client/home')
    stats.value = res.stats || {}
    featuredSpots.value = res.featured_spots || []
    hotCities.value = res.hot_cities || []
    categories.value = res.categories || []
    featuredShares.value = res.featured_shares || []
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.home-page { display: flex; flex-direction: column; gap: 28px; }
.hero-banner {
  border-radius: 22px;
  padding: 36px 40px;
  background: linear-gradient(125deg, #0f172a 0%, #1d4ed8 58%, #0ea5e9 100%);
  color: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 28px;
  flex-wrap: wrap;
  box-shadow: 0 20px 45px rgba(29, 78, 216, 0.22);
}
.hero-content { flex: 1; min-width: 300px; }
.hero-pill {
  display: inline-block;
  padding: 5px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.16);
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 14px;
}
.hero-content h1 { margin: 0 0 10px; font-size: 32px; letter-spacing: 0.5px; }
.hero-content p { margin: 0 0 20px; font-size: 15px; color: rgba(255, 255, 255, 0.88); line-height: 1.6; }
.hero-search { max-width: 600px; }
.hero-quick-tags {
  margin-top: 14px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.8);
}
.hero-quick-tags button {
  border: 1px solid rgba(255, 255, 255, 0.35);
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  padding: 4px 12px;
  border-radius: 999px;
  cursor: pointer;
  font-size: 12px;
}
.hero-quick-tags button:hover { background: rgba(255, 255, 255, 0.26); }

.hero-stats-panel {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.mini-stat {
  background: rgba(255, 255, 255, 0.14);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 16px;
  padding: 16px 18px;
  text-align: center;
  cursor: pointer;
  min-width: 96px;
  transition: transform 0.2s;
}
.mini-stat:hover { transform: translateY(-3px); background: rgba(255, 255, 255, 0.22); }
.mini-num { font-size: 26px; font-weight: 800; }
.mini-label { font-size: 12px; color: rgba(255, 255, 255, 0.85); margin-top: 4px; }

.cat-strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.cat-pill {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  transition: all 0.2s;
}
.cat-pill:hover { border-color: #3b82f6; transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06); }
.cat-title { font-size: 15px; font-weight: 700; color: #0f172a; }
.cat-count { font-size: 12px; color: #64748b; }

.sec-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.sec-head h2 { margin: 0; font-size: 21px; color: #0f172a; }
.sec-head p { margin: 4px 0 0; font-size: 13px; color: #64748b; }

.spot-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 18px; }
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
.spot-card:hover { transform: translateY(-4px); box-shadow: 0 16px 32px rgba(15, 23, 42, 0.1); border-color: #93c5fd; }
.spot-cover {
  height: 112px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  color: #ffffff;
}
.cover-top, .cover-bottom { display: flex; justify-content: space-between; align-items: center; }
.city-badge, .cat-badge {
  background: rgba(15, 23, 42, 0.35);
  backdrop-filter: blur(4px);
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}
.tag-3d {
  background: rgba(255, 255, 255, 0.92);
  color: #1d4ed8;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
}
.rating-badge { font-weight: 800; font-size: 14px; color: #fef08a; }
.spot-body { padding: 14px 16px 16px; flex: 1; display: flex; flex-direction: column; }
.spot-body h3 { margin: 0 0 8px; font-size: 16px; color: #0f172a; }
.spot-desc {
  margin: 0 0 14px;
  font-size: 13px;
  color: #475569;
  line-height: 1.55;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.spot-foot { display: flex; justify-content: space-between; align-items: center; padding-top: 10px; border-top: 1px solid #f1f5f9; }
.price { font-size: 15px; font-weight: 800; color: #ea580c; }
.enter-link { font-size: 12px; font-weight: 700; color: #2563eb; }

.city-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(195px, 1fr)); gap: 12px; }
.city-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.2s;
}
.city-card:hover { border-color: #3b82f6; background: #f8fafc; }
.city-card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.city-name { font-size: 16px; font-weight: 800; color: #0f172a; }
.city-cnt { font-size: 12px; color: #2563eb; font-weight: 600; background: #eff6ff; padding: 2px 8px; border-radius: 999px; }
.city-top-spot { font-size: 12px; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.share-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 16px; }
.share-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 16px 18px;
  cursor: pointer;
  transition: all 0.2s;
}
.share-card:hover { border-color: #93c5fd; transform: translateY(-2px); }
.share-meta { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 12px; color: #64748b; }
.share-card h4 { margin: 0 0 8px; font-size: 15px; color: #0f172a; line-height: 1.4; }
.share-card p {
  margin: 0 0 12px;
  font-size: 13px;
  color: #475569;
  line-height: 1.55;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.share-foot { display: flex; justify-content: space-between; font-size: 12px; color: #64748b; }
</style>
