import 'vuestic-ui/css'
import '@/assets/main.css'

import { createPinia } from 'pinia'
import { createApp } from 'vue'
import { createVuesticEssential } from 'vuestic-ui'

import App from '@/App.vue'
import router from '@/router'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(
  createVuesticEssential({
    config: {
      colors: {
        variables: {
          primary: '#15803d',
          secondary: '#475569',
          success: '#16a34a',
          info: '#0284c7',
          danger: '#dc2626',
          warning: '#d97706',
        },
      },
    },
  }),
)

app.mount('#app')
