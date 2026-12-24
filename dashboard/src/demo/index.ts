import { watchEffect } from 'vue'
import { locale } from '../i18n'
import './demo.css'

const CODE = 'https://github.com/serdev43-ai/job-market-analytics'
const TEXTS = {
  en: { about: 'Browser demo: the result of one run of the whole pipeline on invented postings. The skills were read by free rules, not by Claude. There is no daily refresh here.', code: 'Full version and code' },
  uk: { about: 'Демо в браузері: результат одного запуску всього конвеєра на вигаданих вакансіях. Навички розпізнали безкоштовні правила, а не Claude. Щоденного оновлення тут немає.', code: 'Повна версія і код' },
}

/** The page already works without a server: it needs one JSON file. Here it only gets an explanation. */
export function install() {
  const bar = document.createElement('aside')
  bar.className = 'demo-bar'
  const about = document.createElement('span')
  const code = document.createElement('a')
  code.href = CODE
  bar.append(about, code)
  document.body.prepend(bar)
  watchEffect(() => {
    about.textContent = TEXTS[locale.value].about
    code.textContent = TEXTS[locale.value].code
  })
}
