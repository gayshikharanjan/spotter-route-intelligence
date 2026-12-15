import { AlertOctagon, AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert } from 'lucide-react'
import { RISK_CONFIG } from '../utils/formatters'

export default function RiskBadge({ level, size = 'sm' }) {
  const cfg = RISK_CONFIG[level] || RISK_CONFIG.UNAVAILABLE

  const Icon =
    level === 'LOW'
      ? CheckCircle2
      : level === 'MODERATE'
        ? AlertTriangle
        : level === 'HIGH'
          ? ShieldAlert
          : level === 'SEVERE' || level === 'NO_TRAVEL'
            ? AlertOctagon
            : HelpCircle

  const sizeClass =
    size === 'lg'
      ? 'px-3 py-1 text-xs font-semibold gap-1.5'
      : 'px-2 py-0.5 text-[11px] font-semibold gap-1'

  return (
    <span
      className={`inline-flex items-center rounded-full border tracking-wide uppercase whitespace-nowrap ${cfg.bgClass} ${sizeClass}`}
    >
      <Icon className={size === 'lg' ? 'w-3.5 h-3.5' : 'w-3 h-3'} />
      {cfg.label}
    </span>
  )
}
