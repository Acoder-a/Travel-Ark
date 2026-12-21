import { createRouter, createWebHistory } from 'vue-router'

import AdminLayout from '../layout/AdminLayout.vue'
import Login from '../views/Login.vue'
import Dashboard from '../views/Dashboard.vue'
import Spots from '../views/Spots.vue'
import Ranking from '../views/Ranking.vue'
import Advice from '../views/Advice.vue'
import Shares from '../views/Shares.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: Login },
    {
      path: '/',
      component: AdminLayout,
      redirect: '/dashboard',
      children: [
        { path: 'dashboard', name: 'Dashboard', component: Dashboard, meta: { title: '数据分析大屏' } },
        { path: 'spots', name: 'Spots', component: Spots, meta: { title: '景点推荐管理' } },
        { path: 'ranking', name: 'Ranking', component: Ranking, meta: { title: '热门景点排行' } },
        { path: 'advice', name: 'Advice', component: Advice, meta: { title: 'AI 旅游建议' } },
        { path: 'shares', name: 'Shares', component: Shares, meta: { title: '旅游分享管理' } },
      ],
    },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('travel_token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
