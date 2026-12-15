import { describe, expect, it } from 'vitest'
import { contestStatusLabel, formatTime, submissionLabel } from './format'

describe('format', () => {
  it('formatTime(null) 返回 —', () => {
    expect(formatTime(null)).toBe('—')
  })

  it('submissionLabel 正确区分 correct', () => {
    expect(submissionLabel('correct')).toBe('答案正确')
  })

  it('submissionLabel 正确区分 already_solved', () => {
    expect(submissionLabel('already_solved')).toBe('已解出，不重复计分')
  })

  it('contestStatusLabel 区分比赛状态', () => {
    expect(contestStatusLabel('draft')).toBe('未开始')
    expect(contestStatusLabel('running')).toBe('进行中')
    expect(contestStatusLabel('ended')).toBe('已结束')
  })
})
