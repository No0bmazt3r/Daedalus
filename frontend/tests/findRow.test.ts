import assert from 'node:assert/strict'
import { test } from 'node:test'
import { findRow } from '../src/lib/findRow.ts'

test('sensor rows sharing a device are told apart by their other columns', () => {
  const columns = ['Device', 'Time']
  const rows = ['12:02', '12:01', '12:00'].map((Time) => ({ Device: 'rig', Time }))
  assert.equal(findRow(rows, columns, { Device: 'rig', Time: '12:00' }), 2)
  assert.equal(findRow(rows, columns, { Device: 'rig', Time: '11:00' }), -1)
})

test('a row with a unique id is found after its other values change', () => {
  const rows = [{ id: 2, title: 'b' }, { id: 1, title: 'renamed' }]
  assert.equal(findRow(rows, ['id', 'title'], { id: 1, title: 'a' }), 1)
})
