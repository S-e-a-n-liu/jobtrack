import { describe, expect, it } from 'vitest'
import { card } from '../test/utils'
import { moveLocally } from './hooks'

const board = [
  card({ id: 1, company: 'A', status: 'applied', position: 0 }),
  card({ id: 2, company: 'B', status: 'applied', position: 1 }),
  card({ id: 3, company: 'C', status: 'applied', position: 2 }),
  card({ id: 4, company: 'D', status: 'interview', position: 0 }),
]

const column = (apps: typeof board, status: string) =>
  apps
    .filter((a) => a.status === status)
    .sort((a, b) => a.position - b.position)
    .map((a) => a.company)

describe('moveLocally (optimistic drag & drop)', () => {
  it('reorders within a column', () => {
    const out = moveLocally(board, 3, 'applied', 0)
    expect(column(out, 'applied')).toEqual(['C', 'A', 'B'])
  })

  it('moves across columns and closes the gap', () => {
    const out = moveLocally(board, 1, 'interview', 1)
    expect(column(out, 'applied')).toEqual(['B', 'C'])
    expect(column(out, 'interview')).toEqual(['D', 'A'])
    expect(out.find((a) => a.id === 2)?.position).toBe(0)
  })

  it('clamps out-of-range positions and ignores unknown ids', () => {
    expect(column(moveLocally(board, 1, 'offer', 99), 'offer')).toEqual(['A'])
    expect(moveLocally(board, 999, 'offer', 0)).toBe(board)
  })
})
