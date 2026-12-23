import { ref, watchEffect } from 'vue'

const en = {
  title: 'What the IT job market asks for', period: '{n} jobs published from {from} to {to}',
  demo: 'Demo mode: all postings are fictional. The numbers show how the dashboard works, not the real market.',
  loading: 'Loading…', failed: 'The data could not be loaded. Try to reload the page.', updated: 'Updated {time}',
  directions: 'Demand by direction', directionsText: 'Share of all jobs. The change compares the last 28 days with the 28 days before, in percentage points. Grey changes are small enough to be random.',
  noHistory: 'The change appears after 8 weeks of collecting data.',
  direction: 'Direction', share: 'Share', byWeek: 'By week', change: 'Change', jobs: 'Jobs', weekOf: 'Week of {day}: {share}, {n} jobs',
  trend: 'Weekly share from {from} to {to}', tooFew: 'too few jobs',
  skills: 'Most wanted skills', skillsText: 'Share of jobs that name the skill.', skill: 'Skill', showAll: 'Show {n} skills', showLess: 'Show fewer',
  salaries: 'Salary by level', salariesText: 'US dollars a year before tax. The bar covers the middle half of the jobs, the line is the median. Counted on {n} jobs that state a salary.',
  level: 'Level', median: 'Median', middleHalf: 'Middle half',
  english: 'English', noEnglish: 'of jobs do not state a requirement for English', englishText: 'A posting written in English without such a requirement is counted here too.', whereRequired: 'Where English is required',
  formats: 'Work format', formatsText: 'Among jobs that state it.',
  quality: 'How much of the data is used', qualityText: '{loaded} postings loaded, {jobs} counted. Everything else is listed here with a reason.', reason: 'Reason', postings: 'Postings', result: 'Result',
  sources: 'Sources', sourcesText: 'Postings come from the public APIs of these sites. Only totals are shown here. For the jobs themselves, visit the source.',
  readBy: 'Texts read by: {n}',
  'd.backend': 'Backend', 'd.frontend': 'Frontend', 'd.fullstack': 'Full stack', 'd.mobile': 'Mobile', 'd.data': 'Data', 'd.ai_ml': 'AI and ML', 'd.devops': 'DevOps and cloud', 'd.qa': 'QA', 'd.security': 'Security', 'd.management': 'Management', 'd.other_it': 'Other IT',
  'l.intern': 'Intern', 'l.junior': 'Junior', 'l.middle': 'Middle', 'l.senior': 'Senior', 'l.lead': 'Lead',
  'e.basic': 'Basic', 'e.intermediate': 'Intermediate (B1)', 'e.upper_intermediate': 'Upper-intermediate (B2)', 'e.advanced': 'Advanced (C1)', 'e.fluent': 'Fluent', 'e.unspecified': 'Level not stated',
  'f.remote': 'Remote', 'f.hybrid': 'Hybrid', 'f.office': 'Office',
  'i.duplicate': 'Same job on another site or posted again', 'i.not_it': 'Not an IT job', 'i.missing_title': 'No title', 'i.missing_company': 'No company', 'i.missing_description': 'No description', 'i.future_date': 'Date in the future', 'i.not_extracted': 'Not read by AI yet',
  'i.salary_too_low': 'Salary is implausibly low', 'i.salary_too_high': 'Salary is implausibly high', 'i.salary_min_above_max': 'Lower limit of the salary is above the upper one', 'i.salary_unknown_currency': 'Unknown currency',
  'c.posting is not counted': 'job is not counted', 'c.posting is not counted yet': 'job waits for the next run', 'c.salary is ignored': 'job is counted without the salary',
}

export type Key = keyof typeof en

const uk: Record<Key, string> = {
  title: 'Чого вимагає ринок IT-вакансій', period: 'Вакансій: {n}, опубліковано з {from} до {to}',
  demo: 'Демо-режим: усі вакансії вигадані. Числа показують, як працює дашборд, а не справжній ринок.',
  loading: 'Завантаження…', failed: 'Не вдалося завантажити дані. Спробуйте перезавантажити сторінку.', updated: 'Оновлено {time}',
  directions: 'Попит за напрямами', directionsText: 'Частка від усіх вакансій. Зміна порівнює останні 28 днів із попередніми 28 днями, у відсоткових пунктах. Сірі зміни настільки малі, що можуть бути випадковими.',
  noHistory: 'Зміна з’явиться після 8 тижнів збору даних.',
  direction: 'Напрям', share: 'Частка', byWeek: 'За тижнями', change: 'Зміна', jobs: 'Вакансії', weekOf: 'Тиждень від {day}: {share}, вакансій: {n}',
  trend: 'Частка за тижнями: від {from} до {to}', tooFew: 'замало вакансій',
  skills: 'Найпотрібніші навички', skillsText: 'Частка вакансій, у яких названо навичку.', skill: 'Навичка', showAll: 'Показати {n} навичок', showLess: 'Показати менше',
  salaries: 'Зарплата за рівнями', salariesText: 'Долари США на рік до податків. Смуга охоплює середню половину вакансій, риска — медіана. Пораховано за вакансіями із зарплатою: {n}.',
  level: 'Рівень', median: 'Медіана', middleHalf: 'Середня половина',
  english: 'Англійська', noEnglish: 'вакансій не вказують вимогу до англійської', englishText: 'Сюди входять і вакансії, написані англійською, якщо окремої вимоги в них немає.', whereRequired: 'Де англійська потрібна',
  formats: 'Формат роботи', formatsText: 'Серед вакансій, де його вказано.',
  quality: 'Яка частина даних використана', qualityText: 'Завантажено вакансій: {loaded}, пораховано: {jobs}. Решта тут, із причиною.', reason: 'Причина', postings: 'Вакансії', result: 'Наслідок',
  sources: 'Джерела', sourcesText: 'Вакансії надходять із публічних API цих сайтів. Тут показано лише підсумки. Самі вакансії дивіться на сайті джерела.',
  readBy: 'Тексти читає: {n}',
  'd.backend': 'Backend', 'd.frontend': 'Frontend', 'd.fullstack': 'Full stack', 'd.mobile': 'Мобільна розробка', 'd.data': 'Дані', 'd.ai_ml': 'AI та ML', 'd.devops': 'DevOps і хмари', 'd.qa': 'QA', 'd.security': 'Безпека', 'd.management': 'Менеджмент', 'd.other_it': 'Інше в IT',
  'l.intern': 'Intern', 'l.junior': 'Junior', 'l.middle': 'Middle', 'l.senior': 'Senior', 'l.lead': 'Lead',
  'e.basic': 'Базова', 'e.intermediate': 'Середня (B1)', 'e.upper_intermediate': 'Вище середньої (B2)', 'e.advanced': 'Просунута (C1)', 'e.fluent': 'Вільна', 'e.unspecified': 'Рівень не вказано',
  'f.remote': 'Віддалено', 'f.hybrid': 'Гібридно', 'f.office': 'В офісі',
  'i.duplicate': 'Та сама вакансія на іншому сайті або повторно', 'i.not_it': 'Не IT-вакансія', 'i.missing_title': 'Немає назви', 'i.missing_company': 'Немає компанії', 'i.missing_description': 'Немає опису', 'i.future_date': 'Дата в майбутньому', 'i.not_extracted': 'AI ще не прочитав',
  'i.salary_too_low': 'Неправдоподібно низька зарплата', 'i.salary_too_high': 'Неправдоподібно висока зарплата', 'i.salary_min_above_max': 'Нижня межа зарплати більша за верхню', 'i.salary_unknown_currency': 'Невідома валюта',
  'c.posting is not counted': 'вакансію не пораховано', 'c.posting is not counted yet': 'вакансія чекає наступного запуску', 'c.salary is ignored': 'вакансію пораховано без зарплати',
}

const dictionaries = { en, uk }
export type Locale = keyof typeof dictionaries

const saved = localStorage.getItem('locale')
export const locale = ref<Locale>(
  saved === 'uk' || saved === 'en' ? saved : navigator.language.startsWith('uk') ? 'uk' : 'en',
)

watchEffect(() => {
  localStorage.setItem('locale', locale.value)
  document.documentElement.lang = locale.value
})

export function t(key: Key, values: Record<string, string | number> = {}): string {
  return dictionaries[locale.value][key].replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? ''))
}

/** Name of a value from the data. A value that has no translation yet is shown as it is. */
export function label(group: 'd' | 'l' | 'e' | 'f' | 'i' | 'c', value: string): string {
  const key = `${group}.${value}`
  return key in en ? t(key as Key) : value
}
