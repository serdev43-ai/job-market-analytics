import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import App from './App.vue'
import { points } from './format'
import { locale } from './i18n'
import type { Dashboard } from './types'

const demand = { jobs: 20, share: 0.4, change: 0.031, is_clear: true }
const data: Dashboard = {
  mode: 'demo', extractor: 'mock:1', updated_at: '2026-12-20T06:00:00+00:00', enough_history: true,
  totals: { loaded: 60, jobs: 50, with_salary: 10, first_day: '2026-10-01', last_day: '2026-12-20' },
  directions: [{ direction: 'data', ...demand }, { direction: 'brand_new', jobs: 3, share: 0.06, change: null, is_clear: false }],
  weeks: ['data', 'brand_new'].flatMap((direction) => [
    { week: '2026-12-07', direction, jobs: 1, share: 0.1 },
    { week: '2026-12-14', direction, jobs: 4, share: 0.4 },
  ]),
  skills: Array.from({ length: 20 }, (_, index) => ({ skill: `Skill ${index}`, ...demand, change: -0.02, is_clear: false })),
  salaries: [{ seniority: 'junior', jobs: 10, low_usd: 50000, median_usd: 60000, high_usd: 70000 }],
  english: [{ english_level: 'not_required', jobs: 30 }, { english_level: 'fluent', jobs: 20 }],
  formats: [{ work_format: 'remote', jobs: 40 }], sources: [{ source: 'jobicy', jobs: 50 }],
  issues: [{ issue: 'duplicate', consequence: 'posting is not counted', postings: 10 }],
}

async function open(response: unknown) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))
  const view = mount(App)
  await flushPromises()
  return view
}

beforeEach(() => { locale.value = 'en' })

it('shows shares, changes and the demo notice', async () => {
  const view = await open({ ok: true, json: async () => data })
  expect(view.text()).toContain('all postings are fictional')
  expect(view.text()).toContain('60% of jobs do not state a requirement for English')
  const rows = view.findAll('.demand tbody tr')
  expect(rows[0]!.text()).toContain('↑ +3.1')
  expect(rows[0]!.find('.unclear').exists()).toBe(false)
  expect(rows[1]!.find('.unclear').exists()).toBe(true)
  // A new direction from the model has no translation and too few jobs, but the page still works.
  expect(rows[1]!.text()).toContain('brand_new')
  expect(rows[1]!.text()).toContain('too few jobs')
})

it('opens the full list of skills and changes the language', async () => {
  const view = await open({ ok: true, json: async () => data })
  expect(view.findAll('.skills tbody tr')).toHaveLength(15)
  await view.get('.more').trigger('click')
  expect(view.findAll('.skills tbody tr')).toHaveLength(20)
  await view.get('.top button').trigger('click')
  expect(view.text()).toContain('Найпотрібніші навички')
})

it('hides the demo notice and explains missing history in live mode', async () => {
  const view = await open({ ok: true, json: async () => ({ ...data, mode: 'live', enough_history: false }) })
  expect(view.find('.note').exists()).toBe(false)
  expect(view.text()).toContain('after 8 weeks')
})

it('reports a failed download', async () => {
  const view = await open({ ok: false, status: 404 })
  expect(view.get('[role=alert]').text()).toContain('could not be loaded')
})

it('writes the direction of a change with a sign', () => {
  expect([points(0.054), points(-0.054), points(0.0002)]).toEqual(['↑ +5.4', '↓ −5.4', '0.0'])
})
