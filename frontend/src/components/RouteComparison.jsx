import { AlertTriangle, CheckCircle2, CloudRain, Snowflake, Wind } from 'lucide-react'
import { ROUTE_COLORS, formatDuration, formatNumber } from '../utils/formatters'
import RiskBadge from './RiskBadge'

export default function RouteComparison({ routes, selectedRouteId, onSelectRoute }) {
  if (!routes || routes.length === 0) return null

  return (
    <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl p-4 shadow-xl">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-sm font-semibold text-white">Route Comparison</h3>
          <p className="text-xs text-slate-400">
            Ranked by: 1. Severe mi · 2. High mi · 3. Avg risk · 4. Travel time
          </p>
        </div>
        <span className="text-xs font-mono text-slate-400 bg-navy-950 px-2.5 py-1 rounded-lg border border-slate-800">
          {routes.length} {routes.length === 1 ? 'route' : 'routes'}
        </span>
      </div>

      <div className="space-y-2.5">
        {routes.map((route) => {
          const isSelected = route.route_id === selectedRouteId
          const color = ROUTE_COLORS[route.route_index % ROUTE_COLORS.length]
          const m = route.metrics || {}

          return (
            <button
              key={route.route_id}
              type="button"
              onClick={() => onSelectRoute(route.route_id)}
              className={`w-full text-left rounded-xl border p-3.5 transition-all ${
                isSelected
                  ? 'bg-navy-800/90 border-teal-400/70 ring-1 ring-teal-400/30 shadow-lg'
                  : 'bg-navy-950/70 border-slate-800/90 hover:border-slate-700 hover:bg-navy-850/70'
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5 min-w-0">
                  <span
                    className="w-3 h-3 rounded-full shrink-0"
                    style={{ backgroundColor: color }}
                    aria-hidden="true"
                  />
                  <span className="font-semibold text-sm text-white">{route.name}</span>
                  <span className="text-xs text-slate-400 truncate">{route.summary}</span>
                </div>

                <div className="flex items-center gap-2">
                  {route.is_recommended ? (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-teal-500/15 border border-teal-400/40 text-teal-300 text-[10px] font-bold uppercase tracking-wider">
                      <CheckCircle2 className="w-3 h-3" />
                      Recommended
                    </span>
                  ) : m.has_no_travel ? (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-red-600/20 border border-red-500/50 text-red-200 text-[10px] font-bold uppercase tracking-wider">
                      <AlertTriangle className="w-3 h-3" />
                      No Travel
                    </span>
                  ) : (
                    <span className="text-[11px] font-mono text-slate-400">Rank #{route.rank}</span>
                  )}
                  <RiskBadge level={m.worst_risk_level} />
                </div>
              </div>

              <div className="grid grid-cols-3 sm:grid-cols-5 gap-2 mt-3 pt-2.5 border-t border-slate-800/70 text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Distance</span>
                  <span className="font-mono text-slate-200 font-medium">
                    {formatNumber(route.distance_miles, 1)} mi
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Duration</span>
                  <span className="font-mono text-slate-200 font-medium">
                    {formatDuration(route.duration_seconds)}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Severe / High</span>
                  <span className="font-mono text-slate-200 font-medium">
                    <span className={m.severe_miles > 0 ? 'text-rose-300' : ''}>
                      {formatNumber(m.severe_miles, 1)}
                    </span>{' '}
                    /{' '}
                    <span className={m.high_miles > 0 ? 'text-orange-300' : ''}>
                      {formatNumber(m.high_miles, 1)}
                    </span>{' '}
                    mi
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Avg Risk</span>
                  <span className="font-mono text-slate-200 font-medium">
                    {m.average_risk !== null && m.average_risk !== undefined
                      ? m.average_risk.toFixed(2)
                      : 'N/A'}
                  </span>
                </div>
                <div className="col-span-2 sm:col-span-1">
                  <span className="text-slate-500 block text-[10px] uppercase">Max Weather</span>
                  <div className="flex items-center gap-2 font-mono text-[11px] text-slate-300">
                    <span className="inline-flex items-center gap-0.5" title="Max Wind">
                      <Wind className="w-3 h-3 text-teal-400" />
                      {m.max_wind_mph !== null ? `${formatNumber(m.max_wind_mph, 0)}` : '—'}
                    </span>
                    <span className="inline-flex items-center gap-0.5" title="Max Rain">
                      <CloudRain className="w-3 h-3 text-sky-400" />
                      {m.max_rain_in_hr !== null ? `${formatNumber(m.max_rain_in_hr, 2)}` : '—'}
                    </span>
                    <span className="inline-flex items-center gap-0.5" title="Max Snow">
                      <Snowflake className="w-3 h-3 text-indigo-300" />
                      {m.max_snow_in_hr !== null ? `${formatNumber(m.max_snow_in_hr, 1)}` : '—'}
                    </span>
                  </div>
                </div>
              </div>
            </button>
          )
        })}
      </div>
    </section>
  )
}
