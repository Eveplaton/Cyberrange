import { describe, expect, it } from 'vitest'
import { contestStatusLabel, formatTime } from './format'

describe('format', () => {
  it('formatTime(null) 返回 —', () => {
    expect(formatTime(null)).toBe('—')
  })

  it('contestStatusLabel 区分比赛状态', () => {
    expect(contestStatusLabel('draft')).toBe('未开始')
    expect(contestStatusLabel('running')).toBe('进行中')
    expect(contestStatusLabel('ended')).toBe('已结束')
  })
})
