// Turning the schedule form into a cron line, and a cron line back into words.
export const DAYS = [['1', 'Mon'], ['2', 'Tue'], ['3', 'Wed'], ['4', 'Thu'], ['5', 'Fri'], ['6', 'Sat'], ['0', 'Sun']]

export function toCron({ every, time, minute, days, monthDay, custom }) {
  const [h, m] = (time || '09:00').split(':').map(Number)
  if (every === 'hour') return `${Number(minute) || 0} * * * *`
  if (every === 'day') return `${m} ${h} * * *`
  if (every === 'week') return `${m} ${h} * * ${days.join(',')}`
  if (every === 'month') return `${m} ${h} ${Number(monthDay) || 1} * *`
  return custom.trim()
}

export function inWords(cron) {
  const parts = cron.trim().split(/\s+/)
  if (parts.length !== 5) return cron
  const [m, h, day, month, week] = parts
  const plain = (x) => /^\d+$/.test(x)
  const at = plain(m) && plain(h) ? `at ${h.padStart(2, '0')}:${m.padStart(2, '0')}` : null
  if (month !== '*') return cron
  if (plain(m) && h === '*' && day === '*' && week === '*') return `Every hour, ${Number(m)} min past`
  if (!at) return cron
  if (day === '*' && week === '*') return `Every day ${at}`
  if (day === '*' && /^[0-7](,[0-7])*$/.test(week)) return `Every ${week.split(',').map((d) => DAYS.find(([id]) => id === String(Number(d) % 7))[1]).join(', ')} ${at}`
  if (day === '*' && week === '1-5') return `Every weekday ${at}`
  if (week === '*' && plain(day)) return `Day ${day} of every month ${at}`
  return cron
}
