<template>
  <div class="login-stage">
    <!-- 1. 电影感慢速推拉（Ken Burns）多场景诗意风景轮播底图 -->
    <div class="scenic-backdrop">
      <div
        v-for="(scene, idx) in scenes"
        :key="scene.id"
        class="scenic-slide"
        :class="{ active: currentScene === idx }"
        :style="{ backgroundImage: `url(${scene.bg})` }"
      />
      <div class="scenic-tint" :style="{ background: scenes[currentScene].overlay }" />
    </div>

    <!-- 2. 柔光日晕 + 漂浮云层 + 远处飞鸟动态层 -->
    <div class="ambient-layer" aria-hidden="true">
      <div class="sun-glow" />
      <div class="cloud cloud-1" />
      <div class="cloud cloud-2" />
      <div class="cloud cloud-3" />

      <!-- 轻盈掠过的飞鸟剪影 -->
      <svg class="birds-svg" viewBox="0 0 1200 320" preserveAspectRatio="none">
        <g class="bird-flock bird-a" fill="none" stroke="rgba(255,255,255,0.68)" stroke-width="2.2" stroke-linecap="round">
          <path d="M0,12 Q8,2 16,12 Q24,2 32,12" />
          <path d="M44,24 Q50,16 56,24 Q62,16 68,24" />
          <path d="M22,36 Q28,29 34,36 Q40,29 46,36" />
        </g>
        <g class="bird-flock bird-b" fill="none" stroke="rgba(255,255,255,0.52)" stroke-width="1.8" stroke-linecap="round">
          <path d="M0,10 Q6,2 12,10 Q18,2 24,10" />
          <path d="M30,22 Q36,15 42,22 Q48,15 54,22" />
        </g>
      </svg>

      <!-- 底部轻柔流动水波 -->
      <svg class="waves-svg" viewBox="0 0 1440 160" preserveAspectRatio="none">
        <path
          class="wave wave-1"
          d="M0,96 C240,148 480,44 720,96 C960,148 1200,44 1440,96 L1440,160 L0,160 Z"
        />
        <path
          class="wave wave-2"
          d="M0,114 C300,66 600,152 900,104 C1140,66 1320,132 1440,106 L1440,160 L0,160 Z"
        />
      </svg>
    </div>

    <!-- 3. Canvas 轻盈微光花瓣 / 萤火粒子层 -->
    <canvas ref="particleCanvas" class="particle-canvas" />

    <!-- 4. 主体双栏通透内容区 -->
    <div class="login-container">
      <!-- 左侧诗意品牌展示区 -->
      <section class="hero-showcase">
        <div class="brand-badge-row">
          <img src="/logo-light.png" alt="智旅方舟 Logo" class="hero-logo" />
          <div>
            <div class="hero-brand-cn">智旅方舟</div>
            <div class="hero-brand-en">TRAVEL ARK · SMART JOURNEY</div>
          </div>
        </div>

        <h2 class="hero-slogan">
          山河远阔，<br />
          一舟直达心之所向
        </h2>
        <p class="hero-desc">
          融合真实地理实景导览、百度地图官方 MCP 实时路网天气与 AI 智能行程规划，让每一次出发都从容而心动。
        </p>

        <div class="feature-pills">
          <div class="f-pill">
            <span class="f-ico">🗺️</span>
            <div>
              <strong>132+ 全国精选景区</strong>
              <span>实景漫画风与高清卫星航拍一键切换</span>
            </div>
          </div>
          <div class="f-pill">
            <span class="f-ico">🌤️</span>
            <div>
              <strong>实时天气与真实路网</strong>
              <span>百度地图 MCP 逐段测算步行/骑行/驾车耗时</span>
            </div>
          </div>
          <div class="f-pill">
            <span class="f-ico">✈️</span>
            <div>
              <strong>机票高铁与免费托运识别</strong>
              <span>智能比价并自动标注全服务航司 20kg 免费托运</span>
            </div>
          </div>
        </div>

        <!-- 风景氛围手动切换器 -->
        <div class="scene-switcher">
          <span class="sw-label">当前心境画卷：</span>
          <button
            v-for="(s, idx) in scenes"
            :key="s.id"
            type="button"
            class="sw-btn"
            :class="{ active: currentScene === idx }"
            @click="switchScene(idx)"
          >
            {{ s.label }}
          </button>
        </div>
      </section>

      <!-- 右侧磨砂玻璃登录卡片 -->
      <section class="glass-card">
        <div class="card-head">
          <img src="/logo.png" alt="智旅方舟" class="card-logo" />
          <div>
            <h1>欢迎登舟启程</h1>
            <p>登录智旅方舟，开启你的专属智慧旅程</p>
          </div>
        </div>

        <div class="mode-switch">
          <button type="button" :class="{ active: mode === 'login' }" @click="mode = 'login'">账号登录</button>
          <button type="button" :class="{ active: mode === 'register' }" @click="mode = 'register'">新用户注册</button>
        </div>

        <el-form :model="form" label-position="top" class="glass-form" @submit.prevent="submit">
          <el-form-item label="用户名">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              prefix-icon="User"
              size="large"
              clearable
            />
          </el-form-item>

          <el-form-item v-if="mode === 'register'" label="旅人昵称">
            <el-input
              v-model="form.nickname"
              placeholder="给自己起一个好听的昵称"
              prefix-icon="Edit"
              size="large"
              clearable
            />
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

          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="submit-btn"
            @click="submit"
          >
            {{ mode === 'login' ? '立即启程 · 登录系统' : '创建账号 · 立即体验' }}
          </el-button>
        </el-form>

        <div class="quick-demo">
          <span class="demo-title">快捷体验账号</span>
          <div class="demo-btns">
            <button type="button" class="demo-chip tourist" @click="fill('traveler', '123456')">
              🎒 游客端 traveler
            </button>
            <button type="button" class="demo-chip admin" @click="fill('admin', 'admin123')">
              🛡️ 管理员 admin
            </button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const router = useRouter()
const mode = ref('login')
const loading = ref(false)
const form = reactive({ username: 'traveler', password: '123456', nickname: '' })

const scenes = [
  {
    id: 'watertown',
    label: '🏞️ 江南水韵',
    bg: '/maps/map-watertown.jpg',
    overlay: 'linear-gradient(115deg, rgba(6, 24, 44, 0.86) 0%, rgba(9, 58, 82, 0.66) 52%, rgba(10, 20, 36, 0.54) 100%)',
  },
  {
    id: 'coastal',
    label: '🌊 碧海晴空',
    bg: '/maps/map-coastal.jpg',
    overlay: 'linear-gradient(115deg, rgba(5, 28, 56, 0.86) 0%, rgba(7, 72, 118, 0.64) 52%, rgba(10, 20, 36, 0.52) 100%)',
  },
  {
    id: 'mountain',
    label: '⛰️ 青山云海',
    bg: '/maps/map-mountain.jpg',
    overlay: 'linear-gradient(115deg, rgba(6, 32, 26, 0.86) 0%, rgba(11, 74, 58, 0.64) 52%, rgba(10, 20, 36, 0.54) 100%)',
  },
]

const currentScene = ref(0)
let sceneTimer = null

function switchScene(idx) {
  currentScene.value = idx
  resetSceneTimer()
}

function resetSceneTimer() {
  if (sceneTimer) clearInterval(sceneTimer)
  sceneTimer = setInterval(() => {
    currentScene.value = (currentScene.value + 1) % scenes.length
  }, 8500)
}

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
    ElMessage.success(mode.value === 'login' ? '欢迎登舟，祝您旅途愉快！' : '注册成功，开启智慧旅程！')
    router.push(res.user?.role === 'ADMIN' ? '/admin/dashboard' : '/explore/home')
  } finally {
    loading.value = false
  }
}

// 轻盈飘浮的微光 / 花瓣粒子动画（60fps Canvas）
const particleCanvas = ref(null)
let rafId = 0

function startParticles() {
  const canvas = particleCanvas.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  let width = (canvas.width = window.innerWidth)
  let height = (canvas.height = window.innerHeight)

  const onResize = () => {
    width = canvas.width = window.innerWidth
    height = canvas.height = window.innerHeight
  }
  window.addEventListener('resize', onResize)

  const count = 42
  const particles = Array.from({ length: count }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    r: 1.6 + Math.random() * 3.4,
    vx: 0.2 + Math.random() * 0.55,
    vy: -0.18 - Math.random() * 0.45,
    sway: Math.random() * Math.PI * 2,
    swaySpeed: 0.012 + Math.random() * 0.018,
    alpha: 0.22 + Math.random() * 0.5,
    warm: Math.random() > 0.62,
  }))

  const loop = () => {
    rafId = requestAnimationFrame(loop)
    ctx.clearRect(0, 0, width, height)
    for (const p of particles) {
      p.sway += p.swaySpeed
      p.x += p.vx + Math.sin(p.sway) * 0.38
      p.y += p.vy
      if (p.y < -12) {
        p.y = height + 12
        p.x = Math.random() * width
      }
      if (p.x > width + 12) p.x = -12
      if (p.x < -12) p.x = width + 12

      ctx.beginPath()
      const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 2.4)
      if (p.warm) {
        grad.addColorStop(0, `rgba(255, 224, 150, ${p.alpha})`)
        grad.addColorStop(1, 'rgba(255, 224, 150, 0)')
      } else {
        grad.addColorStop(0, `rgba(255, 255, 255, ${p.alpha})`)
        grad.addColorStop(1, 'rgba(255, 255, 255, 0)')
      }
      ctx.fillStyle = grad
      ctx.arc(p.x, p.y, p.r * 2.4, 0, Math.PI * 2)
      ctx.fill()
    }
  }
  loop()

  return () => {
    window.removeEventListener('resize', onResize)
    if (rafId) cancelAnimationFrame(rafId)
  }
}

let cleanupParticles = null

onMounted(() => {
  resetSceneTimer()
  cleanupParticles = startParticles()
})

onBeforeUnmount(() => {
  if (sceneTimer) clearInterval(sceneTimer)
  if (cleanupParticles) cleanupParticles()
})
</script>

<style scoped>
.login-stage {
  position: relative;
  min-height: 100vh;
  width: 100%;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28px;
  box-sizing: border-box;
  background: #0b2239;
}

/* 1. 电影感 Ken Burns 慢速推拉风景底图 */
.scenic-backdrop {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}
.scenic-slide {
  position: absolute;
  inset: -4%;
  background-size: cover;
  background-position: center;
  opacity: 0;
  transform: scale(1.02) translate3d(0, 0, 0);
  transition: opacity 1.8s ease-in-out;
  will-change: transform, opacity;
}
.scenic-slide.active {
  opacity: 1;
  animation: kenBurns 18s ease-in-out infinite alternate;
}
@keyframes kenBurns {
  0% { transform: scale(1.02) translate3d(0, 0, 0); }
  100% { transform: scale(1.13) translate3d(-1.8%, -1.2%, 0); }
}
.scenic-tint {
  position: absolute;
  inset: 0;
  transition: background 1.5s ease;
}

/* 2. 柔光日晕、云层、飞鸟与水波 */
.ambient-layer {
  position: fixed;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  overflow: hidden;
}
.sun-glow {
  position: absolute;
  top: -120px;
  right: 12%;
  width: 480px;
  height: 480px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(254, 240, 138, 0.36) 0%, rgba(251, 146, 60, 0.14) 38%, rgba(255, 255, 255, 0) 72%);
  animation: breatheGlow 7s ease-in-out infinite alternate;
}
@keyframes breatheGlow {
  0% { transform: scale(0.95); opacity: 0.72; }
  100% { transform: scale(1.12); opacity: 1; }
}

.cloud {
  position: absolute;
  border-radius: 999px;
  background: radial-gradient(ellipse at center, rgba(255, 255, 255, 0.32) 0%, rgba(255, 255, 255, 0) 70%);
  filter: blur(12px);
}
.cloud-1 {
  top: 8%;
  left: -18%;
  width: 440px;
  height: 110px;
  animation: driftCloud 34s linear infinite;
}
.cloud-2 {
  top: 22%;
  left: -24%;
  width: 560px;
  height: 130px;
  opacity: 0.75;
  animation: driftCloud 46s linear infinite -16s;
}
.cloud-3 {
  top: 40%;
  left: -14%;
  width: 380px;
  height: 92px;
  opacity: 0.55;
  animation: driftCloud 38s linear infinite -24s;
}
@keyframes driftCloud {
  0% { transform: translateX(0); }
  100% { transform: translateX(135vw); }
}

.birds-svg {
  position: absolute;
  top: 7%;
  left: 0;
  width: 100%;
  height: 240px;
}
.bird-a { animation: flyAcross 26s linear infinite; }
.bird-b { animation: flyAcross 34s linear infinite -12s; }
@keyframes flyAcross {
  0% { transform: translate(-120px, 60px) scale(0.9); opacity: 0; }
  12% { opacity: 0.9; }
  88% { opacity: 0.85; }
  100% { transform: translate(1320px, -28px) scale(1.08); opacity: 0; }
}

.waves-svg {
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 100%;
  height: 120px;
}
.wave-1 {
  fill: rgba(255, 255, 255, 0.11);
  animation: waveSway 9s ease-in-out infinite alternate;
}
.wave-2 {
  fill: rgba(255, 255, 255, 0.17);
  animation: waveSway 12s ease-in-out infinite alternate-reverse;
}
@keyframes waveSway {
  0% { transform: translateX(-2%); }
  100% { transform: translateX(2%); }
}

/* 3. 微光粒子画布 */
.particle-canvas {
  position: fixed;
  inset: 0;
  z-index: 2;
  pointer-events: none;
}

/* 4. 双栏布局 */
.login-container {
  position: relative;
  z-index: 5;
  width: 100%;
  max-width: 1120px;
  display: grid;
  grid-template-columns: 1.15fr 440px;
  gap: 52px;
  align-items: center;
}

/* 左侧诗意品牌区 */
.hero-showcase {
  color: #ffffff;
  text-shadow: 0 3px 18px rgba(2, 8, 23, 0.75);
}
.brand-badge-row {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  padding: 9px 20px 9px 12px;
  border-radius: 999px;
  background: rgba(6, 18, 36, 0.62);
  backdrop-filter: blur(14px);
  border: 1.5px solid rgba(255, 255, 255, 0.35);
  box-shadow: 0 8px 24px rgba(2, 8, 23, 0.35);
  margin-bottom: 24px;
}
.hero-logo {
  width: 44px;
  height: 44px;
  object-fit: contain;
  display: block;
}
.hero-brand-cn { font-size: 21px; font-weight: 900; letter-spacing: 1.5px; line-height: 1.1; color: #ffffff; }
.hero-brand-en { font-size: 10.5px; letter-spacing: 2px; color: #bae6fd; font-weight: 700; margin-top: 3px; }

.hero-slogan {
  margin: 0 0 18px;
  font-size: 44px;
  font-weight: 900;
  line-height: 1.25;
  letter-spacing: 1.5px;
  color: #ffffff;
  text-shadow: 0 4px 24px rgba(2, 8, 23, 0.85), 0 1px 3px rgba(0, 0, 0, 0.6);
}
.hero-desc {
  margin: 0 0 28px;
  font-size: 16px;
  font-weight: 500;
  line-height: 1.78;
  color: #f1f5f9;
  max-width: 520px;
  text-shadow: 0 2px 12px rgba(2, 8, 23, 0.85);
}

.feature-pills {
  display: flex;
  flex-direction: column;
  gap: 13px;
  max-width: 500px;
}
.f-pill {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 13px 18px;
  border-radius: 16px;
  background: rgba(6, 18, 36, 0.58);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.28);
  box-shadow: 0 8px 22px rgba(2, 8, 23, 0.28);
  transition: transform 0.25s ease, background 0.25s ease, border-color 0.25s ease;
}
.f-pill:hover {
  transform: translateX(6px);
  background: rgba(8, 25, 48, 0.72);
  border-color: rgba(125, 211, 252, 0.65);
}
.f-ico { font-size: 25px; flex-shrink: 0; }
.f-pill strong { display: block; font-size: 15px; font-weight: 800; color: #ffffff; letter-spacing: 0.3px; }
.f-pill span { display: block; font-size: 13px; color: #e2e8f0; margin-top: 3px; font-weight: 500; }

.scene-switcher {
  margin-top: 28px;
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 999px;
  background: rgba(6, 18, 36, 0.55);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.24);
}
.sw-label { font-size: 12.5px; font-weight: 700; color: #f8fafc; }
.sw-btn {
  border: 1px solid rgba(255, 255, 255, 0.35);
  background: rgba(255, 255, 255, 0.12);
  color: #ffffff;
  padding: 5px 13px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.22s;
}
.sw-btn:hover { background: rgba(255, 255, 255, 0.28); }
.sw-btn.active {
  background: #ffffff;
  color: #0f172a;
  font-weight: 800;
  border-color: #ffffff;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.3);
}

/* 右侧高对比度通透磨砂玻璃卡片 */
.glass-card {
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  border: 1.5px solid rgba(255, 255, 255, 0.85);
  border-radius: 26px;
  padding: 34px 34px 28px;
  box-shadow: 0 28px 65px rgba(2, 12, 27, 0.48);
}
.card-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 22px;
}
.card-logo {
  width: 52px;
  height: 52px;
  object-fit: contain;
  flex-shrink: 0;
}
.card-head h1 { margin: 0; font-size: 23px; font-weight: 900; color: #0f172a; }
.card-head p { margin: 4px 0 0; font-size: 13px; font-weight: 500; color: #475569; }

.mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  background: #e2e8f0;
  padding: 4px;
  border-radius: 12px;
  margin-bottom: 20px;
}
.mode-switch button {
  border: none;
  background: transparent;
  padding: 9px 0;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 700;
  color: #475569;
  cursor: pointer;
  transition: all 0.2s;
}
.mode-switch button.active {
  background: #ffffff;
  color: #0f172a;
  font-weight: 800;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.12);
}

.glass-form :deep(.el-form-item__label) {
  font-weight: 700;
  font-size: 14px;
  color: #0f172a;
  padding-bottom: 4px;
}
.glass-form :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 0 0 1.5px #cbd5e1 inset;
  background: #ffffff;
}
.glass-form :deep(.el-input__inner) {
  color: #0f172a;
  font-weight: 600;
}
.glass-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px #0284c7 inset;
}

.submit-btn {
  width: 100%;
  height: 44px;
  margin-top: 8px;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.5px;
  background: linear-gradient(135deg, #0284c7 0%, #2563eb 55%, #f97316 100%);
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.32);
  transition: transform 0.2s, box-shadow 0.2s;
}
.submit-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 28px rgba(37, 99, 235, 0.42);
}

.quick-demo {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px dashed #cbd5e1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.demo-title {
  font-size: 12px;
  color: #64748b;
  text-align: center;
}
.demo-btns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.demo-chip {
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #334155;
  padding: 8px 10px;
  border-radius: 10px;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.demo-chip.tourist:hover {
  background: #eff6ff;
  border-color: #38bdf8;
  color: #0369a1;
}
.demo-chip.admin:hover {
  background: #fff7ed;
  border-color: #fb923c;
  color: #c2410c;
}

@media (max-width: 960px) {
  .login-container {
    grid-template-columns: 1fr;
    max-width: 460px;
    gap: 24px;
  }
  .hero-showcase { display: none; }
}
</style>
