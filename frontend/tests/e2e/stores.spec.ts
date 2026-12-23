import { test, expect, type Route } from '@playwright/test'
import fixtures from './api-fixtures.json' with { type: 'json' }

// Sensor rows have no id column, so stepping must still move one row at a time;
// Escape must close the row detail and leave the window open.
const recorded = fixtures as Record<string, unknown>
const columns = ['Device', 'Time (UTC)']
const rows = ['12:00:03', '12:00:02', '12:00:01'].map((t) => ({ Device: 'rig-01', 'Time (UTC)': t }))

test('row detail steps through sensor rows and Escape closes one layer', async ({ page }) => {
  await page.route('**/api/**', async (route: Route) => {
    const req = route.request()
    const path = new URL(req.url()).pathname
    const key = `${req.method()} ${path}`
    if (path === '/api/logs/catalogue') {
      return route.fulfill({ json: { stores: [{
        store: 'sensor', label: 'Sensor Telemetry', path: '/x', available: true,
        tables: [{ name: 'sensor_readings', rows: 3 }],
      }] } })
    }
    if (path === '/api/logs/sensor/sensor_readings') {
      return route.fulfill({ json: {
        store: 'sensor', table: 'sensor_readings', columns, rows, total: 3, limit: 50, offset: 0, available: true,
      } })
    }
    if (path === '/api/events') return route.fulfill({ contentType: 'text/event-stream', body: '' })
    if (path === '/api/prefs/theme.css') return route.fulfill({ contentType: 'text/css', body: '' })
    if (key in recorded) return route.fulfill({ json: recorded[key] })
    return route.fulfill({ json: {} })
  })

  await page.goto('/')
  await page.getByRole('button', { name: 'Open data stores in a window' }).click()
  await page.getByRole('button', { name: /Sensor Telemetry/ }).last().click()
  await page.getByRole('button', { name: /sensor_readings/ }).last().click()

  await page.getByRole('cell', { name: '12:00:02' }).click()
  const detail = page.getByRole('dialog', { name: 'Row detail' })
  await expect(detail).toContainText('row 2 of 3')
  await page.keyboard.press('ArrowDown')
  await expect(detail).toContainText('row 3 of 3')
  await detail.getByRole('button', { name: 'Previous row' }).click()
  await detail.getByRole('button', { name: 'Previous row' }).click()
  await expect(detail).toContainText('row 1 of 3')

  // Set aside and brought back: Escape still belongs to the row detail.
  await page.getByRole('button', { name: 'Minimize' }).click()
  await expect(detail).toBeHidden()
  await page.getByTitle('Restore Raw store contents').click()
  await expect(detail).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(detail).toBeHidden()
  await expect(page.getByRole('cell', { name: '12:00:02' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('cell', { name: '12:00:02' })).toBeHidden()
})
