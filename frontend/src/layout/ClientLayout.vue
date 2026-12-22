<template>
  <div class="client-shell">
    <header class="client-header">
      <div class="header-inner">
        <div class="brand" @click="router.push('/explore/home')">
          <div class="brand-logo">舟</div>
          <div>
            <div class="brand-name">智旅方舟</div>
            <div class="brand-sub">Travel Ark · 实景导览与行程指南</div>
          </div>
        </div>

        <nav class="nav-links">
          <router-link to="/explore/home" class="nav-item" active-class="active">发现首页</router-link>
          <router-link to="/explore/spots" class="nav-item" active-class="active">景点与手绘导览</router-link>
          <router-link to="/explore/ranking" class="nav-item" active-class="active">口碑榜单</router-link>
          <router-link to="/explore/advice" class="nav-item" active-class="active">智能行程</router-link>
          <router-link to="/explore/shares" class="nav-item" active-class="active">游记社区</router-link>
          <router-link to="/explore/profile" class="nav-item" active-class="active">我的空间</router-link>
        </nav>

        <div class="user-actions">
          <el-button v-if="user?.role === 'ADMIN'" size="small" type="primary" plain round @click="router.push('/admin/dashboard')">
            切换管理后台
          </el-button>
          <div class="user-pill" @click="router.push('/explore/profile')">
            <span class="avatar-dot">{{ (user?.nickname || user?.username || '游')[0] }}</span>
            <span class="user-name">{{ user?.nickname || user?.username }}</span>
          </div>
          <el-button size="small" plain round @click="logout">退出</el-button>
        </div>
      </div>
    </header>

    <main class="client-main">
      <router-view />
    </main>

    <footer class="client-footer">
      智旅方舟（Travel Ark）· 覆盖全国 50+ 热门目的地 · 130+ 景区实景路线导览与智能出行攻略
    </footer>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const user = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('travel_user') || '{}')
  } catch {
    return {}
  }
})

function logout() {
  localStorage.removeItem('travel_token')
  localStorage.removeItem('travel_user')
  router.push('/login')
}
</script>

<style scoped>
.client-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f8fafc;
}
.client-header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid #e2e8f0;
}
.header-inner {
  max-width: 1320px;
  margin: 0 auto;
  height: 64px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  flex-shrink: 0;
}
.brand-logo {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: linear-gradient(135deg, #0ea5e9, #2563eb);
  color: #fff;
  font-size: 18px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.28);
}
.brand-name { font-size: 17px; font-weight: 800; color: #0f172a; line-height: 1.1; }
.brand-sub { font-size: 11px; color: #64748b; margin-top: 2px; }

.nav-links {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.nav-item {
  text-decoration: none;
  color: #475569;
  font-size: 14px;
  font-weight: 600;
  padding: 8px 14px;
  border-radius: 999px;
  transition: all 0.2s;
}
.nav-item:hover { color: #0f172a; background: #f1f5f9; }
.nav-item.active {
  color: #1d4ed8;
  background: #eff6ff;
}

.user-actions { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
.user-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px 4px 5px;
  border-radius: 999px;
  background: #f1f5f9;
  cursor: pointer;
}
.avatar-dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: linear-gradient(135deg, #38bdf8, #6366f1);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.user-name { font-size: 13px; font-weight: 600; color: #334155; }

.client-main {
  flex: 1;
  max-width: 1320px;
  width: 100%;
  margin: 0 auto;
  padding: 24px;
  box-sizing: border-box;
}
.client-footer {
  text-align: center;
  padding: 18px 16px;
  font-size: 12px;
  color: #94a3b8;
  border-top: 1px solid #e2e8f0;
  background: #ffffff;
}
@media print {
  .client-header, .client-footer { display: none !important; }
  .client-main { max-width: 100% !important; padding: 0 !important; }
}
</style>
