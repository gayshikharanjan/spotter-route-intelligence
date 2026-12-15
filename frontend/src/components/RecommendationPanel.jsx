import { AlertOctagon, CheckCircle2, Clock, Gauge, MapPin, ShieldAlert, TrendingUp } from 'lucide-react'
import { formatDuration, formatLocalDateTime, formatNumber } from '../utils/formatters'
import RiskBadge from './RiskBadge'

export default function RecommendationPanel({ analysis }) {
  if (!analysis) return null

  const suitable = analysis.suitable_route_found
  const weatherUnavailable = analysis.recommendation_status === 'WEATHER_UNAVAILABLE'
  const recommendedRoute = analysis.routes?.find((r) => r.route_id === analysis.recommended_route_id)
  const fallbackRoute = analysis.routes?.[0]
  const displayRoute = recommendedRoute || fallbackRoute

  if (!displayRoute) return null

  const m = displayRoute.metrics || {}

  return (
    <section
      className={`rounded-2xl border p-5 shadow-xl transition-colors ${
        suitable
          ? 'bg-gradient-to-br from-navy-900 via-navy-900 to-teal-950/30 border-teal-500/35'
          : weatherUnavailable
            ? 'bg-gradient-to-br from-navy-900 via-navy-900 to-slate-900 border-amber-500/45'
            : 'bg-gradient-to-br from-navy-900 via-navy-900 to-red-950/40 border-red-500/50'
      }`}
    >
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2.5">
            {suitable ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-teal-500/15 border border-teal-400/40 text-teal-300 text-xs font-semibold uppercase tracking-wider">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Recommended Safe Route
              </span>
            ) : weatherUnavailable ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/15 border border-amber-500/40 text-amber-200 text-xs font-semibold uppercase tracking-wider">
                <ShieldAlert className="w-3.5 h-3.5" />
                Weather Telemetry Unavailable
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-600/25 border border-red-500/60 text-red-200 text-xs font-semibold uppercase tracking-wider">
                <AlertOctagon className="w-3.5 h-3.5" />
                Dispatch Hold — No Suitable Route
              </span>
            )}

            {analysis.is_sample_data && (
              <span className="px-2 py-0.5 rounded bg-amber-500/15 border border-amber-500/35 text-amber-300 text-[11px] font-medium">
                Sample Fixture: {analysis.scenario_title}
              </span>
            )}

            <span className="text-xs text-slate-400">
              {analysis.routes_returned} of {analysis.routes_requested} routes evaluated
            </span>
          </div>

          <h2 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
            {suitable ? (
              <>
                {displayRoute.name}{' '}
                <span className="text-base font-normal text-slate-300">{displayRoute.summary}</span>
              </>
            ) : weatherUnavailable ? (
              'Routes Generated — Live Weather Forecast Unavailable'
            ) : (
              'NO TRAVEL Conditions on All Routes'
            )}
          </h2>

          <p className="text-sm text-slate-300 max-w-4xl leading-relaxed">
            {analysis.recommendation_reason}
          </p>
        </div>

        <div className="shrink-0 flex items-center gap-2">
          <RiskBadge level={m.worst_risk_level} size="lg" />
        </div>
      </div>

      {/* KPI Metrics Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mt-5">
        <MetricTile
          icon={MapPin}
          label="Total Distance"
          value={`${formatNumber(displayRoute.distance_miles, 1)} mi`}
          sub={`${analysis.interval_miles}-mi checkpoints`}
        />
        <MetricTile
          icon={Clock}
          label="Est. Duration"
          value={formatDuration(displayRoute.duration_seconds)}
          sub={`ETA ${formatLocalDateTime(displayRoute.estimated_arrival_utc)}`}
        />
        <MetricTile
          icon={AlertOctagon}
          label="Severe Miles"
          value={`${formatNumber(m.severe_miles, 1)} mi`}
          accent={m.severe_miles > 0 ? 'text-rose-300' : 'text-emerald-300'}
          sub={m.no_travel_miles > 0 ? `${formatNumber(m.no_travel_miles, 1)} mi NO TRAVEL` : '0 NO TRAVEL mi'}
        />
        <MetricTile
          icon={ShieldAlert}
          label="High-Risk Miles"
          value={`${formatNumber(m.high_miles, 1)} mi`}
          accent={m.high_miles > 0 ? 'text-orange-300' : 'text-emerald-300'}
          sub={`${formatNumber(m.moderate_miles, 1)} mi moderate`}
        />
        <MetricTile
          icon={TrendingUp}
          label="Average Risk"
          value={m.average_risk !== null && m.average_risk !== undefined ? m.average_risk.toFixed(2) : 'N/A'}
          sub="Scale 1.0 (LOW) – 5.0"
        />
        <MetricTile
          icon={Gauge}
          label="Peak Conditions"
          value={m.max_wind_mph !== null ? `${formatNumber(m.max_wind_mph, 0)} mph` : 'N/A'}
          sub={`Rain ${formatNumber(m.max_rain_in_hr, 2)}" · Snow ${formatNumber(m.max_snow_in_hr, 2)}"`}
        />
      </div>
    </section>
  )
}

function MetricTile({ icon: Icon, label, value, sub, accent = 'text-white' }) {
  return (
    <div className="bg-navy-950/75 border border-slate-800/80 rounded-xl px-3.5 py-2.5">
      <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
        <Icon className="w-3.5 h-3.5 text-teal-400" />
        <span>{label}</span>
      </div>
      <div className={`text-lg font-bold font-mono tabular-nums mt-1 ${accent}`}>{value}</div>
      <div className="text-[11px] text-slate-400 truncate mt-0.5">{sub}</div>
    </div>
  )
}
