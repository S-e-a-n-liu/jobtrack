import { describe, expect, it } from 'vitest'
import { daysUntil, formatSalary, numOrNull, percent } from './format'

describe('formatSalary', () => {
  it('formats ranges and single bounds', () => {
    expect(formatSalary(60000, 80000)).toBe('$60k–$80k')
    expect(formatSalary(70000, 70000)).toBe('$70k')
    expect(formatSalary(50000, null)).toBe('$50k+')
    expect(formatSalary(null, 90000)).toBe('up to $90k')
    expect(formatSalary(null, null)).toBe('')
  })
})

describe('daysUntil', () => {
  const today = new Date(2026, 10, 27) // Nov 27, 2026
  it('counts calendar days', () => {
    expect(daysUntil('2026-11-27', today)).toBe(0)
    expect(daysUntil('2026-12-04', today)).toBe(7)
    expect(daysUntil('2026-11-25', today)).toBe(-2)
  })
})

describe('helpers', () => {
  it('percent and numOrNull', () => {
    expect(percent(0.333)).toBe('33%')
    expect(numOrNull('')).toBeNull()
    expect(numOrNull(' 42 ')).toBe(42)
  })
})
