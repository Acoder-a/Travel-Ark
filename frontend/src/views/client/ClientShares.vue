<template>
  <div class="community-page">
    <div class="community-head">
      <div>
        <h2>旅游分享与游记社区</h2>
        <p>浏览旅行者真实攻略、点赞评论互动，分享你的旅途见闻</p>
      </div>
      <div class="head-actions">
        <el-input
          v-model="keyword"
          placeholder="搜索游记标题 / 城市 / 标签"
          clearable
          style="width: 240px"
          @keyup.enter="load"
          @clear="load"
        />
        <el-button type="primary" @click="load">搜索</el-button>
        <el-button type="success" round @click="postDialog = true">+ 发布我的游记</el-button>
      </div>
    </div>

    <div v-loading="loading" class="masonry-grid">
      <div v-for="item in items" :key="item.id" class="story-card" @click="openDrawer(item)">
        <div class="story-top">
          <div class="story-badges">
            <el-tag v-if="item.is_pinned" size="small" type="warning" effect="dark">精华置顶</el-tag>
            <el-tag v-if="item.audit_status === 'PENDING'" size="small" type="info" effect="plain">我的投稿·审核中</el-tag>
            <el-tag v-else-if="item.audit_status === 'REJECTED'" size="small" type="danger" effect="plain">未通过审核</el-tag>
            <span v-if="item.spot_name" class="spot-chip">📍 {{ item.spot_city }} · {{ item.spot_name }}</span>
          </div>
          <span class="date-text">{{ item.created_at?.slice(0, 10) }}</span>
        </div>

        <h3>{{ item.title }}</h3>
        <div v-if="item.ai_summary" class="summary-pill">摘要：{{ item.ai_summary }}</div>
        <p class="story-content">{{ item.content }}</p>

        <div class="tag-row" v-if="item.tags">
          <span v-for="t in item.tags.split(',').filter(Boolean).slice(0, 4)" :key="t" class="hash-tag"># {{ t.trim() }}</span>
        </div>

        <div class="story-foot">
          <span class="author">✍️ {{ item.author_name || '旅行者' }}</span>
          <div class="interact-btns">
            <el-button size="small" plain round @click.stop="likeItem(item)">👍 {{ item.like_count }}</el-button>
            <el-button size="small" type="primary" plain round @click.stop="openDrawer(item)">💬 {{ item.comment_count || 0 }}</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 发布游记弹窗 -->
    <el-dialog v-model="postDialog" title="发布旅游分享与游记" width="540px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="游记标题"><el-input v-model="form.title" placeholder="例如：南京钟山风景区一日超顺路线实测" /></el-form-item>
        <el-form-item label="游玩正文"><el-input v-model="form.content" type="textarea" :rows="5" placeholder="分享你的真实行程、拍照机位、美食与避坑经验..." /></el-form-item>
        <el-form-item label="主题标签"><el-input v-model="form.tags" placeholder="多个标签用逗号分隔，留空将自动提炼" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="postDialog = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submitShare">提交发布</el-button>
      </template>
    </el-dialog>

    <!-- 游记详情与评论抽屉 -->
    <el-drawer v-model="drawerVisible" :title="current?.title || '游记详情'" size="480px">
      <div v-if="current" class="drawer-body">
        <div class="drawer-meta">
          <span>作者：{{ current.author_name }}</span>
          <span>发布于 {{ current.created_at?.slice(0, 10) }}</span>
        </div>
        <div v-if="current.ai_summary" class="drawer-summary">亮点速览：{{ current.ai_summary }}</div>
        <p class="drawer-text">{{ current.content }}</p>

        <div class="drawer-actions">
          <el-button type="primary" plain round @click="likeItem(current)">👍 点赞支持 ({{ current.like_count }})</el-button>
          <el-button v-if="current.spot_id" type="success" plain round @click="router.push(`/explore/spots/${current.spot_id}`)">
            查看关联景点手绘导览 →
          </el-button>
        </div>

        <el-divider>游客评论 ({{ comments.length }})</el-divider>
        <div class="comment-input">
          <el-input v-model="newComment" placeholder="写一条友善的旅行交流评论..." @keyup.enter="postComment" />
          <el-button type="primary" @click="postComment">发送</el-button>
        </div>
        <div v-for="c in comments" :key="c.id" class="comment-item">
          <div class="c-head">
            <strong>{{ c.author_name }}</strong>
            <small>{{ c.created_at?.slice(0, 10) }}</small>
          </div>
          <p>{{ c.content }}</p>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

const router = useRouter()
const loading = ref(false)
const items = ref([])
const keyword = ref('')

const postDialog = ref(false)
const posting = ref(false)
const form = reactive({ title: '', content: '', tags: '' })

const drawerVisible = ref(false)
const current = ref(null)
const comments = ref([])
const newComment = ref('')

async function load() {
  loading.value = true
  try {
    const res = await http.get('/shares', { params: { keyword: keyword.value } })
    items.value = res.items || []
  } finally {
    loading.value = false
  }
}

async function submitShare() {
  if (!form.title.trim() || !form.content.trim()) return ElMessage.warning('请填写游记标题和正文')
  posting.value = true
  try {
    await http.post('/shares', form)
    ElMessage.success('游记已提交！管理员审核通过后将展示在社区广场')
    form.title = ''
    form.content = ''
    form.tags = ''
    postDialog.value = false
    load()
  } finally {
    posting.value = false
  }
}

async function likeItem(item) {
  const res = await http.post(`/shares/${item.id}/like`)
  item.like_count = res.like_count
}

async function openDrawer(item) {
  current.value = item
  drawerVisible.value = true
  const res = await http.get(`/shares/${item.id}/comments`)
  comments.value = res.items || []
}

async function postComment() {
  if (!newComment.value.trim() || !current.value) return
  const saved = await http.post(`/shares/${current.value.id}/comments`, { content: newComment.value })
  comments.value.unshift(saved)
  current.value.comment_count = (current.value.comment_count || 0) + 1
  newComment.value = ''
  ElMessage.success('评论成功')
}

onMounted(load)
</script>

<style scoped>
.community-page { display: flex; flex-direction: column; gap: 20px; }
.community-head {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 18px;
  padding: 20px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
}
.community-head h2 { margin: 0; font-size: 20px; color: #0f172a; }
.community-head p { margin: 4px 0 0; font-size: 13px; color: #64748b; }
.head-actions { display: flex; flex-wrap: wrap; gap: 10px; }

.masonry-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 18px; }
.story-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 18px 20px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  flex-direction: column;
}
.story-card:hover { border-color: #93c5fd; transform: translateY(-3px); box-shadow: 0 12px 26px rgba(15, 23, 42, 0.08); }
.story-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.story-badges { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
.spot-chip { font-size: 12px; color: #2563eb; font-weight: 600; }
.date-text { font-size: 12px; color: #94a3b8; }
.story-card h3 { margin: 0 0 10px; font-size: 16px; color: #0f172a; line-height: 1.45; }
.summary-pill {
  background: #f0f9ff;
  color: #0369a1;
  font-size: 12px;
  padding: 7px 10px;
  border-radius: 10px;
  margin-bottom: 10px;
  line-height: 1.5;
}
.story-content {
  margin: 0 0 12px;
  font-size: 13px;
  color: #475569;
  line-height: 1.65;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.tag-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.hash-tag { font-size: 12px; color: #64748b; background: #f1f5f9; padding: 2px 8px; border-radius: 999px; }
.story-foot { display: flex; justify-content: space-between; align-items: center; padding-top: 10px; border-top: 1px solid #f1f5f9; }
.author { font-size: 13px; color: #334155; font-weight: 600; }
.interact-btns { display: flex; gap: 6px; }

.drawer-meta { display: flex; justify-content: space-between; font-size: 12px; color: #64748b; margin-bottom: 12px; }
.drawer-summary { background: #ecfdf5; color: #065f46; padding: 10px 12px; border-radius: 10px; font-size: 13px; margin-bottom: 14px; }
.drawer-text { font-size: 14px; color: #1e293b; line-height: 1.85; white-space: pre-wrap; }
.drawer-actions { display: flex; gap: 10px; margin-top: 14px; flex-wrap: wrap; }
.comment-input { display: flex; gap: 8px; margin-bottom: 14px; }
.comment-item { padding: 10px 12px; background: #f8fafc; border-radius: 10px; margin-bottom: 8px; }
.c-head { display: flex; justify-content: space-between; font-size: 12px; color: #64748b; margin-bottom: 4px; }
.c-head strong { color: #0f172a; }
.comment-item p { margin: 0; font-size: 13px; color: #334155; }
</style>
