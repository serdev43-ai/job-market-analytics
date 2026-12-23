<script setup lang="ts">
import { computed, ref } from 'vue'
import { day, percent } from './format'
import { t } from './i18n'

const props = defineProps<{ weeks: { week: string; jobs: number; share: number }[]; max: number }>()

const WIDTH = 200
const HEIGHT = 34
const active = ref<number | null>(null)

const spots = computed(() =>
  props.weeks.map((item, index) => ({
    x: 4 + (index * (WIDTH - 8)) / Math.max(1, props.weeks.length - 1),
    y: HEIGHT - 4 - (item.share / props.max) * (HEIGHT - 8),
  })),
)
const line = computed(() => spots.value.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' '))
const shown = computed(() => active.value ?? props.weeks.length - 1)
const summary = computed(() =>
  t('trend', { from: percent(props.weeks[0]!.share), to: percent(props.weeks[props.weeks.length - 1]!.share) }),
)

function follow(event: PointerEvent) {
  const box = (event.currentTarget as Element).getBoundingClientRect()
  const position = (event.clientX - box.left) / box.width
  active.value = Math.min(props.weeks.length - 1, Math.max(0, Math.round(position * (props.weeks.length - 1))))
}
</script>

<template>
  <div class="trend" @pointermove="follow" @pointerleave="active = null">
    <svg :viewBox="`0 0 ${WIDTH} ${HEIGHT}`" preserveAspectRatio="none" role="img" :aria-label="summary">
      <polyline :points="line" />
    </svg>
    <i :style="{ left: `${(100 * spots[shown]!.x) / WIDTH}%`, top: `${(100 * spots[shown]!.y) / HEIGHT}%` }" />
    <span v-if="active !== null" class="tip">
      {{ t('weekOf', { day: day(weeks[active]!.week), share: percent(weeks[active]!.share), n: weeks[active]!.jobs }) }}
    </span>
  </div>
</template>
