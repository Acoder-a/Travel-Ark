<template>
  <div class="login-page">
    <div class="login-card">
      <div class="logo-row">
        <div class="logo-dot">舟</div>
        <div>
          <h1>智旅方舟 · Travel Ark</h1>
          <p>130+ 热门景区实景导览 · 百度地图 MCP 实时路网与天气 · 机票高铁与智能行程</p>
        </div>
      </div>

      <el-tabs v-model="mode" stretch>
        <el-tab-pane label="账号登录" name="login" />
        <el-tab-pane label="新用户注册" name="register" />
      </el-tabs>

      <el-form :model="form" label-position="top" @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item v-if="mode === 'register'" label="昵称">
          <el-input v-model="form.nickname" placeholder="请输入显示昵称" prefix-icon="Edit" size="large" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            placeholder="请输入密码"
            prefix-icon="Lock"
            size="large"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button type="primary" size="large" :loading="loading" class="submit-btn" @click="submit">
          {{ mode === 'login' ? '立即登录' : '注册并登录' }}
        </el-button>
      </el-form>

      <div class="quick-demo">
        <span>演示账号：</span>
        <el-button link type="primary" @click="fill('admin', 'admin123')">管理员 admin / admin123</el-button>
        <el-button link type="success" @click="fill('traveler', '123456')">普通用户 traveler / 123456</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const router = useRouter()
const mode = ref('login')
const loading = ref(false)
const form = reactive({ username: 'admin', password: 'admin123', nickname: '' })

function fill(u, p) {
  mode.value = 'login'
  form.username = u
  form.password = p
}

async function submit() {
  if (!form.username.trim() || !form.password.trim()) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  loading.value = true
  try {
    const url = mode.value === 'login' ? '/auth/login' : '/auth/register'
    const res = await http.post(url, form)
    localStorage.setItem('travel_token', res.token)
    localStorage.setItem('travel_user', JSON.stringify(res.user))
    ElMessage.success(mode.value === 'login' ? '登录成功，欢迎回来！' : '注册成功！')
    router.push(res.user?.role === 'ADMIN' ? '/admin/dashboard' : '/explore/home')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at top left, #1e3a8a, #0f172a 60%, #020617);
  padding: 20px;
}
.login-card {
  width: 440px;
  background: #ffffff;
  border-radius: 20px;
  padding: 32px 34px 26px;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.35);
}
.logo-row { display: flex; align-items: center; gap: 14px; margin-bottom: 20px; }
.logo-dot {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: linear-gradient(135deg, #2563eb, #06b6d4);
  color: #fff;
  font-size: 22px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.logo-row h1 { margin: 0; font-size: 20px; color: #0f172a; }
.logo-row p { margin: 4px 0 0; font-size: 12px; color: #64748b; }
.submit-btn { width: 100%; margin-top: 8px; border-radius: 10px; font-weight: 600; }
.quick-demo {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;
  font-size: 12px;
  color: #64748b;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
</style>
