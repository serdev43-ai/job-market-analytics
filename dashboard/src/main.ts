import { createApp } from 'vue'
import App from './App.vue'
import './style.css'

// "npm run build:demo": the page for GitHub Pages, see src/demo.
if (import.meta.env.MODE === 'demo') (await import('./demo')).install()

createApp(App).mount('#app')
