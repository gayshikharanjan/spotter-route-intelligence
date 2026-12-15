import { useMemo, useState } from 'react'
import { AlertCircle, Table2 } from 'lucide-react'
import { formatLocalDateTime, formatNumber } from '../utils/formatters'
import RiskBadge from './RiskBadge'

export default function CheckpointTable({ route }) {
  const [onlyElevated, setOnlyElevated] = useState(false)

  const checkpoints = route?.checkpoints || []

  const filtered = useMemo(() => {
    if (!onlyElevated) return checkpoints
    return checkpoints.filter(
      (cp) => cp.risk?.overall_risk && cp.risk.overall_risk !== 'LOW',
    )
  }, [checkpoints, onlyElevated])

  if (!route) return null

  return (
    <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
      <div className="px-4 py-3 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Table2 className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold text-white">
            Weather Checkpoints — {route.name}
          </h3>
          <span className="text-xs text-slate-400 font-mono">
            ({filtered.length} of {checkpoints.length} checkpoints)
          </span>
        </div>

        <button
          type="button"
          onClick={() => setOnlyElevated((v) => !v)}
          className={`px-3 py-1 rounded-lg text-xs font-medium border transition-colors ${
            onlyElevated
              ? 'bg-amber-500/15 border-amber-500/40 text-amber-200'
              : 'bg-navy-950 border-slate-800 text-slate-400 hover:text-slate-200'
          }`}
        >
          {onlyElevated ? 'Showing Elevated Risk Only' : 'Filter: Elevated Risk Only'}
        </button>
      </div>

      <div className="overflow-x-auto max-h-[420px]">
        <table className="w-full text-left border-collapse">
          <thead className="bg-navy-950/90 sticky top-0 z-10 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2.5 px-4 font-semibold">Checkpoint</th>
              <th className="py-2.5 px-3 font-semibold">Distance</th>
              <th className="py-2.5 px-3 font-semibold">Segment</th>
              <th className="py-2.5 px-3 font-semibold">Est. Arrival</th>
              <th className="py-2.5 px-3 font-semibold">Wind</th>
              <th className="py-2.5 px-3 font-semibold">Rain</th>
              <th className="py-2.5 px-3 font-semibold">Snow</th>
              <th className="py-2.5 px-4 font-semibold">Overall Risk</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 text-xs">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan="8" className="py-8 text-center text-slate-400">
                  No checkpoints with Moderate or higher risk on {route.name}.
                </td>
              </tr>
            ) : (
              filtered.map((cp) => {
                const available = Boolean(cp.weather?.data_available)
                const riskLevel = available ? cp.risk?.overall_risk : 'UNAVAILABLE'

                return (
                  <tr
                    key={cp.checkpoint_number}
                    className="hover:bg-navy-850/60 transition-colors"
                  >
                    <td className="py-2.5 px-4 font-mono text-slate-200 whitespace-nowrap">
                      #{cp.checkpoint_number}
                      {cp.is_origin && (
                        <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-teal-500/15 text-teal-300">
                          START
                        </span>
                      )}
                      {cp.is_destination && (
                        <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-sky-500/15 text-sky-300">
                          END
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-200 tabular-nums whitespace-nowrap">
                      {formatNumber(cp.distance_from_origin_miles, 1)} mi
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-400 tabular-nums whitespace-nowrap">
                      {formatNumber(cp.segment_miles, 1)} mi
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-300 whitespace-nowrap">
                      {formatLocalDateTime(cp.eta_utc)}
                    </td>

                    {available ? (
                      <>
                        <td className="py-2.5 px-3 font-mono text-slate-200 tabular-nums whitespace-nowrap">
                          {formatNumber(cp.weather.wind_mph, 1)} mph
                        </td>
                        <td className="py-2.5 px-3 font-mono text-slate-200 tabular-nums whitespace-nowrap">
                          {formatNumber(cp.weather.rain_in_hr, 2)} in/hr
                        </td>
                        <td className="py-2.5 px-3 font-mono text-slate-200 tabular-nums whitespace-nowrap">
                          {formatNumber(cp.weather.snow_in_hr, 2)} in/hr
                        </td>
                      </>
                    ) : (
                      <td colSpan="3" className="py-2.5 px-3 text-slate-400 italic">
                        <span className="inline-flex items-center gap-1.5">
                          <AlertCircle className="w-3.5 h-3.5 text-slate-500" />
                          {cp.weather?.unavailable_reason || 'Forecast unavailable beyond horizon'}
                        </span>
                      </td>
                    )}

                    <td className="py-2.5 px-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <RiskBadge level={riskLevel} />
                        {cp.risk?.load_rule_applied && (
                          <span
                            title={cp.risk.load_rule_applied}
                            className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/35 text-amber-300 font-medium"
                          >
                            LOAD RULE
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
