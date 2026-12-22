import { createRouter, createWebHistory } from 'vue-router'

import AdminLayout from '../layout/AdminLayout.vue'
import ClientLayout from '../layout/ClientLayout.vue'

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
    { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
    {
      path: '/',
      redirect: () => {
        const user = getCurrentUser()
        return user?.role === 'ADMIN' ? '/admin/dashboard' : '/explore/home'
      },
    },
    // 普通用户 C 端文旅门户（路由懒加载分包）
    {
      path: '/explore',
      component: ClientLayout,
      redirect: '/explore/home',
      children: [
        { path: 'home', name: 'ClientHome', component: () => import('../views/client/ClientHome.vue'), meta: { title: '发现首页' } },
        { path: 'spots', name: 'SpotExplore', component: () => import('../views/client/SpotExplore.vue'), meta: { title: '景点与实景导览' } },
        { path: 'spots/:id', name: 'SpotDetail', component: () => import('../views/client/SpotDetail.vue'), meta: { title: '景区实景路线与攻略' } },
        { path: 'ranking', name: 'ClientRanking', component: () => import('../views/client/ClientRanking.vue'), meta: { title: '热门口碑榜' } },
        { path: 'advice', name: 'ClientAdvice', component: () => import('../views/Advice.vue'), meta: { title: '智能行程规划' } },
        { path: 'shares', name: 'ClientShares', component: () => import('../views/client/ClientShares.vue'), meta: { title: '游记社区' } },
        { path: 'profile', name: 'ClientProfile', component: () => import('../views/client/ClientProfile.vue'), meta: { title: '我的旅行空间' } },
      ],
    },
    // 管理员 B 端运营后台（路由懒加载分包）
    {
      path: '/admin',
      component: AdminLayout,
      redirect: '/admin/dashboard',
      meta: { requiresAdmin: true },
      children: [
        { path: 'dashboard', name: 'AdminDashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '运营数据大屏', requiresAdmin: true } },
        { path: 'spots', name: 'AdminSpots', component: () => import('../views/Spots.vue'), meta: { title: '景点信息管理', requiresAdmin: true } },
        { path: 'ranking', name: 'AdminRanking', component: () => import('../views/Ranking.vue'), meta: { title: '热门榜单管理', requiresAdmin: true } },
        { path: 'advice', name: 'AdminAdvice', component: () => import('../views/Advice.vue'), meta: { title: '行程方案管理', requiresAdmin: true } },
        { path: 'shares', name: 'AdminShares', component: () => import('../views/Shares.vue'), meta: { title: '游记审核管理', requiresAdmin: true } },
        { path: 'users', name: 'AdminUsers', component: () => import('../views/Users.vue'), meta: { title: '用户权限管理', requiresAdmin: true } },
      ],
    },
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
