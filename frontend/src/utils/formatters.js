export const RISK_CONFIG = {
  LOW: {
    label: 'LOW',
    color: '#10B981',
    bgClass: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    dotClass: 'bg-emerald-400',
  },
  MODERATE: {
    label: 'MODERATE',
    color: '#F59E0B',
    bgClass: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    dotClass: 'bg-amber-400',
  },
  HIGH: {
    label: 'HIGH',
    color: '#F97316',
    bgClass: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
    dotClass: 'bg-orange-400',
  },
  SEVERE: {
    label: 'SEVERE',
    color: '#F43F5E',
    bgClass: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    dotClass: 'bg-rose-400',
  },
  NO_TRAVEL: {
    label: 'NO TRAVEL',
    color: '#DC2626',
    bgClass: 'bg-red-600/25 text-red-200 border-red-500/60',
    dotClass: 'bg-red-500',
  },
  UNAVAILABLE: {
    label: 'UNAVAILABLE',
    color: '#64748B',
    bgClass: 'bg-slate-700/40 text-slate-300 border-slate-600/60',
    dotClass: 'bg-slate-400',
  },
}

export const ROUTE_COLORS = ['#14B8A6', '#38BDF8', '#A78BFA']

export function formatDuration(seconds) {
  if (seconds === null || seconds === undefined || Number.isNaN(Number(seconds))) {
    return '—'
  }
  const totalMins = Math.round(Number(seconds) / 60)
  const hrs = Math.floor(totalMins / 60)
  const mins = totalMins % 60
  if (hrs <= 0) return `${mins}m`
  return `${hrs}h ${String(mins).padStart(2, '0')}m`
}

export function formatLocalDateTime(isoString) {
  if (!isoString) return '—'
  const dt = new Date(isoString)
  if (Number.isNaN(dt.getTime())) return isoString
  return dt.toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—'
  }
  return Number(value).toFixed(decimals)
}

export function getDefaultDepartureInputs() {
  const now = new Date()
  now.setHours(now.getHours() + 1, 0, 0, 0)
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  const hours = String(now.getHours()).padStart(2, '0')
  const mins = String(now.getMinutes()).padStart(2, '0')
  return {
    departureDate: `${year}-${month}-${day}`,
    departureTime: `${hours}:${mins}`,
  }
}
