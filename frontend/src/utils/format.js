import { format, formatDistanceToNow } from 'date-fns'

export function formatTimestamp(timestamp) {
  if (!timestamp) return 'N/A'
  const date = typeof timestamp === 'number' ? new Date(timestamp) : new Date(timestamp)
  return format(date, 'HH:mm:ss.SSS')
}

export function formatRelativeTime(timestamp) {
  if (!timestamp) return 'N/A'
  const date = typeof timestamp === 'number' ? new Date(timestamp) : new Date(timestamp)
  return formatDistanceToNow(date, { addSuffix: true })
}

export function formatBytes(bytes) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

export function formatCurrency(amount) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 4,
  }).format(amount)
}

