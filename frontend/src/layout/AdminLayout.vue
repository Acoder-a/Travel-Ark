<template>
  <el-container class="admin-shell">
    <el-aside width="232px" class="sidebar">
      <div class="brand">
        <div class="brand-badge">舟</div>
        <div>
          <div class="brand-title">智旅方舟 · 后台</div>
          <div class="brand-sub">Travel Ark 运营管理中心</div>
        </div>
      </div>
      <el-menu
        :default-active="route.path"
        router
        background-color="transparent"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
        class="side-menu"
      >
        <el-menu-item index="/admin/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <span>运营数据大屏</span>
        </el-menu-item>
        <el-menu-item index="/admin/spots">
          <el-icon><Location /></el-icon>
          <span>景点信息管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/ranking">
          <el-icon><Trophy /></el-icon>
          <span>热门榜单管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/advice">
          <el-icon><MagicStick /></el-icon>
          <span>行程方案管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/shares">
          <el-icon><ChatDotSquare /></el-icon>
          <span>游记审核管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/users">
          <el-icon><User /></el-icon>
          <span>用户权限管理</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div class="topbar-left">
          <span class="page-title">{{ route.meta.title || '运营控制台' }}</span>
        </div>
        <div class="topbar-right">
          <el-button size="small" type="primary" plain round @click="router.push('/explore/home')">
            预览游客端（手绘导览）
          </el-button>
          <el-tag size="small" type="danger" effect="light">管理员</el-tag>
          <span class="nickname">{{ user?.nickname || user?.username }}</span>
          <el-button size="small" plain @click="logout">退出登录</el-button>
        </div>
      </el-header>

      <el-main class="main-body">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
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
.admin-shell { height: 100vh; }
.sidebar {
  background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
  color: #fff;
  display: flex;
  flex-direction: column;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 18px 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.brand-badge {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: linear-gradient(135deg, #38bdf8, #6366f1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 18px;
}
.brand-title { font-weight: 700; font-size: 16px; }
.brand-sub { font-size: 11px; color: #94a3b8; margin-top: 2px; }
.side-menu { border-right: none; padding: 10px 8px; }
.side-menu :deep(.el-menu-item) { border-radius: 10px; margin-bottom: 4px; }
.side-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, #2563eb, #4f46e5);
}
.topbar {
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}
.topbar-left, .topbar-right { display: flex; align-items: center; gap: 12px; }
.page-title { font-size: 18px; font-weight: 700; color: #111827; }
.nickname { font-weight: 600; font-size: 14px; color: #374151; }
.main-body { padding: 20px; overflow-y: auto; background: #f8fafc; }
</style>
