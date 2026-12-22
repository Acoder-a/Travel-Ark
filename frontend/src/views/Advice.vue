<template>
  <el-row :gutter="16" class="advice-page">
    <el-col :xs="24" :lg="9" class="no-print">
      <el-card shadow="never" class="panel">
        <template #header><span class="card-h">AI 旅游建议与逐日行程规划</span></template>
        <el-form :model="form" label-position="top">
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="出发城市">
                <el-input v-model="form.origin" placeholder="如：北京、秦皇岛、上海" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="目的地城市">
                <el-input v-model="form.destination" placeholder="如：三亚、南京、成都、杭州" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="出发日期">
                <el-date-picker
                  v-model="form.departure_date"
                  type="date"
                  value-format="YYYY-MM-DD"
                  placeholder="选择出发日期"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="跨城交通偏好">
                <el-select v-model="form.transport_mode" style="width: 100%">
                  <el-option label="智能对比（机票+高铁）" value="智能推荐" />
                  <el-option label="高铁 / 动车优先" value="高铁/火车" />
                  <el-option label="飞机优先" value="飞机优先" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="12">
            <el-col :span="8"><el-form-item label="天数"><el-input-number v-model="form.days" :min="1" :max="7" style="width: 100%" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="人数"><el-input-number v-model="form.people" :min="1" :max="12" style="width: 100%" /></el-form-item></el-col>
            <el-col :span="8"><el-form-item label="总预算(元)"><el-input-number v-model="form.budget" :min="500" :step="500" style="width: 100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="出行偏好">
            <el-checkbox-group v-model="form.preferences">
              <el-checkbox label="自然风光" />
              <el-checkbox label="人文历史" />
              <el-checkbox label="美食街区" />
              <el-checkbox label="亲子休闲" />
              <el-checkbox label="网红打卡" />
            </el-checkbox-group>
          </el-form-item>
          <el-button type="primary" size="large" :loading="generating" style="width: 100%" @click="generate">
            ✨ 一键生成行程、机票高铁与五维预算
          </el-button>
        </el-form>

        <el-divider>历史规划记录 ({{ history.length }})</el-divider>
        <div class="history-list">
          <div
            v-for="item in history"
            :key="item.id"
            class="history-item"
            :class="{ active: active?.id === item.id }"
            @click="active = item"
          >
            <div>
              <strong>
                <template v-if="item.plan?.origin">{{ item.plan.origin }} → </template>{{ item.destination }} {{ item.days }}日游
              </strong>
              <div class="sub">{{ item.people }}人 · 预算¥{{ item.budget }}</div>
            </div>
            <el-button link type="danger" size="small" @click.stop="remove(item)">删除</el-button>
          </div>
        </div>
      </el-card>
    </el-col>

    <el-col :xs="24" :lg="15" class="print-area">
      <el-card shadow="never" class="panel" v-if="active">
        <template #header>
          <div class="row-between">
            <span class="card-h">
              <template v-if="active.plan?.origin">{{ active.plan.origin }} → </template>
              {{ active.destination }} {{ active.days }}天{{ active.people }}人 · 行程方案
            </span>
            <div class="header-actions no-print">
              <el-button size="small" type="primary" plain round @click="printItinerary">🖨️ 打印 / 导出 PDF</el-button>
              <el-tag type="success">智能推荐行程</el-tag>
            </div>
          </div>
        </template>
        <el-alert :title="active.summary" type="info" :closable="false" show-icon style="margin-bottom: 14px" />

        <!-- 目的地实时天气 -->
        <div v-if="active.plan?.weather" class="weather-banner">
          <div class="wb-now">
            <strong>🌤 {{ active.plan.weather.city || active.destination }} 实时天气：{{ active.plan.weather.text }} {{ active.plan.weather.temp }}°C</strong>
            <span>湿度 {{ active.plan.weather.rh }}% · {{ active.plan.weather.wind_dir }}{{ active.plan.weather.wind_class }}</span>
          </div>
          <div v-if="active.plan.weather.forecasts?.length" class="wb-days">
            <span v-for="(f, i) in active.plan.weather.forecasts.slice(0, 4)" :key="i" class="wb-chip">
              {{ i === 0 ? '今天' : f.week }} {{ f.text_day }} {{ f.low }}~{{ f.high }}°C
            </span>
          </div>
        </div>

        <!-- 跨城大交通（机票 / 高铁车次 & 免费托运行李政策） -->
        <div v-if="active.plan?.intercity" class="intercity-box">
          <div class="ic-head">
            <div class="section-title">
              ✈️ 跨城交通方案与免费托运行李（{{ active.plan.intercity.origin }} → {{ active.plan.intercity.destination }} · {{ active.plan.intercity.departure_date }}）
            </div>
            <el-tag size="small" type="primary" effect="plain">{{ active.plan.intercity.transport_mode }}</el-tag>
          </div>

          <div v-if="active.plan.intercity.options?.length" class="ic-list">
            <div v-for="(opt, idx) in active.plan.intercity.options" :key="idx" class="ic-card">
              <div class="ic-left">
                <div class="ic-title-row">
                  <el-tag size="small" :type="opt.mode === 'flight' ? 'primary' : 'success'" effect="dark">
                    {{ opt.mode === 'flight' ? '✈️ 飞机' : '🚄 高铁/火车' }}
                  </el-tag>
                  <strong>{{ opt.code }}</strong>
                  <span class="ic-carrier">{{ opt.carrier }}</span>
                  <el-tag
                    size="small"
                    :type="opt.baggage?.free_checked ? 'success' : 'warning'"
                    effect="light"
                  >
                    {{ opt.baggage?.free_checked ? '✅ ' : '⚠️ ' }}{{ opt.baggage?.badge }}
                  </el-tag>
                </div>
                <div class="ic-route-row">
                  <span>{{ opt.departure_station }} <small v-if="opt.departure_time">({{ opt.departure_time }})</small></span>
                  <span class="ic-arrow">—— 约 {{ formatDuration(opt.duration_min) }} ——→</span>
                  <span>{{ opt.arrive_station }} <small v-if="opt.arrive_time">({{ opt.arrive_time }})</small></span>
                </div>
                <div v-if="opt.baggage?.detail" class="ic-baggage-tip">
                  🧳 {{ opt.baggage.detail }}
                </div>
              </div>
              <div class="ic-price">
                <strong v-if="opt.price !== null && opt.price !== undefined">¥{{ opt.price }}</strong>
                <strong v-else class="ic-tbd">实时查价</strong>
                <small>参考单程/人</small>
              </div>
            </div>
          </div>
          <div v-else class="ic-empty">
            暂未检索到直达跨城班次，建议在 12306 或航司官方 App 查询中转方案。
          </div>

          <div v-if="active.plan.intercity.baggage_guide" class="ic-footnote">
            {{ active.plan.intercity.baggage_guide }}
          </div>
        </div>

        <div v-if="active.plan?.budget" class="budget-box">
          <div class="section-title">五维预算分配（总计 ¥{{ active.plan.budget.total }} · 日均 ¥{{ active.plan.budget.per_day }}）</div>
          <el-row :gutter="10" style="margin-top: 8px">
            <el-col :span="8" v-for="(val, key) in active.plan.budget.allocation" :key="key" style="margin-bottom: 8px">
              <div class="budget-chip">
                <span>{{ key }}</span>
                <strong>¥{{ val }}</strong>
              </div>
            </el-col>
          </el-row>
        </div>

        <div class="section-title" style="margin: 16px 0 10px">逐日行程安排</div>
        <el-timeline>
          <el-timeline-item
            v-for="day in active.plan?.days || []"
            :key="day.day"
            type="primary"
            :timestamp="`第 ${day.day} 天 · ${day.theme}`"
            placement="top"
          >
            <el-card shadow="never" class="day-card">
              <div v-for="(stop, idx) in day.stops || []" :key="idx" class="stop-row">
                <el-tag size="small" effect="dark">{{ stop.time }}</el-tag>
                <strong>{{ stop.name }}</strong>
                <span class="stay">({{ stop.stay }})</span>
                <div class="stop-tip">{{ stop.tip }}</div>
              </div>
              <div class="meta-line" v-if="day.transport">🚌 交通：{{ day.transport }}</div>
              <div class="meta-line" v-if="day.food">🍜 美食：{{ day.food }}</div>
            </el-card>
          </el-timeline-item>
        </el-timeline>

        <div v-if="(active.plan?.tips || []).length" style="margin-top: 10px">
          <div class="section-title">实用贴士与避坑建议</div>
          <ul class="tips-list">
            <li v-for="(t, i) in active.plan.tips" :key="i">{{ t }}</li>
          </ul>
        </div>
      </el-card>

      <el-empty v-else description="在左侧填写出发地、目的地与偏好，一键生成逐日行程、机票高铁与托运行李指南" />
    </el-col>
  </el-row>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const route = useRoute()

function tomorrowIso() {
  const d = new Date(Date.now() + 86400000)
  return d.toISOString().slice(0, 10)
}

const form = reactive({
  origin: '北京',
  destination: String(route.query.destination || '三亚'),
  departure_date: tomorrowIso(),
  transport_mode: '智能推荐',
  days: 3,
  people: 2,
  budget: 3500,
  preferences: ['自然风光', '美食街区'],
})
const generating = ref(false)
const history = ref([])
const active = ref(null)

function formatDuration(mins) {
  const m = Number(mins || 0)
  if (m < 60) return `${m}分钟`
  const h = Math.floor(m / 60)
  const rem = m % 60
  return rem ? `${h}小时${rem}分` : `${h}小时`
}

async function loadHistory() {
  const data = await http.get('/advice')
  history.value = data.items || []
  if (!active.value && history.value.length) {
    active.value = history.value[0]
  }
}

async function generate() {
  if (!form.origin.trim()) return ElMessage.warning('请填写出发城市')
  if (!form.destination.trim()) return ElMessage.warning('请填写目的地城市')
  generating.value = true
  try {
    const saved = await http.post('/advice/generate', form)
    ElMessage.success('行程方案、跨城机票高铁与实时天气已生成！')
    history.value.unshift(saved)
    active.value = saved
  } finally {
    generating.value = false
  }
}

async function remove(item) {
  await http.delete(`/advice/${item.id}`)
  history.value = history.value.filter((i) => i.id !== item.id)
  if (active.value?.id === item.id) active.value = history.value[0] || null
  ElMessage.success('已删除该行程方案')
}

function printItinerary() {
  window.print()
}

onMounted(loadHistory)
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.card-h { font-weight: 700; font-size: 15px; color: #0f172a; }
.row-between { display: flex; justify-content: space-between; align-items: center; }
.history-list { display: flex; flex-direction: column; gap: 8px; max-height: 300px; overflow-y: auto; }
.history-item {
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.history-item.active { border-color: #2563eb; background: #eff6ff; }
.sub { font-size: 12px; color: #64748b; margin-top: 2px; }
.section-title { font-weight: 700; font-size: 14px; color: #0f172a; }

.weather-banner {
  background: linear-gradient(135deg, #f0f9ff, #e0f2fe);
  border: 1px solid #bae6fd;
  border-radius: 12px;
  padding: 12px 14px;
  margin-bottom: 14px;
}
.wb-now { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; font-size: 13px; color: #0369a1; }
.wb-days { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.wb-chip { background: #ffffff; border: 1px solid #bae6fd; border-radius: 999px; padding: 3px 10px; font-size: 12px; color: #0f172a; }

.intercity-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 16px;
}
.ic-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.ic-list { display: flex; flex-direction: column; gap: 10px; }
.ic-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
}
.ic-left { flex: 1; min-width: 0; }
.ic-title-row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 6px; }
.ic-carrier { font-size: 12px; color: #64748b; }
.ic-route-row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 13px; color: #1e293b; font-weight: 600; }
.ic-route-row small { color: #64748b; font-weight: 400; }
.ic-arrow { color: #3b82f6; font-size: 12px; font-weight: 600; }
.ic-baggage-tip { margin-top: 6px; font-size: 12px; color: #475569; line-height: 1.5; }
.ic-price { text-align: right; min-width: 82px; flex-shrink: 0; }
.ic-price strong { display: block; font-size: 20px; color: #ea580c; }
.ic-price strong.ic-tbd { font-size: 14px; color: #2563eb; }
.ic-price small { font-size: 11px; color: #94a3b8; }
.ic-empty { font-size: 13px; color: #64748b; padding: 8px 0; }
.ic-footnote { margin-top: 10px; font-size: 12px; color: #64748b; line-height: 1.55; padding-top: 8px; border-top: 1px dashed #e2e8f0; }

.budget-box { margin-bottom: 8px; }
.budget-chip {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 8px 12px;
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}
.day-card { border-radius: 12px; background: #fafbfd; }
.stop-row { margin-bottom: 8px; }
.stay { color: #64748b; font-size: 12px; margin-left: 6px; }
.stop-tip { font-size: 13px; color: #475569; margin-top: 3px; padding-left: 4px; }
.meta-line { font-size: 12.5px; color: #334155; margin-top: 4px; }
.tips-list { margin: 8px 0 0; padding-left: 20px; color: #475569; font-size: 13px; line-height: 1.8; }
.header-actions { display: flex; align-items: center; gap: 8px; }
@media print {
  .no-print { display: none !important; }
  .print-area { width: 100% !important; max-width: 100% !important; flex: 0 0 100% !important; }
  .panel { border: none !important; box-shadow: none !important; }
}
</style>
