type Row = Record<string, unknown>

/**
 * Where `row` sits in `rows`, or -1.
 *
 * The first column is the id in most tables, and matching on it survives the
 * row's other values changing. Sensor rows start with the device name, the same
 * on every row, so when the first column repeats the whole row is compared.
 */
export function findRow(rows: Row[], columns: string[], row: Row): number {
  const key = columns[0]
  const keyIsUnique = new Set(rows.map((r) => r[key])).size === rows.length
  const match = keyIsUnique ? [key] : columns
  return rows.findIndex((r) => match.every((c) => r[c] === row[c]))
}
