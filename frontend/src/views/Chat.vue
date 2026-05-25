<template>
  <div>
    <h2 class="mb-1">ИИ-ассистент</h2>
    <div class="chat-container card">
      <div class="messages" ref="messagesEl">
        <div v-for="(msg, i) in messages" :key="i" :class="['message', msg.role]">
          <p>{{ msg.content }}</p>
          <div v-if="msg.sources && msg.sources.length" class="sources">
            <small>Источники:</small>
            <span v-for="s in msg.sources" :key="s.equipment_id" class="badge badge-info">
              {{ s.text?.substring(0, 40) }}...
            </span>
          </div>
        </div>
      </div>
      <form @submit.prevent="send" class="chat-input">
        <input v-model="query" placeholder="Спросите про технику..." />
        <button type="submit" class="btn-primary" :disabled="loading">
          {{ loading ? '...' : 'Отправить' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import api from '@/api'

const query = ref('')
const messages = ref([
  { role: 'assistant', content: 'Здравствуйте! Я ИИ-ассистент VERA-Rent. Спросите меня о характеристиках строительной техники.' }
])
const loading = ref(false)
const messagesEl = ref(null)

async function send() {
  if (!query.value.trim()) return
  const q = query.value
  messages.value.push({ role: 'user', content: q })
  query.value = ''
  loading.value = true
  await nextTick()
  messagesEl.value?.scrollTo(0, messagesEl.value.scrollHeight)

  try {
    const { data } = await api.post('/genai/chat', { query: q, session_id: 'web' })
    messages.value.push({ role: 'assistant', content: data.answer, sources: data.sources })
  } catch (e) {
    messages.value.push({ role: 'assistant', content: 'Ошибка: ' + (e.response?.data?.error || 'не удалось получить ответ') })
  }
  loading.value = false
  await nextTick()
  messagesEl.value?.scrollTo(0, messagesEl.value.scrollHeight)
}
</script>

<style scoped>
.chat-container { display: flex; flex-direction: column; height: 70vh; }
.messages { flex: 1; overflow-y: auto; padding: 1rem; }
.message { margin-bottom: 1rem; padding: .8rem; border-radius: var(--radius); }
.message.user { background: var(--primary); color: white; margin-left: 20%; }
.message.assistant { background: var(--gray-100); margin-right: 20%; }
.sources { margin-top: .5rem; display: flex; gap: .3rem; flex-wrap: wrap; }
.chat-input { display: flex; gap: .5rem; padding: 1rem; border-top: 1px solid var(--gray-200); }
.chat-input input { flex: 1; padding: .6rem; border: 1px solid var(--gray-300); border-radius: var(--radius); }
</style>
