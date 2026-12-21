<template>
  <el-row :gutter="16">
    <el-col :xs="24" :lg="9">
      <el-card shadow="never" class="panel">
        <template #header><span class="card-h">AI 旅游建议与逐日行程规划</span></template>
        <el-form :model="form" label-position="top">
          <el-form-item label="目的地城市">
            <el-input v-model="form.destination" placeholder="如：南京、秦皇岛、成都、杭州、哈尔滨" />
          </el-form-item>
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
            ✨ 一键生成 AI 旅游建议与五维预算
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
              <strong>{{ item.destination }} {{ item.days }}日游</strong>
              <div class="sub">{{ item.people }}人 · 预算¥{{ item.budget }} · {{ item.source_mode }}</div>
            </div>
            <el-button link type="danger" size="small" @click.stop="remove(item)">删除</el-button>
          </div>
        </div>
      </el-card>
    </el-col>

    <el-col :xs="24" :lg="15">
      <el-card shadow="never" class="panel" v-if="active">
        <template #header>
          <div class="row-between">
            <span class="card-h">{{ active.destination }} {{ active.days }}天{{ active.people }}人 · AI 规划详情</span>
            <el-tag type="success">{{ active.source_mode }}</el-tag>
          </div>
        </template>
        <el-alert :title="active.summary" type="info" :closable="false" show-icon style="margin-bottom: 16px" />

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

      <el-empty v-else description="在左侧填写目的地与偏好，点击按钮即可由 Qwen AI 生成逐日行程方案" />
    </el-col>
  </el-row>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const form = reactive({
  destination: '南京',
  days: 3,
  people: 2,
  budget: 3500,
  preferences: ['人文历史', '美食街区'],
})
const generating = ref(false)
const history = ref([])
const active = ref(null)

async function load() {
  const data = await http.get('/advice')
  history.value = data.items
  if (!active.value && history.value.length) active.value = history.value[0]
}

async function generate() {
  if (!form.destination.trim()) return ElMessage.warning('请输入目的地')
  generating.value = true
  try {
    const saved = await http.post('/advice/generate', form)
    history.value.unshift(saved)
    active.value = saved
    ElMessage.success('AI 旅游建议方案已生成并入库')
  } finally {
    generating.value = false
  }
}

async function remove(item) {
  await http.delete(`/advice/${item.id}`)
  history.value = history.value.filter((i) => i.id !== item.id)
  if (active.value?.id === item.id) active.value = history.value[0] || null
  ElMessage.success('已删除')
}

onMounted(load)
</script>

<style scoped>
.panel { border-radius: 14px; border: 1px solid #e5e7eb; }
.card-h { font-weight: 700; font-size: 15px; }
.row-between { display: flex; justify-content: space-between; align-items: center; }
.history-list { max-height: 280px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }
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
</style>
