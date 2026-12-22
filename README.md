# 智旅方舟（Travel Ark）· 智慧文旅与实景导览平台

> **前后端分离架构**：Vue 3（组合式 API）+ Vite + Element Plus + ECharts 5 + Leaflet + Python FastAPI + SQLite/MySQL  
> **智能引擎与地图**：Qwen（千问）大模型 + **百度地图官方 Streamable HTTP MCP**（`map_directions` / `map_weather` / `map_geocode`）+ 百度跨城交通 API

---

## 核心亮点

### 1. 双端彻底分离（游客 C 端 vs 管理 B 端）
- **普通用户端（`/explore/*`，顶部导航文旅门户）**：发现首页、132 个景点探索（手绘水彩插画封面）、实景导览详情页、口碑榜单、智能行程规划、游记社区与个人旅行空间（收藏/打卡足迹/我的行程/我的游记）。普通用户端**完全隐藏**底层 AI 调用监控与运维指标，严格遵循 RBAC 权限隔离。
- **管理员端（`/admin/*`，侧边栏运营后台）**：运营数据大屏（KPI / 城市分布 / 分类占比 / 7 天趋势 / Top10 榜单 / AI 与 MCP 调用监控）、景点信息 CRUD 与百度 POI 一键同步、榜单管理、全量行程管理、游记审核与置顶、**用户权限管理（账号启停）**。

### 2. 真实地理实景导览 + 百度地图官方 MCP
- **真实建筑与路网**：基于 Leaflet + 高德高清矢量/卫星底图，支持 **🎨 实景漫画风 / 🛰️ 卫星实景** 一键切换。
- **精准子景点坐标**：旗舰景区（上海迪士尼度假区、钟山风景区·中山陵、故宫博物院、杭州西湖）人工精校真实 GCJ-02 建筑坐标；其余景区自动通过百度地图 Place API 检索周边真实子景点并做 `BD-09 → GCJ-02` 纠偏缓存。
- **真实道路轨迹与交通耗时（`map_directions`）**：支持 **🚶 步行 / 🚲 骑行 / 🚗 驾车** 实时切换，绘制真实路网轨迹并展示逐段距离与交通耗时，配合动态行驶小巴与沿路自动漫游。
- **实时天气与预报（`map_weather`）**：景区导览页与智能行程规划同步显示目的地实时温度、湿度、风力与未来预报。

### 3. 智能行程规划（机票 / 高铁比价 + 免费托运行李识别）
- 支持输入**出发城市、目的地、出发日期、天数、人数、预算、出行偏好与跨城交通偏好**（智能对比 / 高铁优先 / 飞机优先）。
- 自动查询真实航班与高铁/动车车次、起降站点、参考票价与总耗时，并智能标注：
  - 全服务航司（国航/东航/南航/海航/川航/深航/厦航等）：`✅ 含免费托运 20kg`
  - 廉航/低成本航司（春秋/九元/中联航/西部/祥鹏/首都航空等）：`⚠️ 廉航·通常无免费托运`
  - 高铁/动车：`✅ 免费行李 20kg`
- 结合本地真实景点库、实时天气与跨城方案生成结构化逐日行程、五维预算分配与避坑建议，并支持**一键打印 / 导出 PDF 行程单**。
- 普通用户仅查看和管理自己的历史行程，管理员可查看全部。

---

## 快速启动

### 1. 环境要求
- Python 3.11+
- Node.js 18+

### 2. 配置密钥（可选）
在 `backend/.env` 中配置（参考 `backend/.env.example`）：
```env
QNAI_BASE_URL=https://api.qnaigc.com/v1
QNAI_API_KEY=your_qwen_api_key
BAIDU_MAPS_API_KEY=your_baidu_maps_ak
```
> 未配置密钥时系统仍可离线运行，自动启用本地规则兜底。

### 3. 启动后端（端口 `8080`）
```bash
cd backend
pip install -r requirements.txt
pip install mcp
python run.py
```
- API 接口文档（Swagger）：http://127.0.0.1:8080/docs

### 4. 启动前端（端口 `5173`）
```bash
cd frontend
npm install
npm run dev
```
- 访问地址：http://localhost:5173/

### 5. 默认演示账号
| 角色 | 用户名 | 密码 | 登录后入口 |
|---|---|---|---|
| **管理员** | `admin` | `admin123` | `/admin/dashboard`（运营后台） |
| **普通用户** | `traveler` | `123456` | `/explore/home`（文旅门户） |

---

## 目录结构

```text
Travel-Ark/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 路由（认证/用户/景点/排行/行程/分享/大屏/MCP路线）
│   │   ├── db.py                # SQLite 初始化、表结构与缓存表（mcp_cache / spot_real_pois）
│   │   ├── seed_spots.py        # 132 个全国热门景点种子数据（覆盖 54 城市）
│   │   ├── spot_guides.py       # 全景点深度游玩攻略与主题导览数据
│   │   ├── real_map_service.py  # 真实 GCJ-02 子景点坐标与路线串联服务
│   │   ├── baidu_mcp.py         # 百度地图官方 MCP 客户端 + 跨城机票/高铁与免费托运判定
│   │   └── ai_service.py        # Qwen 模型调用（推荐语/游记摘要/逐日行程）
│   └── run.py
└── frontend/
    ├── public/maps/             # 7 套手绘水彩主题景区插画封面
    └── src/
        ├── layout/              # ClientLayout.vue（游客端） / AdminLayout.vue（管理端）
        ├── components/          # ScenicComicMap.vue（Leaflet 实景漫画风/卫星导览）
        ├── utils/spotCover.js   # 景点插画封面智能匹配
        └── views/               # 管理后台视图 + views/client/（游客端专属视图）
```
