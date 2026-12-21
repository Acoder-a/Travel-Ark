# 智慧旅游网后台管理系统 · 架构与实现设计文档（Python + Vue 3 + AI Agent 版）

> **课程方向**：旅游网后台管理系统（实践周期：2026.12.21 – 2026.12.25）  
> **核心策略**：采用 **Vue 3（组合式 API）+ Python FastAPI + MySQL/SQLite** 前后端分离架构，深度复用现有 `e:\毕设设计` 中的 **LangGraph 旅行规划 Agent、百度地图官方 MCP、Qwen（千问）大模型与脱敏运营统计** 核心能力，在 5 天内交付远超传统增删改查的「AI 驱动智慧旅游网后台管理系统」。

---

## 1. 总体系统架构

```mermaid
flowchart TB
    subgraph FE["1. 前端管理后台 (Vue 3 组合式 API + Vite + Element Plus + ECharts 5)"]
        F1["登录 / 注册 & JWT 权限守卫"]
        F2["景点推荐管理 (CRUD / 偏好标签 / AI推荐语)"]
        F3["热门景点排行 (综合热度公式 / 榜单干预)"]
        F4["AI 旅游建议工作台 (自然语言/表单 → 逐日行程与预算)"]
        F5["旅游分享与游记审核 (图文发布 / 审核 / 置顶 / 评论)"]
        F6["旅游数据分析可视化大屏 (ECharts 柱状/饼图/折线/榜单)"]
    end

    subgraph BE["2. Python 业务后端 (FastAPI + Pydantic + SQLite/MySQL)"]
        API["API 路由层 (api/)<br/>JWT 鉴权 · 角色校验 · 统一异常与响应格式 · X-Request-Id"]
        SVC["业务服务层 (services/)<br/>UserService · SpotService · RankingService<br/>AdviceService · ShareService · AnalyticsService"]
        REPO["数据仓储层 (db/)<br/>统一 CRUD · 分页检索 · 聚合统计"]
        API --> SVC --> REPO
    end

    subgraph AI["3. AI 智能引擎层（直接复用 e:\毕设设计 现有能力）"]
        QWEN["Qwen 千问模型 (qwen3.7-flash / plus)<br/>景点推荐语生成 · 游记摘要与标签提炼 · 需求抽取"]
        AGENT["LangGraph 8 节点旅行规划 Agent<br/>百度地图 MCP 真实 POI · 跨城/市内交通 · 天气 · 冲突重排 · 五维预算"]
    end

    subgraph DB["4. 数据存储层"]
        SQL[("SQLite (零配置开箱即用) / MySQL 8.0 (生产切换)<br/>6 张核心业务表 + AI 调用审计表")]
    end

    FE <-->|"Axios + JSON + Bearer JWT"| API
    REPO <--> SQL
    SVC <-->|"直连复用 / HTTP"| AI
```

### 为什么选 Python（FastAPI）+ Vue 3？
1. **零跨语言摩擦，100% 复用现有王炸功能**：直接调用 `e:\毕设设计\backend\miaoban` 里已跑通的 **Qwen 模型客户端、百度地图 MCP 旅行规划 8 节点 LangGraph、防幻觉校验器与脱敏统计引擎**；
2. **开发效率极高，契合 5 天实训节奏**：FastAPI 自带 Swagger/OpenAPI 交互式接口文档（`/docs`），答辩现场可直接演示前后端与 API 联调；
3. **同时兼容单机零配置与 MySQL**：默认用 SQLite 开箱即用（免去现场配 MySQL 踩坑），同时保留标准 `init.sql` 支持一键切换 MySQL 8.0。

---

## 2. 技术选型清单

| 层级 | 技术栈 | 说明 |
|---|---|---|
| **前端框架** | Vue 3（`<script setup>` 组合式 API）+ Vite + Vue Router + Pinia | 现代化组件化开发，高可维护性 |
| **UI 与可视化** | Element Plus + **ECharts 5** | 企业级后台表格/弹窗 + 数据分析可视化大屏 |
| **后端框架** | **Python 3.12 + FastAPI + Uvicorn + Pydantic v2** | 异步高性能、强类型入参校验、自动生成 `/docs` |
| **数据库** | **SQLite（默认免配置）/ MySQL 8.0（标准 SQL 兼容）** | 统一仓储封装，预置 **60+ 全国热门城市经典旅游景点**（含真实经纬度、票价、开放时间、分类、评分与热度）+ 丰富示例游记 |
| **鉴权与安全** | JWT (`PyJWT` / `HMAC-SHA256`) + 密码加盐哈希 + RBAC 角色（`ADMIN`/`USER`） | 登录注册、管理员审核权限、接口防越权 |
| **AI 核心能力** | **Qwen (`qwen/qwen3.7-flash` & `plus`) + LangGraph + 百度地图 MCP** | 复用现有 `e:\毕设设计` 配置，支持真实 POI、交通、天气与预算 |

---

## 3. 六大核心业务模块与现有功能复用映射

| # | 实训大纲模块 | 后台核心功能 | 复用 `e:\毕设设计` 的亮点能力 |
|---|---|---|---|
| **1** | **用户注册及登录** | 注册、登录、JWT 鉴权、管理员/普通用户角色区分、用户列表与启停状态管理 | 复用账户鉴权、密码安全哈希与 Token 拦截机制 |
| **2** | **旅游景点推荐信息** | 景点 CRUD、多条件分页检索（城市/分类/价格/评分）、上下架、**预置 60+ 全国热门景点库（覆盖北京/上海/南京/杭州/成都/重庆/西安/青岛/三亚/桂林/苏州/厦门/丽江/武汉/长沙/哈尔滨/秦皇岛北戴河等 18+ 热门旅游城市）**、**AI 一键生成景点推荐语**、**一键从百度地图批量同步任意城市热门 POI** | 复用 `travel/provider.py` 百度地图 POI 检索与 `qwen3.7-flash` 极速非思考模式（0.6s 响应） |
| **3** | **热门景点排行** | 综合热度算法：`hot_score = rating * 20 + view_count * 0.3 + favorite_count * 1.5`；支持按城市/标签筛选 Top10 榜单、管理员置顶/权重微调 | 实时排序 + 联动可视化大屏 |
| **4** | **旅游建议（核心亮点）** | 输入目的地、天数、人数、预算、偏好（自然/人文/美食/亲子/拍照）→ 一键生成**逐日行程、景点停留时长、交通建议、五维预算分配与出行避坑建议**，支持保存与后台管理 | **直接复用 `travel/workflow.py` 8 节点 LangGraph 旅行规划引擎**（防幻觉 ID 排序 + 营业时间校验 + 百度地图天气/路线） |
| **5** | **旅游分享管理** | 发布旅游游记/打卡图文、点赞收藏、评论互动；后台**审核流（待审核 → 通过 / 驳回）**、置顶精华、删除、**AI 自动提炼游记摘要与标签** | 借鉴现有 `video_digest.py` 与 `chronicle.py` 的结构化摘要与内容脱敏思路 |
| **6** | **旅游数据分析与可视化** | ECharts 后台总览大屏：① 核心 KPI 卡片（用户数/景点数/游记数/AI规划数）；② 热门城市景点分布柱状图；③ 景点分类占比环形图；④ 近 7 天浏览与分享趋势折线图；⑤ 热门景点 Top10 横向条形图；⑥ AI 调用成功率与耗时监控 | 借鉴现有 `OpsOverview` 脱敏运营统计面板与 `X-Request-Id` 审计日志 |

---

## 4. 数据库表设计（6 张核心表）

```sql
-- 1. 用户表
CREATE TABLE IF NOT EXISTS sys_user (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  nickname VARCHAR(64) NOT NULL,
  role VARCHAR(16) NOT NULL DEFAULT 'USER',      -- ADMIN / USER
  status INTEGER NOT NULL DEFAULT 1,             -- 1 正常 / 0 禁用
  created_at TEXT NOT NULL
);

-- 2. 旅游景点表
CREATE TABLE IF NOT EXISTS scenic_spot (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name VARCHAR(120) NOT NULL,
  city VARCHAR(64) NOT NULL,
  category VARCHAR(32) NOT NULL,                 -- 自然风光/人文历史/美食街区/亲子休闲/网红打卡
  address VARCHAR(255) DEFAULT '',
  lng REAL,
  lat REAL,
  ticket_price REAL NOT NULL DEFAULT 0,
  open_hours VARCHAR(64) DEFAULT '08:30-17:30',
  rating REAL NOT NULL DEFAULT 4.5,
  view_count INTEGER NOT NULL DEFAULT 0,
  favorite_count INTEGER NOT NULL DEFAULT 0,
  hot_score REAL NOT NULL DEFAULT 90.0,
  cover_url TEXT DEFAULT '',
  description TEXT DEFAULT '',
  ai_recommend_reason TEXT DEFAULT '',
  status INTEGER NOT NULL DEFAULT 1,             -- 1 上架 / 0 下架
  created_at TEXT NOT NULL
);

-- 3. AI 旅游建议 / 行程方案表
CREATE TABLE IF NOT EXISTS travel_advice (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  destination VARCHAR(64) NOT NULL,
  days INTEGER NOT NULL DEFAULT 3,
  people INTEGER NOT NULL DEFAULT 2,
  budget REAL NOT NULL DEFAULT 3000,
  preferences VARCHAR(255) DEFAULT '',
  summary TEXT DEFAULT '',
  plan_json TEXT NOT NULL,                       -- 每日行程、交通、天气、五维预算 JSON
  source_mode VARCHAR(32) NOT NULL DEFAULT 'AI_QWEN',
  created_at TEXT NOT NULL
);

-- 4. 旅游分享 / 游记表
CREATE TABLE IF NOT EXISTS travel_share (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  spot_id INTEGER,
  title VARCHAR(120) NOT NULL,
  content TEXT NOT NULL,
  ai_summary TEXT DEFAULT '',
  tags VARCHAR(255) DEFAULT '',
  images_json TEXT DEFAULT '[]',
  like_count INTEGER NOT NULL DEFAULT 0,
  view_count INTEGER NOT NULL DEFAULT 0,
  audit_status VARCHAR(16) NOT NULL DEFAULT 'PENDING', -- PENDING / APPROVED / REJECTED
  is_pinned INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

-- 5. 旅游分享评论表
CREATE TABLE IF NOT EXISTS travel_share_comment (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  share_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  content VARCHAR(500) NOT NULL,
  created_at TEXT NOT NULL
);

-- 6. AI 调用与运营统计日志表
CREATE TABLE IF NOT EXISTS ai_call_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  scene VARCHAR(32) NOT NULL,                    -- ADVICE / RECOMMEND / SHARE_SUMMARY / POI_SYNC
  model_name VARCHAR(64) NOT NULL,
  duration_ms INTEGER NOT NULL DEFAULT 0,
  status VARCHAR(16) NOT NULL DEFAULT 'succeeded',
  created_at TEXT NOT NULL
);
```

---

## 5. RESTful API 接口规划

| 模块 | 方法与路径 | 说明 |
|---|---|---|
| **认证** | `POST /api/auth/register`、`POST /api/auth/login`、`GET /api/auth/me` | 用户注册、登录签发 Token、获取当前身份 |
| **用户管理** | `GET /api/users`、`PATCH /api/users/{id}/status` | 管理员查看用户列表、启停账号 |
| **景点推荐** | `GET /api/spots`、`POST /api/spots`、`PUT /api/spots/{id}`、`DELETE /api/spots/{id}` | 分页筛选、增删改查、上下架 |
| **景点 AI 增强** | `POST /api/spots/{id}/ai-recommend`、`POST /api/spots/sync-poi` | Qwen 一键生成推荐语 / 百度地图同步真实景点 |
| **热门排行** | `GET /api/rankings/spots`、`POST /api/spots/{id}/interact` | 按热度公式取 Top10/20 排行、模拟浏览/收藏更新热度 |
| **AI 旅游建议** | `GET /api/advice`、`POST /api/advice/generate`、`DELETE /api/advice/{id}` | 调用 Qwen / 复用旅行规划 Agent 生成并保存行程建议 |
| **旅游分享** | `GET /api/shares`、`POST /api/shares`、`PATCH /api/shares/{id}/audit`、`PATCH /api/shares/{id}/pin`、`DELETE /api/shares/{id}` | 游记发布、AI 提炼摘要、审核通过/驳回、置顶精华 |
| **评论互动** | `GET /api/shares/{id}/comments`、`POST /api/shares/{id}/comments` | 查看与发表游记评论 |
| **数据分析大屏** | `GET /api/analytics/dashboard` | 一次性返回 KPI、城市分布、类别占比、7 天趋势、Top10 排行、AI 调用统计 |

---

## 6. 项目目录结构

```text
E:\毕设设计\travel-admin\
├── backend/                      # Python FastAPI 后端
│   ├── app/
│   │   ├── main.py               # FastAPI 入口、CORS、生命周期、初始化示例数据
│   │   ├── config.py             # 自动复用 E:\毕设设计\backend\.env 中的 QNAI/百度地图 Key
│   │   ├── db.py                 # 数据库连接、建表与 60+ 全国热门景点种子数据（覆盖 18+ 旅游城市）
│   │   ├── auth.py               # JWT 签发校验、密码哈希、管理员权限依赖
│   │   ├── ai_service.py         # Qwen 千问调用 + 百度地图 POI/旅行规划复用
│   │   └── routers/              # auth / spots / rankings / advice / shares / analytics
│   └── requirements.txt
├── frontend/                     # Vue 3 + Vite + Element Plus + ECharts 5
│   ├── package.json
│   └── src/
│       ├── api/http.js           # Axios 拦截器（自动带 Bearer Token）
│       ├── router/index.js       # 路由与登录守卫
│       ├── layout/AdminLayout.vue# 侧边导航 + 顶部栏
│       └── views/
│           ├── Login.vue         # 登录与注册
│           ├── Dashboard.vue     # 旅游数据分析可视化大屏 (ECharts)
│           ├── Spots.vue         # 旅游景点推荐管理
│           ├── Ranking.vue       # 热门景点排行
│           ├── Advice.vue        # AI 旅游建议与行程规划
│           └── Shares.vue        # 旅游分享与游记审核
└── sql/
    └── init.sql                  # 标准建表与初始化数据脚本
```

---

## 7. 5 天实训分工与答辩拿分指南

### 小组分工建议（5~8 人）
- **组长（1 人）**：总体架构设计、接口契约联调、Git 合并、答辩主讲与演示；
- **后端组（2 人）**：FastAPI 路由/鉴权/MySQL 建表与分页 + AI 千问与百度地图旅行建议接入；
- **前端组（2~3 人）**：Vue 3 后台框架/景点与排行页 + 旅游分享审核页 + ECharts 数据大屏；
- **测试与文档组（1~2 人）**：接口联调测试、实训报告撰写、答辩 PPT 制作与演示视频录制。

### 答辩 PPT 核心 6 页结构（占考核 20 分）
1. **项目背景与痛点**：传统旅游后台只有静态录入 → 升级为「AI 赋能智慧旅游管理台」；
2. **系统总体架构图**：展示本文第 1 节 Mermaid 架构图（强调前后端分离 + AI 智能引擎层）；
3. **数据库与接口设计**：展示 6 张表 ER 关系与 FastAPI Swagger `/docs`；
4. **核心功能现场演示**：登录 → 景点管理与 AI 生成推荐语 → 热门排行 → **现场输入“南京 3 天亲子游”生成 AI 逐日行程与预算** → 游记审核 → **ECharts 可视化大屏**；
5. **技术亮点与防幻觉设计**：真实地理 POI 数据绑定、非思考极速响应（0.6s）、AI 调用审计与脱敏监控；
6. **团队分工与总结展望**。
