<template>
  <div class="profile-page" v-loading="loading">
    <section class="profile-banner">
      <div class="user-left">
        <div class="big-avatar">{{ (overview.user?.nickname || '旅')[0] }}</div>
        <div>
          <h2>{{ overview.user?.nickname || overview.user?.username }}</h2>
          <p>个人旅行空间 · 收藏心仪景区、记录打卡足迹与专属行程</p>
        </div>
      </div>
      <div class="stat-row">
        <div class="st-box"><strong>{{ overview.favorites?.length || 0 }}</strong><span>收藏景点</span></div>
        <div class="st-box"><strong>{{ overview.checkins?.length || 0 }}</strong><span>打卡足迹</span></div>
        <div class="st-box"><strong>{{ overview.plans?.length || 0 }}</strong><span>行程方案</span></div>
        <div class="st-box"><strong>{{ overview.shares?.length || 0 }}</strong><span>我的游记</span></div>
      </div>
    </section>

    <el-card shadow="never" class="tabs-card">
      <el-tabs v-model="activeTab">
        <el-tab-pane :label="`我的收藏 (${overview.favorites?.length || 0})`" name="favorites">
          <div v-if="!overview.favorites?.length" class="empty-box">
            还没有收藏景点，去 <el-button link type="primary" @click="router.push('/explore/spots')">景点探索</el-button> 逛逛吧！
          </div>
          <div class="fav-grid">
            <div v-for="s in overview.favorites" :key="s.id" class="fav-card" @click="router.push(`/explore/spots/${s.id}`)">
              <div class="fav-top">
                <el-tag size="small">{{ s.city }}</el-tag>
                <span class="fav-price">{{ s.ticket_price === 0 ? '免费' : `¥${s.ticket_price}` }}</span>
              </div>
              <h4>{{ s.name }}</h4>
              <p>{{ s.description }}</p>
              <div class="fav-foot">★ {{ s.rating }} · 进入手绘导览 →</div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`打卡足迹 (${overview.checkins?.length || 0})`" name="checkins">
          <div v-if="!overview.checkins?.length" class="empty-box">还没有打卡记录，点开任意景点即可留下足迹。</div>
          <el-timeline v-else>
            <el-timeline-item
              v-for="c in overview.checkins"
              :key="c.id"
              :timestamp="c.created_at?.slice(0, 16).replace('T', ' ')"
              type="primary"
            >
              <div class="checkin-card" @click="router.push(`/explore/spots/${c.spot_id}`)">
                <strong>{{ c.city }} · {{ c.spot_name }}</strong>
                <p>{{ c.note }}</p>
              </div>
            </el-timeline-item>
          </el-timeline>
        </el-tab-pane>

        <el-tab-pane :label="`我的行程方案 (${overview.plans?.length || 0})`" name="plans">
          <div v-if="!overview.plans?.length" class="empty-box">
            还没有生成过行程，去 <el-button link type="primary" @click="router.push('/explore/advice')">智能行程规划</el-button> 试试！
          </div>
          <div v-for="p in overview.plans" :key="p.id" class="plan-item">
            <div class="plan-head">
              <strong>{{ p.destination }} {{ p.days }}天{{ p.people }}人游（预算 ¥{{ p.budget }}）</strong>
              <small>{{ p.created_at?.slice(0, 10) }}</small>
            </div>
            <p>{{ p.summary }}</p>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`我的游记 (${overview.shares?.length || 0})`" name="shares">
          <div v-if="!overview.shares?.length" class="empty-box">
            还没有发布过游记，去 <el-button link type="primary" @click="router.push('/explore/shares')">游记社区</el-button> 分享你的旅途见闻吧！
          </div>
          <div v-for="sh in overview.shares" :key="sh.id" class="my-share-item">
            <div class="plan-head">
              <strong>{{ sh.title }}</strong>
              <el-tag
                size="small"
                :type="sh.audit_status === 'APPROVED' ? 'success' : sh.audit_status === 'REJECTED' ? 'danger' : 'warning'"
              >
                {{ sh.audit_status === 'APPROVED' ? '已发布' : sh.audit_status === 'REJECTED' ? '未通过' : '审核中' }}
              </el-tag>
            </div>
            <p>{{ sh.ai_summary || sh.content }}</p>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../../api/http'

const router = useRouter()
const loading = ref(false)
const activeTab = ref('favorites')
const overview = ref({})

onMounted(async () => {
  loading.value = true
  try {
    overview.value = await http.get('/me/overview')
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.profile-page { display: flex; flex-direction: column; gap: 20px; }
.profile-banner {
  border-radius: 20px;
  padding: 26px 32px;
  background: linear-gradient(135deg, #1e293b, #2563eb);
  color: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 18px;
}
.user-left { display: flex; align-items: center; gap: 16px; }
.big-avatar {
  width: 60px;
  height: 60px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.22);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  font-weight: 800;
}
.user-left h2 { margin: 0 0 4px; font-size: 22px; }
.user-left p { margin: 0; font-size: 13px; color: rgba(255, 255, 255, 0.82); }
.stat-row { display: flex; gap: 14px; flex-wrap: wrap; }
.st-box {
  background: rgba(255, 255, 255, 0.15);
  border-radius: 14px;
  padding: 12px 18px;
  text-align: center;
  min-width: 78px;
}
.st-box strong { display: block; font-size: 22px; }
.st-box span { font-size: 12px; color: rgba(255, 255, 255, 0.85); }

.tabs-card { border-radius: 16px; border: 1px solid #e2e8f0; }
.empty-box { text-align: center; color: #94a3b8; padding: 36px 0; font-size: 14px; }

.fav-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }
.fav-card {
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px;
  cursor: pointer;
  transition: all 0.2s;
}
.fav-card:hover { border-color: #3b82f6; background: #f8fafc; }
.fav-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.fav-price { font-weight: 700; color: #ea580c; font-size: 14px; }
.fav-card h4 { margin: 0 0 6px; font-size: 15px; color: #0f172a; }
.fav-card p { margin: 0 0 10px; font-size: 12px; color: #64748b; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.fav-foot { font-size: 12px; color: #2563eb; font-weight: 600; }

.checkin-card {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 10px 14px;
  cursor: pointer;
}
.checkin-card p { margin: 4px 0 0; font-size: 13px; color: #475569; }

.plan-item, .my-share-item {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 12px;
}
.plan-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.plan-item p, .my-share-item p { margin: 0; font-size: 13px; color: #475569; line-height: 1.6; }
</style>
