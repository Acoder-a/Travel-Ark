<template>
  <div v-loading="loading" class="dashboard">
    <el-row :gutter="16" class="kpi-row">
      <el-col :xs="12" :sm="6" v-for="card in kpiCards" :key="card.label">
        <div class="kpi-card">
          <div class="kpi-icon" :style="{ background: card.bg }">{{ card.emoji }}</div>
          <div>
            <div class="kpi-value">{{ card.value }}</div>
            <div class="kpi-label">{{ card.label }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :xs="24" :lg="15">
        <el-card shadow="never" class="chart-card">
          <template #header><span class="card-h">热门城市景点分布与平均热度</span></template>
          <div ref="cityChartRef" class="chart-box" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="9">
        <el-card shadow="never" class="chart-card">
          <template #header><span class="card-h">景点分类结构占比</span></template>
          <div ref="catChartRef" class="chart-box" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="chart-card">
          <template #header><span class="card-h">近 7 天平台访问与分享活跃趋势</span></template>
          <div ref="trendChartRef" class="chart-box" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="chart-card">
          <template #header><span class="card-h">热门景点 Top 10 综合热度榜</span></template>
          <div ref="topChartRef" class="chart-box" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="chart-card" style="margin-top: 16px">
      <template #header>
        <div class="row-between">
          <span class="card-h">AI 引擎调用与运营监控（成功率 {{ kpi.ai_success_rate }}% · 平均耗时 {{ kpi.ai_avg_ms }} ms）</span>
          <el-button size="small" @click="load">刷新大屏</el-button>
        </div>
      </template>
      <el-table :data="recentAi" size="small" stripe>
        <el-table-column prop="scene" label="调用场景" width="140" />
        <el-table-column prop="model_name" label="模型 / 数据源" width="190" />
        <el-table-column prop="duration_ms" label="耗时 (ms)" width="110" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.status === 'succeeded' ? 'success' : 'warning'" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import http from '../api/http'

const loading = ref(false)
const kpi = ref({
  spot_total: 0, city_total: 0, share_total: 0, pending_shares: 0,
  advice_total: 0, ai_calls: 0, ai_success_rate: 100, ai_avg_ms: 0,
})
const recentAi = ref([])

const cityChartRef = ref(null)
const catChartRef = ref(null)
const trendChartRef = ref(null)
const topChartRef = ref(null)
let charts = []

const kpiCards = computed(() => [
  { label: `热门景点总数 (${kpi.value.city_total} 城)`, value: kpi.value.spot_total, emoji: '🗺️', bg: 'linear-gradient(135deg,#3b82f6,#60a5fa)' },
  { label: `旅游分享 (待审 ${kpi.value.pending_shares})`, value: kpi.value.share_total, emoji: '📝', bg: 'linear-gradient(135deg,#10b981,#34d399)' },
  { label: 'AI 行程规划方案', value: kpi.value.advice_total, emoji: '✨', bg: 'linear-gradient(135deg,#8b5cf6,#a78bfa)' },
  { label: 'AI 引擎累计调用', value: kpi.value.ai_calls, emoji: '⚡', bg: 'linear-gradient(135deg,#f59e0b,#fbbf24)' },
])

function renderCharts(data) {
  charts.forEach((c) => c.dispose())
  charts = []

  const cityChart = echarts.init(cityChartRef.value)
  cityChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0 },
    grid: { left: 46, right: 48, top: 44, bottom: 32 },
    xAxis: { type: 'category', data: data.city_distribution.map((i) => i.city) },
    yAxis: [
      { type: 'value', name: '景点数' },
      { type: 'value', name: '平均热度', min: 100 },
    ],
    series: [
      {
        name: '景点数',
        type: 'bar',
        barWidth: 24,
        data: data.city_distribution.map((i) => i.count),
        itemStyle: { borderRadius: [6, 6, 0, 0], color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#3b82f6' }, { offset: 1, color: '#6366f1' }]) },
      },
      {
        name: '平均热度',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        data: data.city_distribution.map((i) => i.avg_hot),
        itemStyle: { color: '#f97316' },
      },
    ],
  })
  charts.push(cityChart)

  const catChart = echarts.init(catChartRef.value)
  catChart.setOption({
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie',
      radius: ['42%', '70%'],
      center: ['50%', '44%'],
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      data: data.category_distribution,
    }],
  })
  charts.push(catChart)

  const trendChart = echarts.init(trendChartRef.value)
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0 },
    grid: { left: 52, right: 42, top: 34, bottom: 28 },
    xAxis: { type: 'category', data: data.trend.dates },
    yAxis: [{ type: 'value', name: '浏览量' }, { type: 'value', name: '分享数' }],
    series: [
      { name: '浏览量', type: 'line', smooth: true, areaStyle: { opacity: 0.15 }, data: data.trend.views, itemStyle: { color: '#2563eb' } },
      { name: '新增分享', type: 'line', smooth: true, yAxisIndex: 1, data: data.trend.shares, itemStyle: { color: '#10b981' } },
    ],
  })
  charts.push(trendChart)

  const topChart = echarts.init(topChartRef.value)
  const reversed = [...data.top_spots].reverse()
  topChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 150, right: 28, top: 14, bottom: 24 },
    xAxis: { type: 'value' },
    yAxis: { type: 'category', data: reversed.map((i) => `${i.city}·${i.name.slice(0, 8)}`) },
    series: [{
      type: 'bar',
      barWidth: 16,
      data: reversed.map((i) => i.hot_score),
      itemStyle: { borderRadius: [0, 6, 6, 0], color: '#f97316' },
    }],
  })
  charts.push(topChart)
}

async function load() {
  loading.value = true
  try {
    const data = await http.get('/analytics/dashboard')
    kpi.value = data.kpi
    recentAi.value = data.recent_ai_logs || []
    await nextTick()
    renderCharts(data)
  } finally {
    loading.value = false
  }
}

const onResize = () => charts.forEach((c) => c.resize())
onMounted(() => {
  load()
  window.addEventListener('resize', onResize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  charts.forEach((c) => c.dispose())
})
</script>

<style scoped>
.kpi-card {
  background: #fff;
  border-radius: 14px;
  padding: 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  border: 1px solid #e5e7eb;
}
.kpi-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}
.kpi-value { font-size: 24px; font-weight: 800; color: #0f172a; }
.kpi-label { font-size: 12px; color: #64748b; margin-top: 2px; }
.chart-card { border-radius: 14px; border: 1px solid #e5e7eb; }
.card-h { font-weight: 700; color: #111827; font-size: 15px; }
.chart-box { height: 290px; width: 100%; }
.row-between { display: flex; justify-content: space-between; align-items: center; }
</style>
