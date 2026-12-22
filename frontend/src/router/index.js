import { createRouter, createWebHistory } from 'vue-router'

import AdminLayout from '../layout/AdminLayout.vue'
import ClientLayout from '../layout/ClientLayout.vue'
import Login from '../views/Login.vue'

// 管理员后台视图
import Dashboard from '../views/Dashboard.vue'
import Spots from '../views/Spots.vue'
import Ranking from '../views/Ranking.vue'
import Advice from '../views/Advice.vue'
import Shares from '../views/Shares.vue'
import Users from '../views/Users.vue'

// 普通用户文旅门户视图
import ClientHome from '../views/client/ClientHome.vue'
import SpotExplore from '../views/client/SpotExplore.vue'
import SpotDetail from '../views/client/SpotDetail.vue'
import ClientRanking from '../views/client/ClientRanking.vue'
import ClientShares from '../views/client/ClientShares.vue'
import ClientProfile from '../views/client/ClientProfile.vue'

function getCurrentUser() {
  try {
    return JSON.parse(localStorage.getItem('travel_user') || '{}')
  } catch {
    return {}
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: Login },
    {
      path: '/',
      redirect: () => {
        const user = getCurrentUser()
        return user?.role === 'ADMIN' ? '/admin/dashboard' : '/explore/home'
      },
    },
    // 普通用户 C 端文旅门户
    {
      path: '/explore',
      component: ClientLayout,
      redirect: '/explore/home',
      children: [
        { path: 'home', name: 'ClientHome', component: ClientHome, meta: { title: '发现首页' } },
        { path: 'spots', name: 'SpotExplore', component: SpotExplore, meta: { title: '景点与3D导览' } },
        { path: 'spots/:id', name: 'SpotDetail', component: SpotDetail, meta: { title: '景区3D路线与攻略' } },
        { path: 'ranking', name: 'ClientRanking', component: ClientRanking, meta: { title: '热门口碑榜' } },
        { path: 'advice', name: 'ClientAdvice', component: Advice, meta: { title: '智能行程规划' } },
        { path: 'shares', name: 'ClientShares', component: ClientShares, meta: { title: '游记社区' } },
        { path: 'profile', name: 'ClientProfile', component: ClientProfile, meta: { title: '我的旅行空间' } },
      ],
    },
    // 管理员 B 端运营后台
    {
      path: '/admin',
      component: AdminLayout,
      redirect: '/admin/dashboard',
      meta: { requiresAdmin: true },
      children: [
        { path: 'dashboard', name: 'AdminDashboard', component: Dashboard, meta: { title: '运营数据大屏', requiresAdmin: true } },
        { path: 'spots', name: 'AdminSpots', component: Spots, meta: { title: '景点信息管理', requiresAdmin: true } },
        { path: 'ranking', name: 'AdminRanking', component: Ranking, meta: { title: '热门榜单管理', requiresAdmin: true } },
        { path: 'advice', name: 'AdminAdvice', component: Advice, meta: { title: '行程方案管理', requiresAdmin: true } },
        { path: 'shares', name: 'AdminShares', component: Shares, meta: { title: '游记审核管理', requiresAdmin: true } },
        { path: 'users', name: 'AdminUsers', component: Users, meta: { title: '用户权限管理', requiresAdmin: true } },
      ],
    },
    // 兼容旧路径
    { path: '/dashboard', redirect: '/admin/dashboard' },
    { path: '/spots', redirect: '/explore/spots' },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('travel_token')
  const user = getCurrentUser()
  const isAdmin = user?.role === 'ADMIN'

  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next(isAdmin ? '/admin/dashboard' : '/explore/home')
  } else if (to.meta?.requiresAdmin && !isAdmin) {
    next('/explore/home')
  } else {
    next()
  }
})

export default router
