<template>
  <div class="comic-map-wrap">
    <!-- 顶部路线选择 + 出行方式（步行/骑行/驾车） + 实景/卫星模式切换 -->
    <div class="route-bar">
      <div class="route-tabs">
        <button
          v-for="r in routes"
          :key="r.id"
          class="route-tab"
          :class="{ active: activeRouteId === r.id }"
          :style="activeRouteId === r.id ? { borderColor: r.color, background: r.color + '18', color: '#0f172a' } : {}"
          @click="selectRoute(r.id)"
        >
          <span class="route-dot" :style="{ background: r.color }" />
          <span class="route-name">{{ r.name }}</span>
          <span class="route-meta">
            <template v-if="activeRouteId === r.id && liveRouteMcp?.mcp_verified">
              {{ formatKm(liveRouteMcp.total_distance_m) }} · {{ travelModeLabel }}约 {{ liveRouteMcp.total_duration_min }} 分钟
            </template>
            <template v-else>
              {{ r.duration }} · {{ r.distance }}
            </template>
          </span>
        </button>
      </div>

      <div class="map-actions">
        <el-radio-group v-model="travelMode" size="small" :disabled="routeLoading" @change="onTravelModeChange">
          <el-radio-button value="walking">🚶 步行</el-radio-button>
          <el-radio-button value="riding">🚲 骑行</el-radio-button>
          <el-radio-button value="driving">🚗 驾车</el-radio-button>
        </el-radio-group>
        <el-radio-group v-model="mapStyle" size="small" @change="applyTileLayer">
          <el-radio-button value="comic">🎨 实景漫画</el-radio-button>
          <el-radio-button value="satellite">🛰️ 卫星实景</el-radio-button>
        </el-radio-group>
        <el-button size="small" :type="cruising ? 'warning' : 'primary'" round @click="toggleCruise">
          {{ cruising ? '⏸ 停止漫游' : '🚌 沿路漫游' }}
        </el-button>
        <el-button size="small" plain round @click="fitAll">全景</el-button>
      </div>
    </div>

    <!-- 真实地理实景漫画地图容器 -->
    <div v-loading="routeLoading" element-loading-text="正在通过百度地图 MCP 规划真实道路轨迹..." class="map-viewport" :class="`style-${mapStyle}`">
      <div ref="mapHostRef" class="leaflet-host" />

      <!-- 左上角手绘风景区标题牌 + 实时天气浮条 -->
      <div class="hud-top-left-stack">
        <div class="map-cartouche">
          <div class="cartouche-tag">
            {{ liveRouteMcp?.mcp_verified ? '真实道路轨迹 · 实景导览' : '真实地理坐标 · 实景导览' }}
          </div>
          <div class="cartouche-title">{{ spotName }}</div>
          <div class="cartouche-sub">点击任意真实建筑地标查看实测攻略与下一站耗时</div>
        </div>

        <div v-if="liveWeather" class="weather-pill">
          <div class="w-now">
            <span class="w-icon">{{ weatherEmoji(liveWeather.text) }}</span>
            <div>
              <div class="w-main">
                <strong>{{ liveWeather.temp }}°C</strong>
                <span>{{ liveWeather.text }}</span>
                <small v-if="liveWeather.district">· {{ liveWeather.district }}</small>
              </div>
              <div class="w-sub">
                体感 {{ liveWeather.feels_like }}°C · 湿度 {{ liveWeather.rh }}% · {{ liveWeather.wind_dir }}{{ liveWeather.wind_class }}
              </div>
            </div>
          </div>
          <div v-if="liveWeather.forecasts?.length" class="w-forecasts">
            <div v-for="(f, idx) in liveWeather.forecasts.slice(0, 3)" :key="idx" class="wf-item">
              <span>{{ idx === 0 ? '今天' : f.week }}</span>
              <span>{{ weatherEmoji(f.text_day) }} {{ f.text_day }}</span>
              <strong>{{ f.low }}~{{ f.high }}°</strong>
            </div>
          </div>
        </div>
      </div>

      <!-- 左下角图例 -->
      <div class="map-legend">
        <div class="compass">🧭 真实路网轨迹</div>
        <div class="legend-items">
          <span><i class="lg-line" :style="{ background: activeRoute?.color || '#a855f7' }" /> {{ travelModeLabel }}真实道路</span>
          <span><i class="lg-dot must" /> 必打卡建筑</span>
          <span>🚌 沿路漫游</span>
        </div>
      </div>

      <!-- 右侧选中景点攻略浮卡 -->
      <transition name="slide-fade">
        <div v-if="selectedNode" class="node-card" @click.stop>
          <div class="node-card-head">
            <div>
              <div class="node-badges">
                <el-tag v-if="selectedNodeStep > 0" size="small" effect="dark" :color="activeRoute?.color" style="border: none">
                  路线第 {{ selectedNodeStep }} 站
                </el-tag>
                <el-tag v-if="selectedNode.is_must" size="small" type="danger" effect="light">必打卡</el-tag>
                <el-tag size="small" type="info" effect="plain">停留约 {{ selectedNode.stay_min }} 分钟</el-tag>
              </div>
              <h4>{{ selectedNode.name }}</h4>
              <div class="node-hl">{{ selectedNode.highlight }}</div>
            </div>
            <button class="close-btn" @click="selectedNode = null">×</button>
          </div>

          <p class="node-desc">{{ selectedNode.desc }}</p>

          <div class="photo-tip">
            <span class="tip-label">📸 拍照与游玩贴士</span>
            <span>{{ selectedNode.photo_tip }}</span>
          </div>

          <div v-if="selectedNodeStep > 0 && nextStopNode" class="next-stop-row">
            <div class="next-info">
              <span>下一站：<strong>{{ nextStopNode.name }}</strong></span>
              <small v-if="nextLegInfo" class="leg-stat">
                {{ travelModeLabel }} {{ formatKm(nextLegInfo.distance_m) }} · 约 {{ nextLegInfo.duration_min }} 分钟
              </small>
            </div>
            <el-button size="small" type="primary" plain round @click="focusNode(nextStopNode.id)">
              前往 →
            </el-button>
          </div>
        </div>
      </transition>
    </div>

    <!-- 底部当前路线分步站点与逐段真实耗时条 -->
    <div v-if="activeRoute" class="route-footer">
      <div class="route-summary-row">
        <div class="route-tags">
          <el-tag size="small" effect="dark" :color="activeRoute.color" style="border: none">
            {{ travelModeLabel }}真实路网
          </el-tag>
          <el-tag v-if="liveRouteMcp?.mcp_verified" size="small" type="success" effect="light">
            全程 {{ formatKm(liveRouteMcp.total_distance_m) }} · 交通耗时约 {{ liveRouteMcp.total_duration_min }} 分钟
          </el-tag>
          <el-tag v-else size="small" type="info" effect="plain">难度：{{ activeRoute.difficulty }}</el-tag>
          <span class="route-summary-text">{{ activeRoute.summary }}</span>
        </div>
      </div>
      <div class="stops-chain">
        <template v-for="(sid, idx) in activeRoute.stops" :key="`${activeRoute.id}-${sid}-${idx}`">
          <button
            class="stop-chip"
            :class="{ active: selectedNode?.id === sid }"
            @click="focusNode(sid)"
          >
            <span class="chip-num" :style="{ background: activeRoute.color }">{{ idx + 1 }}</span>
            <span>{{ nodeById(sid)?.name || sid }}</span>
          </button>
          <span v-if="idx < activeRoute.stops.length - 1" class="stop-leg-pill">
            <template v-if="legBetween(sid, activeRoute.stops[idx + 1])">
              — {{ formatKm(legBetween(sid, activeRoute.stops[idx + 1]).distance_m) }} / {{ legBetween(sid, activeRoute.stops[idx + 1]).duration_min }}分 →
            </template>
            <template v-else>→</template>
          </span>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import http from '../api/http'

const props = defineProps({
  spotId: { type: [Number, String], default: null },
  spotName: { type: String, default: '' },
  map3d: { type: Object, required: true },
  weather: { type: Object, default: null },
  routeMcp: { type: Object, default: null },
})

const mapHostRef = ref(null)
const mapStyle = ref('comic')
const travelMode = ref('walking')
const activeRouteId = ref('')
const selectedNode = ref(null)
const cruising = ref(false)
const routeLoading = ref(false)

const liveWeather = ref(null)
const liveRouteMcp = ref(null)

const nodes = computed(() => props.map3d?.nodes || [])
const routes = computed(() => props.map3d?.routes || [])
const activeRoute = computed(() => routes.value.find((r) => r.id === activeRouteId.value) || routes.value[0] || null)

const travelModeLabel = computed(() => {
  if (travelMode.value === 'driving') return '驾车'
  if (travelMode.value === 'riding') return '骑行'
  return '步行'
})

function formatKm(meters) {
  const m = Number(meters || 0)
  if (m < 1000) return `${m}m`
  return `${(m / 1000).toFixed(1)}km`
}

function weatherEmoji(text) {
  const t = String(text || '')
  if (t.includes('雪')) return '❄️'
  if (t.includes('雷')) return '⛈️'
  if (t.includes('雨')) return '🌧️'
  if (t.includes('晴')) return '☀️'
  if (t.includes('云') || t.includes('阴')) return '⛅'
  if (t.includes('雾') || t.includes('霾')) return '🌫️'
  return '🌤️'
}

function nodeById(id) {
  return nodes.value.find((n) => n.id === id) || null
}

function legBetween(fromId, toId) {
  const legs = liveRouteMcp.value?.legs || []
  return legs.find((l) => l.from_id === fromId && l.to_id === toId) || null
}

const selectedNodeStep = computed(() => {
  if (!selectedNode.value || !activeRoute.value) return 0
  const idx = activeRoute.value.stops.indexOf(selectedNode.value.id)
  return idx >= 0 ? idx + 1 : 0
})

const nextStopNode = computed(() => {
  if (!activeRoute.value || selectedNodeStep.value <= 0) return null
  const nextId = activeRoute.value.stops[selectedNodeStep.value]
  return nextId ? nodeById(nextId) : null
})

const nextLegInfo = computed(() => {
  if (!selectedNode.value || !nextStopNode.value) return null
  return legBetween(selectedNode.value.id, nextStopNode.value.id)
})

function iconForType(type) {
  const map = {
    palace: '🏛️',
    pagoda: '🗼',
    pavilion: '⛩️',
    stage: '🎭',
    gate: '🚪',
    metro: '🚇',
    cablecar: '🎢',
    lake: '🌊',
    food: '🍜',
    nature: '⛰️',
    viewpoint: '📸',
  }
  return map[type] || '📍'
}

let map = null
let baseLayers = []
let overlayLayer = null
let shuttleMarker = null
let shuttleRaf = 0
let shuttleProgress = 0
let routeLatLngs = []
let cruiseTimer = null
let cruiseIndex = 0

function clearTileLayers() {
  if (!map) return
  for (const tl of baseLayers) map.removeLayer(tl)
  baseLayers = []
}

function applyTileLayer() {
  if (!map) return
  clearTileLayers()
  if (mapStyle.value === 'satellite') {
    const sat = L.tileLayer(
      'https://webst0{s}.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}',
      { subdomains: ['1', '2', '3', '4'], maxZoom: 18, minZoom: 11 },
    )
    const labels = L.tileLayer(
      'https://webst0{s}.is.autonavi.com/appmaptile?style=8&x={x}&y={y}&z={z}',
      { subdomains: ['1', '2', '3', '4'], maxZoom: 18, minZoom: 11 },
    )
    sat.addTo(map)
    labels.addTo(map)
    baseLayers = [sat, labels]
  } else {
    const comicTile = L.tileLayer(
      'https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=2&style=8&x={x}&y={y}&z={z}',
      { subdomains: ['1', '2', '3', '4'], maxZoom: 18, minZoom: 11 },
    )
    comicTile.addTo(map)
    baseLayers = [comicTile]
  }
}

function initMap() {
  disposeMap()
  if (!mapHostRef.value) return
  const center = props.map3d?.center || [32.06, 118.85]
  const zoom = props.map3d?.zoom || 15
  map = L.map(mapHostRef.value, { center, zoom, zoomControl: false, attributionControl: false })
  L.control.zoom({ position: 'bottomright' }).addTo(map)
  applyTileLayer()
  overlayLayer = L.layerGroup().addTo(map)
  renderOverlays()
  fitAll(false)
  startShuttleAnim()
}

function renderOverlays() {
  if (!map || !overlayLayer) return
  overlayLayer.clearLayers()
  shuttleMarker = null
  routeLatLngs = []

  const route = activeRoute.value
  const stops = route?.stops || []
  const routeColor = route?.color || '#a855f7'

  // 优先使用百度地图 MCP 返回的真实道路轨迹点！
  const mcpPath = liveRouteMcp.value?.path
  if (Array.isArray(mcpPath) && mcpPath.length >= 2) {
    routeLatLngs = mcpPath
  } else {
    routeLatLngs = stops
      .map((sid) => nodeById(sid))
      .filter((n) => n && n.lat && n.lng)
      .map((n) => [n.lat, n.lng])
  }

  if (routeLatLngs.length >= 2) {
    L.polyline(routeLatLngs, { color: '#ffffff', weight: 10.5, opacity: 0.92, lineCap: 'round', lineJoin: 'round' }).addTo(overlayLayer)
    L.polyline(routeLatLngs, { color: routeColor, weight: 6, opacity: 0.96, lineCap: 'round', lineJoin: 'round' }).addTo(overlayLayer)
    L.polyline(routeLatLngs, { color: '#ffffff', weight: 2.2, opacity: 0.88, dashArray: '10 10' }).addTo(overlayLayer)

    shuttleMarker = L.marker(routeLatLngs[0], {
      interactive: false,
      zIndexOffset: 600,
      icon: L.divIcon({
        className: 'shuttle-div-icon',
        html: `<div class="shuttle-ball" style="background:${routeColor}">${travelMode.value === 'driving' ? '🚗' : travelMode.value === 'riding' ? '🚲' : '🚌'}</div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      }),
    }).addTo(overlayLayer)
  }

  for (const node of nodes.value) {
    if (!node.lat || !node.lng) continue
    const step = stops.indexOf(node.id) + 1
    const isSel = selectedNode.value?.id === node.id
    const badgeColor = isSel ? '#2563eb' : (step > 0 ? routeColor : '#ef4444')
    const iconHtml = `
      <div class="comic-pin ${isSel ? 'is-selected' : ''} ${step > 0 ? 'in-route' : ''}">
        <div class="comic-pin-head" style="background:${badgeColor}">
          ${step > 0 ? `<span class="comic-step">${step}</span>` : ''}
          <span class="comic-emoji">${iconForType(node.type)}</span>
        </div>
        <div class="comic-pin-tail" style="border-top-color:${badgeColor}"></div>
        <div class="comic-pin-label ${isSel ? 'active' : ''}">${node.name}</div>
      </div>
    `
    const marker = L.marker([node.lat, node.lng], {
      zIndexOffset: isSel ? 900 : (step > 0 ? 500 : 300),
      icon: L.divIcon({
        className: 'comic-marker-wrap',
        html: iconHtml,
        iconSize: [140, 62],
        iconAnchor: [70, 42],
      }),
    }).addTo(overlayLayer)
    marker.on('click', () => focusNode(node.id))
  }
}

async function fetchLiveRouteMcp(rid, mode) {
  if (!props.spotId) return
  routeLoading.value = true
  try {
    const res = await http.get(`/spots/${props.spotId}/route-mcp`, {
      params: { route_id: rid, mode },
    })
    if (res.weather) liveWeather.value = res.weather
    liveRouteMcp.value = res.route_mcp || null
    shuttleProgress = 0
    renderOverlays()
  } finally {
    routeLoading.value = false
  }
}

function onTravelModeChange() {
  stopCruise()
  fetchLiveRouteMcp(activeRouteId.value, travelMode.value)
}

function fitAll(animate = true) {
  if (!map) return
  stopCruise()
  const pts = routeLatLngs.length >= 2
    ? routeLatLngs
    : nodes.value.filter((n) => n.lat && n.lng).map((n) => [n.lat, n.lng])
  if (pts.length >= 2) {
    map.fitBounds(L.latLngBounds(pts), { padding: [70, 70], maxZoom: 16, animate })
  } else if (props.map3d?.center) {
    map.setView(props.map3d.center, props.map3d.zoom || 15, { animate })
  }
}

function focusNode(nodeId) {
  const n = nodeById(nodeId)
  if (!n) return
  selectedNode.value = n
  renderOverlays()
  if (map && n.lat && n.lng) {
    const targetZoom = Math.max(map.getZoom(), 16)
    map.flyTo([n.lat, n.lng], targetZoom, { duration: 0.75 })
  }
}

async function selectRoute(rid) {
  stopCruise()
  activeRouteId.value = rid
  shuttleProgress = 0
  const firstStop = activeRoute.value?.stops?.[0]
  if (firstStop) selectedNode.value = nodeById(firstStop)
  await fetchLiveRouteMcp(rid, travelMode.value)
  fitAll(true)
}

function toggleCruise() {
  if (cruising.value) {
    stopCruise()
    return
  }
  const stops = activeRoute.value?.stops || []
  if (!stops.length) return
  cruising.value = true
  cruiseIndex = 0
  focusNode(stops[0])
  cruiseTimer = setInterval(() => {
    cruiseIndex = (cruiseIndex + 1) % stops.length
    focusNode(stops[cruiseIndex])
  }, 3200)
}

function stopCruise() {
  cruising.value = false
  if (cruiseTimer) {
    clearInterval(cruiseTimer)
    cruiseTimer = null
  }
}

function startShuttleAnim() {
  if (shuttleRaf) cancelAnimationFrame(shuttleRaf)
  const step = () => {
    shuttleRaf = requestAnimationFrame(step)
    if (!shuttleMarker || routeLatLngs.length < 2) return
    const segCount = routeLatLngs.length - 1
    // 真实道路轨迹点较多时自适应匀速
    const speed = Math.max(0.06, Math.min(0.45, segCount * 0.0028))
    shuttleProgress = (shuttleProgress + speed) % segCount
    const idx = Math.floor(shuttleProgress)
    const frac = shuttleProgress - idx
    const a = routeLatLngs[idx]
    const b = routeLatLngs[idx + 1]
    if (a && b) {
      shuttleMarker.setLatLng([a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac])
    }
  }
  step()
}

function disposeMap() {
  stopCruise()
  if (shuttleRaf) {
    cancelAnimationFrame(shuttleRaf)
    shuttleRaf = 0
  }
  if (map) {
    map.remove()
    map = null
  }
  baseLayers = []
  overlayLayer = null
  shuttleMarker = null
}

watch(
  () => [props.map3d, props.weather, props.routeMcp],
  ([m, w, rm]) => {
    activeRouteId.value = m?.routes?.[0]?.id || ''
    selectedNode.value = m?.nodes?.[0] || null
    liveWeather.value = w || null
    liveRouteMcp.value = rm || null
    travelMode.value = rm?.mode || 'walking'
    shuttleProgress = 0
    nextTick(() => initMap())
  },
  { immediate: true, deep: true },
)

onMounted(() => {
  if (props.map3d && !map) initMap()
})

onBeforeUnmount(() => {
  disposeMap()
})
</script>

<style scoped>
.comic-map-wrap {
  border-radius: 18px;
  overflow: hidden;
  border: 2px solid #e2e8f0;
  background: #ffffff;
  box-shadow: 0 14px 36px rgba(15, 23, 42, 0.09);
}
.route-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: 12px 16px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
}
.route-tabs { display: flex; flex-wrap: wrap; gap: 8px; }
.route-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 13px;
  border-radius: 999px;
  border: 1.5px solid #cbd5e1;
  background: #ffffff;
  color: #475569;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}
.route-tab:hover { border-color: #94a3b8; }
.route-tab.active { font-weight: 700; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08); }
.route-dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }
.route-meta { font-size: 11px; color: #64748b; font-weight: 500; }
.map-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }

.map-viewport {
  position: relative;
  width: 100%;
  height: 590px;
  overflow: hidden;
  background: #e2e8f0;
}
.leaflet-host { width: 100%; height: 100%; z-index: 1; }
.style-comic :deep(.leaflet-tile-pane) {
  filter: sepia(0.16) saturate(1.45) contrast(1.06) brightness(1.02);
}

:deep(.comic-marker-wrap) { background: transparent; border: none; }
:deep(.comic-pin) {
  display: flex;
  flex-direction: column;
  align-items: center;
  cursor: pointer;
  transition: transform 0.2s ease;
}
:deep(.comic-pin:hover), :deep(.comic-pin.is-selected) { transform: translateY(-5px) scale(1.08); }
:deep(.comic-pin-head) {
  position: relative;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 3px solid #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.34);
}
:deep(.comic-emoji) { font-size: 17px; line-height: 1; }
:deep(.comic-step) {
  position: absolute;
  top: -7px;
  right: -7px;
  width: 19px;
  height: 19px;
  border-radius: 50%;
  background: #0f172a;
  color: #fde047;
  border: 2px solid #ffffff;
  font-size: 11px;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}
:deep(.comic-pin-tail) {
  width: 0;
  height: 0;
  border-left: 7px solid transparent;
  border-right: 7px solid transparent;
  border-top: 9px solid #ef4444;
  margin-top: -2px;
}
:deep(.comic-pin-label) {
  margin-top: 2px;
  padding: 2px 9px;
  border-radius: 999px;
  background: rgba(255, 253, 245, 0.96);
  border: 1.8px solid #334155;
  color: #0f172a;
  font-size: 12px;
  font-weight: 800;
  white-space: nowrap;
  box-shadow: 0 3px 8px rgba(15, 23, 42, 0.22);
}
:deep(.comic-pin-label.active) { background: #1d4ed8; border-color: #fde047; color: #ffffff; }
:deep(.shuttle-div-icon) { background: transparent; border: none; }
:deep(.shuttle-ball) {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 3px solid #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.35);
}

.hud-top-left-stack {
  position: absolute;
  top: 14px;
  left: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  z-index: 500;
  pointer-events: none;
  max-width: 310px;
}
.map-cartouche {
  padding: 10px 15px;
  border-radius: 14px;
  background: rgba(255, 251, 235, 0.94);
  border: 2px solid #f59e0b;
  box-shadow: 0 6px 18px rgba(180, 83, 9, 0.2);
}
.cartouche-tag {
  display: inline-block;
  font-size: 10px;
  font-weight: 800;
  color: #ffffff;
  background: #ea580c;
  padding: 2px 8px;
  border-radius: 999px;
  margin-bottom: 4px;
}
.cartouche-title { font-size: 16px; font-weight: 900; color: #7c2d12; }
.cartouche-sub { font-size: 11px; color: #92400e; margin-top: 2px; }

.weather-pill {
  padding: 10px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(8px);
  border: 1.5px solid #bae6fd;
  box-shadow: 0 6px 18px rgba(14, 165, 233, 0.16);
}
.w-now { display: flex; align-items: center; gap: 10px; }
.w-icon { font-size: 26px; line-height: 1; }
.w-main { display: flex; align-items: baseline; gap: 6px; font-size: 13px; color: #0f172a; }
.w-main strong { font-size: 18px; color: #0284c7; }
.w-main small { color: #64748b; font-size: 11px; }
.w-sub { font-size: 11px; color: #64748b; margin-top: 2px; }
.w-forecasts {
  margin-top: 8px;
  padding-top: 7px;
  border-top: 1px dashed #e2e8f0;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
}
.wf-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 11px;
  color: #475569;
  background: #f8fafc;
  border-radius: 8px;
  padding: 4px;
}
.wf-item strong { color: #0f172a; margin-top: 1px; }

.map-legend {
  position: absolute;
  bottom: 14px;
  left: 14px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.94);
  border: 1.5px solid #cbd5e1;
  font-size: 12px;
  color: #334155;
  font-weight: 600;
  pointer-events: none;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.14);
  z-index: 500;
}
.compass { font-weight: 800; color: #1d4ed8; padding-right: 10px; border-right: 1px solid #e2e8f0; }
.legend-items { display: flex; align-items: center; gap: 12px; }
.lg-line { display: inline-block; width: 18px; height: 4px; border-radius: 2px; vertical-align: middle; margin-right: 4px; }
.lg-dot.must { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #d97706; vertical-align: middle; margin-right: 4px; }

.node-card {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 300px;
  max-width: calc(100% - 28px);
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(10px);
  border-radius: 16px;
  padding: 15px 16px;
  border: 1.5px solid #e2e8f0;
  box-shadow: 0 14px 32px rgba(15, 23, 42, 0.18);
  z-index: 600;
}
.node-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.node-badges { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 6px; }
.node-card h4 { margin: 0; font-size: 16px; color: #0f172a; }
.node-hl { font-size: 12px; color: #2563eb; font-weight: 600; margin-top: 2px; }
.close-btn {
  border: none;
  background: #f1f5f9;
  color: #475569;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}
.node-desc { margin: 10px 0; font-size: 13px; color: #334155; line-height: 1.6; }
.photo-tip {
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 10px;
  padding: 8px 10px;
  font-size: 12px;
  color: #92400e;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.tip-label { font-weight: 700; color: #b45309; }
.next-stop-row {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #475569;
}
.next-info { display: flex; flex-direction: column; gap: 2px; }
.leg-stat { color: #0284c7; font-weight: 600; }

.route-footer {
  padding: 12px 16px;
  background: #ffffff;
  border-top: 1px solid #e2e8f0;
}
.route-summary-row { margin-bottom: 10px; }
.route-tags { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.route-summary-text { font-size: 13px; color: #475569; }
.stops-chain { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
.stop-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #1e293b;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.18s;
}
.stop-chip:hover, .stop-chip.active {
  background: #eff6ff;
  border-color: #3b82f6;
  color: #1d4ed8;
  font-weight: 600;
}
.chip-num {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.stop-leg-pill { font-size: 11px; color: #0284c7; font-weight: 600; }

.slide-fade-enter-active, .slide-fade-leave-active { transition: all 0.22s ease; }
.slide-fade-enter-from, .slide-fade-leave-to { opacity: 0; transform: translateX(12px); }
</style>
