<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { dateTime, day, percent, points, thousands } from './format'
import { label, locale, t } from './i18n'
import TrendLine from './TrendLine.vue'
import type { Dashboard } from './types'

const SHORT_LIST = 15
const SITES: Record<string, [string, string]> = {
  jobicy: ['Jobicy', 'https://jobicy.com'],
  himalayas: ['Himalayas', 'https://himalayas.app'],
  arbeitnow: ['Arbeitnow', 'https://www.arbeitnow.com'],
}

const data = ref<Dashboard | null>(null)
const failed = ref(false)
const allSkills = ref(false)

const skills = computed(() => data.value!.skills.slice(0, allSkills.value ? undefined : SHORT_LIST))
const maxSkill = computed(() => Math.max(...data.value!.skills.map((item) => item.share)))
const maxDirection = computed(() => Math.max(...data.value!.directions.map((item) => item.share)))
const maxWeek = computed(() => Math.max(...data.value!.weeks.map((item) => item.share)))
const weeksOf = (direction: string) => data.value!.weeks.filter((item) => item.direction === direction)

// A round end of the scale, so the axis labels are round too.
const maxSalary = computed(() => Math.ceil(Math.max(...data.value!.salaries.map((item) => item.high_usd)) / 50000) * 50000)
const onScale = (usd: number) => `${(100 * usd) / maxSalary.value}%`

const noEnglish = computed(() => {
  const found = data.value!.english.find((item) => item.english_level === 'not_required')
  return percent((found?.jobs ?? 0) / data.value!.totals.jobs)
})
const ENGLISH = ['basic', 'intermediate', 'upper_intermediate', 'advanced', 'fluent', 'unspecified']
const english = computed(() => {
  const rows = data.value!.english.filter((item) => item.english_level !== 'not_required')
  const sum = rows.reduce((total, item) => total + item.jobs, 0)
  return rows
    .map((item) => ({ name: item.english_level, share: item.jobs / sum }))
    .sort((a, b) => ENGLISH.indexOf(a.name) - ENGLISH.indexOf(b.name))
})
const formats = computed(() => {
  const sum = data.value!.formats.reduce((total, item) => total + item.jobs, 0)
  return data.value!.formats.map((item) => ({ name: item.work_format, share: item.jobs / sum }))
})

onMounted(async () => {
  try {
    const response = await fetch(`${import.meta.env.BASE_URL}data/dashboard.json`)
    if (!response.ok) throw new Error(String(response.status))
    data.value = await response.json()
  } catch {
    failed.value = true
  }
})
</script>

<template>
  <header class="top">
    <strong>Job Market Analytics</strong>
    <button type="button" :lang="locale === 'en' ? 'uk' : 'en'" @click="locale = locale === 'en' ? 'uk' : 'en'">
      {{ locale === 'en' ? 'Українська' : 'English' }}
    </button>
  </header>

  <main>
    <p v-if="failed" class="error" role="alert">{{ t('failed') }}</p>
    <p v-else-if="!data" class="soft">{{ t('loading') }}</p>
    <template v-else>
      <h1>{{ t('title') }}</h1>
      <p class="soft">
        {{ t('period', { n: data.totals.jobs, from: day(data.totals.first_day), to: day(data.totals.last_day, true) }) }}
      </p>
      <p v-if="data.mode === 'demo'" class="note">{{ t('demo') }}</p>

      <section aria-labelledby="directions">
        <h2 id="directions">{{ t('directions') }}</h2>
        <p class="soft">{{ t('directionsText') }}<template v-if="!data.enough_history"> {{ t('noHistory') }}</template></p>
        <table class="demand">
          <thead>
            <tr>
              <th>{{ t('direction') }}</th>
              <th>{{ t('share') }}</th>
              <th class="wide">{{ t('byWeek') }}</th>
              <th class="number">{{ t('change') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in data.directions" :key="item.direction">
              <th scope="row">{{ label('d', item.direction) }}</th>
              <td>
                <span class="track"><i :style="{ width: `${(78 * item.share) / maxDirection}%` }" />{{ percent(item.share) }}</span>
              </td>
              <td class="wide"><TrendLine :weeks="weeksOf(item.direction)" :max="maxWeek" /></td>
              <td class="number" :class="{ unclear: !item.is_clear }">
                {{ item.change !== null ? points(item.change) : data.enough_history ? t('tooFew') : '–' }}
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <div class="columns">
        <section aria-labelledby="skills">
          <h2 id="skills">{{ t('skills') }}</h2>
          <p class="soft">{{ t('skillsText') }}</p>
          <table class="demand skills">
            <thead>
              <tr>
                <th>{{ t('skill') }}</th>
                <th>{{ t('share') }}</th>
                <th class="number">{{ t('change') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in skills" :key="item.skill">
                <th scope="row">{{ item.skill }}</th>
                <td>
                  <span class="track"><i :style="{ width: `${(78 * item.share) / maxSkill}%` }" />{{ percent(item.share) }}</span>
                </td>
                <td class="number" :class="{ unclear: !item.is_clear }">
                  {{ item.change === null ? '–' : points(item.change) }}
                </td>
              </tr>
            </tbody>
          </table>
          <button v-if="data.skills.length > SHORT_LIST" type="button" class="more" @click="allSkills = !allSkills">
            {{ allSkills ? t('showLess') : t('showAll', { n: data.skills.length }) }}
          </button>
        </section>

        <div>
          <section aria-labelledby="salaries">
            <h2 id="salaries">{{ t('salaries') }}</h2>
            <p class="soft">{{ t('salariesText', { n: data.totals.with_salary }) }}</p>
            <table class="salaries">
              <thead>
                <tr>
                  <th>{{ t('level') }}</th>
                  <th>{{ t('middleHalf') }}</th>
                  <th class="number">{{ t('median') }}</th>
                  <th class="number">{{ t('jobs') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in data.salaries" :key="item.seniority">
                  <th scope="row">{{ label('l', item.seniority) }}</th>
                  <td>
                    <span class="range" :title="`${thousands(item.low_usd)} – ${thousands(item.high_usd)}`">
                      <i :style="{ left: onScale(item.low_usd), right: `calc(100% - ${onScale(item.high_usd)})` }" />
                      <b :style="{ left: onScale(item.median_usd) }" />
                    </span>
                    <span class="hidden">{{ thousands(item.low_usd) }} – {{ thousands(item.high_usd) }}</span>
                  </td>
                  <td class="number">{{ thousands(item.median_usd) }}</td>
                  <td class="number soft">{{ item.jobs }}</td>
                </tr>
                <tr class="axis" aria-hidden="true">
                  <td />
                  <td><span><small>$0</small><small>{{ thousands(maxSalary / 2) }}</small><small>{{ thousands(maxSalary) }}</small></span></td>
                </tr>
              </tbody>
            </table>
          </section>

          <section aria-labelledby="english">
            <h2 id="english">{{ t('english') }}</h2>
            <p class="figure"><strong>{{ noEnglish }}</strong> {{ t('noEnglish') }}</p>
            <p class="soft">{{ t('englishText') }}</p>
            <h3>{{ t('whereRequired') }}</h3>
            <dl class="bars">
              <div v-for="item in english" :key="item.name">
                <dt>{{ label('e', item.name) }}</dt>
                <dd class="track"><i :style="{ width: `${78 * item.share}%` }" />{{ percent(item.share) }}</dd>
              </div>
            </dl>
          </section>

          <section aria-labelledby="formats">
            <h2 id="formats">{{ t('formats') }}</h2>
            <p class="soft">{{ t('formatsText') }}</p>
            <dl class="bars">
              <div v-for="item in formats" :key="item.name">
                <dt>{{ label('f', item.name) }}</dt>
                <dd class="track"><i :style="{ width: `${78 * item.share}%` }" />{{ percent(item.share) }}</dd>
              </div>
            </dl>
          </section>
        </div>
      </div>

      <section aria-labelledby="quality">
        <h2 id="quality">{{ t('quality') }}</h2>
        <p class="soft">{{ t('qualityText', { loaded: data.totals.loaded, jobs: data.totals.jobs }) }}</p>
        <table class="issues">
          <thead>
            <tr>
              <th>{{ t('reason') }}</th>
              <th class="number">{{ t('postings') }}</th>
              <th>{{ t('result') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in data.issues" :key="item.issue + item.consequence">
              <td>{{ label('i', item.issue) }}</td>
              <td class="number">{{ item.postings }}</td>
              <td class="soft">{{ label('c', item.consequence) }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section aria-labelledby="sources">
        <h2 id="sources">{{ t('sources') }}</h2>
        <p>
          <template v-for="(item, index) in data.sources" :key="item.source">
            <a :href="SITES[item.source]?.[1]">{{ SITES[item.source]?.[0] ?? item.source }}</a>
            {{ `(${item.jobs})${index < data.sources.length - 1 ? ', ' : ''}` }}
          </template>
        </p>
        <p class="soft">{{ t('sourcesText') }}</p>
        <p class="soft">{{ t('updated', { time: dateTime(data.updated_at) }) }}. {{ t('readBy', { n: data.extractor }) }}</p>
      </section>
    </template>
  </main>
</template>
