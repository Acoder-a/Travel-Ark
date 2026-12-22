<template>
  <div class="scenic-3d-wrap">
    <!-- 顶部路线切换条 -->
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
          <span class="route-meta">{{ r.duration }} · {{ r.distance }}</span>
        </button>
      </div>

      <div class="cam-actions">
        <el-button size="small" :type="cruising ? 'warning' : 'primary'" round @click="toggleCruise">
          {{ cruising ? '停止巡航' : '3D 路线巡航' }}
        </el-button>
        <el-button size="small" plain round @click="setTopView">俯视全景</el-button>
        <el-button size="small" plain round @click="resetCamera">重置立体视角</el-button>
        <el-button size="small" :type="autoRotate ? 'success' : 'default'" plain round @click="autoRotate = !autoRotate">
          {{ autoRotate ? '暂停旋转' : '自动环绕' }}
        </el-button>
      </div>
    </div>

    <!-- 3D 交互画布主区 -->
    <div ref="stageRef" class="stage-box" @click="onCanvasClick">
      <div ref="canvasHostRef" class="canvas-host" />

      <!-- 3D 投影悬浮地标标签（可点击聚焦） -->
      <div class="label-layer">
        <button
          v-for="lbl in projectedLabels"
          :key="lbl.id"
          v-show="lbl.visible"
          class="pin-label"
          :class="{
            selected: selectedNode?.id === lbl.id,
            inRoute: lbl.stepIndex > 0,
            must: lbl.is_must,
          }"
          :style="{ transform: `translate(-50%, -100%) translate(${lbl.x}px, ${lbl.y}px)` }"
          @click.stop="focusNode(lbl.id)"
        >
          <span
            v-if="lbl.stepIndex > 0"
            class="step-badge"
            :style="{ background: activeRoute?.color || '#3b82f6' }"
          >
            {{ lbl.stepIndex }}
          </span>
          <span class="pin-text">{{ lbl.name }}</span>
        </button>
      </div>

      <!-- 左上角图例与操作提示 -->
      <div class="hud-top-left">
        <div class="hud-title">{{ spotName }} · 3D 立体导览</div>
        <div class="hud-sub">{{ map3d?.subtitle || '拖拽旋转 · 滚轮缩放 · 点击任意地标查看详情与路线' }}</div>
      </div>

      <!-- 右侧选中地标详情浮卡 -->
      <transition name="slide-fade">
        <div v-if="selectedNode" class="node-card" @click.stop>
          <div class="node-card-head">
            <div>
              <div class="node-badges">
                <el-tag v-if="selectedNodeStep > 0" size="small" effect="dark" :color="activeRoute?.color" style="border: none">
                  路线第 {{ selectedNodeStep }} 站
                </el-tag>
                <el-tag v-if="selectedNode.is_must" size="small" type="danger" effect="light">必打卡</el-tag>
                <el-tag size="small" type="info" effect="plain">建议停留 {{ selectedNode.stay_min }} 分钟</el-tag>
              </div>
              <h4>{{ selectedNode.name }}</h4>
              <div class="node-hl">{{ selectedNode.highlight }}</div>
            </div>
            <button class="close-btn" @click="selectedNode = null">×</button>
          </div>

          <p class="node-desc">{{ selectedNode.desc }}</p>

          <div class="photo-tip">
            <span class="tip-label">拍照 / 游玩贴士</span>
            <span>{{ selectedNode.photo_tip }}</span>
          </div>

          <div v-if="selectedNodeStep > 0 && nextStopNode" class="next-stop-row">
            <span>下一站：<strong>{{ nextStopNode.name }}</strong></span>
            <el-button size="small" type="primary" plain round @click="focusNode(nextStopNode.id)">
              前往下一站 →
            </el-button>
          </div>
        </div>
      </transition>
    </div>

    <!-- 底部当前路线分步站点导览 -->
    <div v-if="activeRoute" class="route-footer">
      <div class="route-summary-row">
        <div class="route-tags">
          <el-tag size="small" effect="dark" :color="activeRoute.color" style="border: none">
            {{ activeRoute.mode }}
          </el-tag>
          <el-tag size="small" type="info" effect="plain">难度：{{ activeRoute.difficulty }}</el-tag>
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
          <span v-if="idx < activeRoute.stops.length - 1" class="stop-arrow">→</span>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

const props = defineProps({
  spotName: { type: String, default: '' },
  map3d: { type: Object, required: true },
})

const stageRef = ref(null)
const canvasHostRef = ref(null)
const activeRouteId = ref('')
const selectedNode = ref(null)
const autoRotate = ref(false)
const cruising = ref(false)
const projectedLabels = ref([])

const nodes = computed(() => props.map3d?.nodes || [])
const routes = computed(() => props.map3d?.routes || [])
const activeRoute = computed(() => routes.value.find((r) => r.id === activeRouteId.value) || routes.value[0] || null)

function nodeById(id) {
  return nodes.value.find((n) => n.id === id) || null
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

// Three.js 核心对象
let scene = null
let camera = null
let renderer = null
let controls = null
let rafId = 0
let resizeObserver = null
let routeGroup = null
let clickableMeshes = []
let nodeAnchors = new Map() // id -> { pos: THREE.Vector3, ring: Mesh, group: Group }
let activeCurve = null
let shuttleMesh = null
let shuttleT = 0
let cruiseTimer = null
let cruiseIndex = 0

// 平滑相机飞行目标
let camAnim = null

const THEME_PALETTES = {
  mountain: { sky: 0xdbeafe, ground: 0x65a30d, hill: 0x4d7c0f, accent: 0x15803d, water: 0x38bdf8, road: 0xe7e5e4 },
  heritage: { sky: 0xfef3c7, ground: 0xd6d3d1, hill: 0x78716c, accent: 0xb91c1c, water: 0x0284c7, road: 0xf5f5f4 },
  coastal: { sky: 0xe0f2fe, ground: 0xfde68a, hill: 0x84cc16, accent: 0x0ea5e9, water: 0x06b6d4, road: 0xfef9c3 },
  watertown: { sky: 0xe0f2fe, ground: 0x86efac, hill: 0x22c55e, accent: 0x0d9488, water: 0x38bdf8, road: 0xe2e8f0 },
  foodstreet: { sky: 0x1e1b4b, ground: 0x334155, hill: 0x475569, accent: 0xf97316, water: 0x0369a1, road: 0x64748b },
  themepark: { sky: 0xe0f2fe, ground: 0x86efac, hill: 0x4ade80, accent: 0xec4899, water: 0x38bdf8, road: 0xfef08a },
  urban: { sky: 0xdbeafe, ground: 0xcbd5e1, hill: 0x64748b, accent: 0x6366f1, water: 0x0284c7, road: 0xe2e8f0 },
}

function buildLandmarkModel(type, accentColor) {
  const g = new THREE.Group()
  const matWall = new THREE.MeshStandardMaterial({ color: 0xfef2f2, roughness: 0.6 })
  const matRed = new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.5 })
  const matGold = new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.35, metalness: 0.3 })
  const matGreen = new THREE.MeshStandardMaterial({ color: 0x16a34a, roughness: 0.7 })
  const matBlue = new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.4 })
  const matWood = new THREE.MeshStandardMaterial({ color: 0x92400e, roughness: 0.8 })
  const matAccent = new THREE.MeshStandardMaterial({ color: accentColor, roughness: 0.45 })

  if (type === 'palace') {
    const base = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.5, 1.8), new THREE.MeshStandardMaterial({ color: 0xf5f5f4 }))
    base.position.y = 0.25
    const body = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.1, 1.3), matRed)
    body.position.y = 1.05
    const roof = new THREE.Mesh(new THREE.ConeGeometry(1.75, 0.9, 4), matGold)
    roof.rotation.y = Math.PI / 4
    roof.position.y = 2.05
    g.add(base, body, roof)
  } else if (type === 'pagoda') {
    for (let i = 0; i < 3; i++) {
      const s = 1 - i * 0.22
      const tier = new THREE.Mesh(new THREE.CylinderGeometry(0.65 * s, 0.75 * s, 0.7, 6), matWall)
      tier.position.y = 0.35 + i * 0.95
      const eave = new THREE.Mesh(new THREE.ConeGeometry(1.15 * s, 0.45, 6), matGold)
      eave.position.y = 0.82 + i * 0.95
      g.add(tier, eave)
    }
  } else if (type === 'pavilion' || type === 'stage') {
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.35, 0.35, 8), matWall)
    base.position.y = 0.18
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + Math.PI / 4
      const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 1.1, 8), matRed)
      pillar.position.set(Math.cos(a) * 0.75, 0.9, Math.sin(a) * 0.75)
      g.add(pillar)
    }
    const roof = new THREE.Mesh(new THREE.ConeGeometry(1.45, 0.85, 8), type === 'stage' ? matBlue : matGreen)
    roof.position.y = 1.8
    g.add(base, roof)
  } else if (type === 'gate' || type === 'metro') {
    const left = new THREE.Mesh(new THREE.BoxGeometry(0.35, 1.5, 0.35), type === 'metro' ? matBlue : matRed)
    left.position.set(-0.85, 0.75, 0)
    const right = left.clone()
    right.position.x = 0.85
    const beam = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.38, 0.5), type === 'metro' ? matBlue : matGold)
    beam.position.y = 1.65
    g.add(left, right, beam)
  } else if (type === 'cablecar') {
    const tower = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.32, 2.2, 6), matWood)
    tower.position.y = 1.1
    const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.75, 0.75), matAccent)
    cabin.position.set(0.65, 1.65, 0)
    g.add(tower, cabin)
  } else if (type === 'lake') {
    const pool = new THREE.Mesh(
      new THREE.CylinderGeometry(1.6, 1.6, 0.14, 18),
      new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.2, metalness: 0.15 }),
    )
    pool.position.y = 0.08
    const kiosk = new THREE.Mesh(new THREE.ConeGeometry(0.7, 0.7, 6), matWall)
    kiosk.position.y = 0.75
    g.add(pool, kiosk)
  } else if (type === 'food') {
    const stall = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.9, 1.2), matWood)
    stall.position.y = 0.45
    const awning = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.28, 1.5), matRed)
    awning.position.y = 1.05
    const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 12), matGold)
    lantern.position.y = 1.5
    g.add(stall, awning, lantern)
  } else {
    // nature / viewpoint
    const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(0.95, 0), matAccent)
    rock.position.y = 0.75
    const topPin = new THREE.Mesh(new THREE.OctahedronGeometry(0.45, 0), matGold)
    topPin.position.y = 1.9
    g.add(rock, topPin)
  }

  g.traverse((obj) => {
    if (obj.isMesh) {
      obj.castShadow = true
      obj.receiveShadow = true
    }
  })
  return g
}

function addStylizedTrees(parent, palette, count = 42) {
  const trunkMat = new THREE.MeshStandardMaterial({ color: 0x78350f, roughness: 0.9 })
  const leafColors = [0x15803d, 0x16a34a, 0x65a30d, 0x22c55e]
  const leafMats = leafColors.map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.8 }))

  for (let i = 0; i < count; i++) {
    const angle = (i * 2.39996) % (Math.PI * 2)
    const radius = 11 + ((i * 7.3) % 10.5)
    const x = Math.cos(angle) * radius
    const z = Math.sin(angle) * radius
    if (Math.abs(x) > 20 || Math.abs(z) > 19) continue

    const tree = new THREE.Group()
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.18, 0.65, 5), trunkMat)
    trunk.position.y = 0.32
    const crown = new THREE.Mesh(new THREE.ConeGeometry(0.65 + (i % 3) * 0.14, 1.55 + (i % 2) * 0.4, 6), leafMats[i % leafMats.length])
    crown.position.y = 1.25
    crown.castShadow = true
    tree.add(trunk, crown)
    tree.position.set(x, 0, z)
    parent.add(tree)
  }
}

function buildScene() {
  disposeScene()
  const host = canvasHostRef.value
  if (!host) return

  const width = host.clientWidth || 720
  const height = host.clientHeight || 460
  const theme = props.map3d?.theme || 'mountain'
  const palette = THEME_PALETTES[theme] || THEME_PALETTES.mountain

  scene = new THREE.Scene()
  scene.background = new THREE.Color(palette.sky)
  scene.fog = new THREE.FogExp2(palette.sky, 0.011)

  camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 200)
  camera.position.set(0, 26, 30)

  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
  renderer.setSize(width, height)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  host.innerHTML = ''
  host.appendChild(renderer.domElement)

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.07
  controls.maxPolarAngle = Math.PI / 2.15
  controls.minDistance = 11
  controls.maxDistance = 58
  controls.target.set(0, 1.5, 0)

  // 光照
  const hemi = new THREE.HemisphereLight(0xffffff, 0x334155, theme === 'foodstreet' ? 0.85 : 1.05)
  scene.add(hemi)
  const sun = new THREE.DirectionalLight(theme === 'foodstreet' ? 0xffedd5 : 0xffffff, theme === 'foodstreet' ? 1.15 : 1.35)
  sun.position.set(22, 34, 18)
  sun.castShadow = true
  sun.shadow.mapSize.set(1024, 1024)
  sun.shadow.camera.near = 5
  sun.shadow.camera.far = 90
  const d = 26
  sun.shadow.camera.left = -d
  sun.shadow.camera.right = d
  sun.shadow.camera.top = d
  sun.shadow.camera.bottom = -d
  scene.add(sun)

  // 3D 沙盘底座
  const board = new THREE.Mesh(
    new THREE.BoxGeometry(44, 1.8, 40),
    new THREE.MeshStandardMaterial({ color: palette.ground, roughness: 0.88 }),
  )
  board.position.y = -0.9
  board.receiveShadow = true
  scene.add(board)

  const rim = new THREE.Mesh(
    new THREE.BoxGeometry(44.8, 0.8, 40.8),
    new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.7 }),
  )
  rim.position.y = -1.6
  scene.add(rim)

  // 主题地形装饰（山丘 / 湖泊 / 海岸）
  if (theme === 'mountain' || theme === 'heritage' || theme === 'themepark') {
    const hillPositions = [
      [-14, -13, 6.5, 5.2],
      [13, -12, 5.8, 4.6],
      [0, -15, 8.2, 6.2],
      [-16, 2, 4.4, 3.2],
      [16, 8, 4.2, 3.0],
    ]
    const hillMat = new THREE.MeshStandardMaterial({ color: palette.hill, roughness: 0.9, flatShading: true })
    hillPositions.forEach(([hx, hz, r, h]) => {
      const m = new THREE.Mesh(new THREE.ConeGeometry(r, h, 7), hillMat)
      m.position.set(hx, h / 2 - 0.1, hz)
      m.receiveShadow = true
      m.castShadow = true
      scene.add(m)
    })
  }

  if (theme === 'coastal' || theme === 'watertown' || theme === 'mountain') {
    const waterW = theme === 'coastal' ? 22 : theme === 'watertown' ? 28 : 11
    const waterD = theme === 'coastal' ? 38 : theme === 'watertown' ? 24 : 8
    const water = new THREE.Mesh(
      new THREE.PlaneGeometry(waterW, waterD),
      new THREE.MeshStandardMaterial({
        color: palette.water,
        roughness: 0.22,
        metalness: 0.15,
        transparent: true,
        opacity: 0.84,
      }),
    )
    water.rotation.x = -Math.PI / 2
    water.position.set(theme === 'coastal' ? 11 : theme === 'mountain' ? 10 : 0, 0.04, theme === 'mountain' ? 9 : 0)
    scene.add(water)
  }

  // 树木点缀
  const decoGroup = new THREE.Group()
  addStylizedTrees(decoGroup, palette, theme === 'urban' ? 22 : 44)
  scene.add(decoGroup)

  // 景点 3D 地标节点
  clickableMeshes = []
  nodeAnchors = new Map()
  for (const node of nodes.value) {
    const group = new THREE.Group()
    const baseY = Math.max(0.1, Number(node.elevation || 0.8) * 0.55)

    // 地形微隆起基座
    const mound = new THREE.Mesh(
      new THREE.CylinderGeometry(1.75, 2.45, baseY + 0.1, 10),
      new THREE.MeshStandardMaterial({ color: palette.hill, roughness: 0.85, flatShading: true }),
    )
    mound.position.y = (baseY + 0.1) / 2
    mound.receiveShadow = true
    group.add(mound)

    // 发光选中光环
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(1.45, 1.9, 24),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.72 }),
    )
    ring.rotation.x = -Math.PI / 2
    ring.position.y = baseY + 0.16
    group.add(ring)

    // 3D 建筑模型
    const model = buildLandmarkModel(node.type, palette.accent)
    model.position.y = baseY + 0.12
    model.traverse((child) => {
      if (child.isMesh) {
        child.userData.nodeId = node.id
        clickableMeshes.push(child)
      }
    })
    group.add(model)

    group.position.set(Number(node.x || 0), 0, Number(node.z || 0))
    scene.add(group)

    nodeAnchors.set(node.id, {
      pos: new THREE.Vector3(Number(node.x || 0), baseY + 2.45, Number(node.z || 0)),
      groundPos: new THREE.Vector3(Number(node.x || 0), baseY + 0.45, Number(node.z || 0)),
      ring,
      group,
    })
  }

  // 路线容器
  routeGroup = new THREE.Group()
  scene.add(routeGroup)
  rebuildActiveRoute()

  // 自适应容器尺寸
  resizeObserver = new ResizeObserver(() => {
    if (!renderer || !camera || !canvasHostRef.value) return
    const w = canvasHostRef.value.clientWidth || 720
    const h = canvasHostRef.value.clientHeight || 460
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
  })
  resizeObserver.observe(host)

  animate()
}

function rebuildActiveRoute() {
  if (!routeGroup) return
  while (routeGroup.children.length > 0) {
    routeGroup.remove(routeGroup.children[0])
  }
  activeCurve = null
  shuttleMesh = null
  shuttleT = 0

  const route = activeRoute.value
  if (!route || !route.stops?.length) return

  const pts = route.stops
    .map((sid) => nodeAnchors.get(sid)?.groundPos)
    .filter(Boolean)
    .map((v) => new THREE.Vector3(v.x, v.y + 0.35, v.z))

  if (pts.length < 2) return

  activeCurve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.35)
  const routeColor = new THREE.Color(route.color || '#f59e0b')

  // 发光立体路线管
  const tubeGeo = new THREE.TubeGeometry(activeCurve, Math.max(48, pts.length * 18), 0.28, 10, false)
  const tubeMat = new THREE.MeshStandardMaterial({
    color: routeColor,
    emissive: routeColor,
    emissiveIntensity: 0.42,
    roughness: 0.3,
  })
  const tube = new THREE.Mesh(tubeGeo, tubeMat)
  routeGroup.add(tube)

  // 移动观光车 / 导览光球
  const shuttleGroup = new THREE.Group()
  const body = new THREE.Mesh(
    new THREE.SphereGeometry(0.52, 16, 16),
    new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: routeColor, emissiveIntensity: 0.8 }),
  )
  const halo = new THREE.Mesh(
    new THREE.RingGeometry(0.65, 0.92, 20),
    new THREE.MeshBasicMaterial({ color: routeColor, side: THREE.DoubleSide, transparent: true, opacity: 0.85 }),
  )
  halo.rotation.x = -Math.PI / 2
  shuttleGroup.add(body, halo)
  routeGroup.add(shuttleGroup)
  shuttleMesh = shuttleGroup

  // 更新每个节点光环颜色
  for (const [nid, anchor] of nodeAnchors.entries()) {
    const inRoute = route.stops.includes(nid)
    anchor.ring.material.color.set(inRoute ? routeColor : new THREE.Color(0x94a3b8))
    anchor.ring.material.opacity = inRoute ? 0.9 : 0.35
  }
}

function updateProjectedLabels() {
  if (!camera || !canvasHostRef.value) return
  const w = canvasHostRef.value.clientWidth || 720
  const h = canvasHostRef.value.clientHeight || 460
  const routeStops = activeRoute.value?.stops || []
  const list = []

  for (const node of nodes.value) {
    const anchor = nodeAnchors.get(node.id)
    if (!anchor) continue
    const v = anchor.pos.clone().project(camera)
    const visible = v.z < 1 && v.x >= -1.08 && v.x <= 1.08 && v.y >= -1.08 && v.y <= 1.08
    list.push({
      id: node.id,
      name: node.name,
      is_must: node.is_must,
      stepIndex: routeStops.indexOf(node.id) + 1,
      x: (v.x * 0.5 + 0.5) * w,
      y: (-v.y * 0.5 + 0.5) * h,
      visible,
    })
  }
  projectedLabels.value = list
}

function animate() {
  rafId = requestAnimationFrame(animate)
  if (!renderer || !scene || !camera || !controls) return

  // 相机平滑飞行插值
  if (camAnim) {
    camAnim.progress = Math.min(1, camAnim.progress + 0.045)
    const ease = 1 - Math.pow(1 - camAnim.progress, 3)
    camera.position.lerpVectors(camAnim.fromPos, camAnim.toPos, ease)
    controls.target.lerpVectors(camAnim.fromTarget, camAnim.toTarget, ease)
    if (camAnim.progress >= 1) camAnim = null
  }

  controls.autoRotate = autoRotate.value && !camAnim
  controls.autoRotateSpeed = 1.0
  controls.update()

  // 路线导览车动画
  if (activeCurve && shuttleMesh) {
    shuttleT = (shuttleT + 0.0022) % 1
    const pt = activeCurve.getPointAt(shuttleT)
    shuttleMesh.position.set(pt.x, pt.y + 0.45, pt.z)
  }

  // 选中节点光环脉动
  const pulse = 1 + Math.sin(performance.now() * 0.005) * 0.14
  for (const [nid, anchor] of nodeAnchors.entries()) {
    const scale = selectedNode.value?.id === nid ? pulse * 1.25 : 1
    anchor.ring.scale.set(scale, scale, 1)
  }

  renderer.render(scene, camera)
  updateProjectedLabels()
}

function flyTo(toPos, toTarget) {
  if (!camera || !controls) return
  camAnim = {
    fromPos: camera.position.clone(),
    toPos: toPos.clone(),
    fromTarget: controls.target.clone(),
    toTarget: toTarget.clone(),
    progress: 0,
  }
}

function focusNode(nodeId) {
  const node = nodeById(nodeId)
  const anchor = nodeAnchors.get(nodeId)
  if (!node || !anchor) return
  selectedNode.value = node
  autoRotate.value = false
  const target = anchor.groundPos.clone()
  const pos = new THREE.Vector3(target.x + 8.5, target.y + 11.5, target.z + 11.5)
  flyTo(pos, target)
}

function resetCamera() {
  stopCruise()
  flyTo(new THREE.Vector3(0, 26, 30), new THREE.Vector3(0, 1.5, 0))
}

function setTopView() {
  stopCruise()
  flyTo(new THREE.Vector3(0, 40, 4), new THREE.Vector3(0, 0, 0))
}

function selectRoute(rid) {
  stopCruise()
  activeRouteId.value = rid
  rebuildActiveRoute()
  const firstStop = activeRoute.value?.stops?.[0]
  if (firstStop) {
    selectedNode.value = nodeById(firstStop)
  }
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

function onCanvasClick(event) {
  if (!renderer || !camera || !clickableMeshes.length) return
  const rect = renderer.domElement.getBoundingClientRect()
  const mouse = new THREE.Vector2(
    ((event.clientX - rect.left) / rect.width) * 2 - 1,
    -((event.clientY - rect.top) / rect.height) * 2 + 1,
  )
  const raycaster = new THREE.Raycaster()
  raycaster.setFromCamera(mouse, camera)
  const hits = raycaster.intersectObjects(clickableMeshes, false)
  if (hits.length > 0) {
    const nid = hits[0].object.userData.nodeId
    if (nid) focusNode(nid)
  }
}

function disposeScene() {
  stopCruise()
  if (rafId) cancelAnimationFrame(rafId)
  rafId = 0
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  if (controls) {
    controls.dispose()
    controls = null
  }
  if (renderer) {
    renderer.dispose()
    renderer = null
  }
  scene = null
  camera = null
}

watch(
  () => props.map3d,
  (val) => {
    activeRouteId.value = val?.routes?.[0]?.id || ''
    selectedNode.value = val?.nodes?.[0] || null
    setTimeout(() => buildScene(), 30)
  },
  { immediate: true, deep: true },
)

onMounted(() => {
  if (props.map3d) {
    buildScene()
  }
})

onBeforeUnmount(() => {
  disposeScene()
})
</script>

<style scoped>
.scenic-3d-wrap {
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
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
.route-meta { font-size: 11px; color: #64748b; font-weight: 400; }
.cam-actions { display: flex; flex-wrap: wrap; gap: 6px; }

.stage-box {
  position: relative;
  width: 100%;
  height: 470px;
  user-select: none;
  overflow: hidden;
}
.canvas-host { width: 100%; height: 100%; cursor: grab; }
.canvas-host:active { cursor: grabbing; }

.label-layer {
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
}
.pin-label {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1.5px solid rgba(255, 255, 255, 0.9);
  background: rgba(15, 23, 42, 0.78);
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  backdrop-filter: blur(6px);
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.22);
  transition: background 0.2s, border-color 0.2s;
}
.pin-label:hover { background: rgba(37, 99, 235, 0.94); }
.pin-label.selected {
  background: #2563eb;
  border-color: #fde047;
  z-index: 10;
  box-shadow: 0 0 0 3px rgba(253, 224, 71, 0.45);
}
.step-badge {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 800;
  color: #fff;
}

.hud-top-left {
  position: absolute;
  top: 14px;
  left: 14px;
  padding: 9px 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(226, 232, 240, 0.9);
  pointer-events: none;
}
.hud-title { font-size: 14px; font-weight: 700; color: #0f172a; }
.hud-sub { font-size: 11px; color: #64748b; margin-top: 2px; }

.node-card {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 300px;
  max-width: calc(100% - 28px);
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 14px;
  padding: 14px 16px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
  z-index: 15;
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
  font-size: 12px;
  color: #475569;
}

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
.stop-arrow { color: #94a3b8; font-weight: 700; }

.slide-fade-enter-active, .slide-fade-leave-active { transition: all 0.22s ease; }
.slide-fade-enter-from, .slide-fade-leave-to { opacity: 0; transform: translateX(12px); }
</style>
