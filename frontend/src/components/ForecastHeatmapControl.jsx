import { Clock, Flame, Pause, Play, AlertCircle } from 'lucide-react'
import { RISK_CONFIG, formatLocalDateTime } from '../utils/formatters'

const QUICK_OFFSETS = [0, 6, 12, 24, 36, 48]

export default function ForecastHeatmapControl({
  selectedRoute,
  heatmapMode,
  onHeatmapModeChange,
  forecastHour,
  onForecastHourChange,
  isPlaying,
  onTogglePlay,
}) {
  if (!selectedRoute) return null

  const checkpoints = selectedRoute.checkpoints || []

  // Compute live summary at current mode/hour
  const slotStats = checkpoints.reduce(
    (acc, cp) => {
      let riskLevel = cp.risk?.overall_risk || 'UNAVAILABLE'
      let available = Boolean(cp.weather?.data_available)

      if (heatmapMode === 'slider') {
        const slot = cp.heatmap_48h?.[forecastHour]
        if (slot) {
          riskLevel = slot.k
          available = Boolean(slot.a)
        } else {
          riskLevel = 'UNAVAILABLE'
          available = false
        }
      }

      if (!available || riskLevel === 'UNAVAILABLE') {
        acc.unavailable += 1
      } else {
        acc[riskLevel] = (acc[riskLevel] || 0) + 1
      }
      return acc
    },
    { LOW: 0, MODERATE: 0, HIGH: 0, SEVERE: 0, NO_TRAVEL: 0, unavailable: 0 },
  )

  const activeTimeIso =
    heatmapMode === 'slider'
      ? checkpoints[0]?.heatmap_48h?.[forecastHour]?.t
      : checkpoints[0]?.eta_utc

  return (
    <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl p-4 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
        <div className="flex items-center gap-2">
          <Flame className="w-4 h-4 text-teal-400" />
          <div>
            <h3 className="text-sm font-semibold text-white">Corridor Weather Heatmap & Forecast</h3>
            <p className="text-xs text-slate-400">
              {heatmapMode === 'eta'
                ? 'Showing weather risk at exact truck arrival time (ETA) per checkpoint.'
                : `Corridor-wide forecast snapshot at +${forecastHour}h from departure (${formatLocalDateTime(activeTimeIso)}).`}
            </p>
          </div>
        </div>

        {/* Mode Switcher */}
        <div className="inline-flex bg-navy-950 border border-slate-800 rounded-xl p-0.5 text-xs">
          <button
            type="button"
            onClick={() => onHeatmapModeChange('eta')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors flex items-center gap-1.5 ${
              heatmapMode === 'eta'
                ? 'bg-teal-500 text-navy-950 font-semibold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Clock className="w-3.5 h-3.5" />
            Trip ETA Mode
          </button>
          <button
            type="button"
            onClick={() => onHeatmapModeChange('slider')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors flex items-center gap-1.5 ${
              heatmapMode === 'slider'
                ? 'bg-teal-500 text-navy-950 font-semibold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Flame className="w-3.5 h-3.5" />
            0–48h Forecast Slider
          </button>
        </div>
      </div>

      {/* 0-48 Hour Slider Controls */}
      <div className="bg-navy-950/75 border border-slate-800/80 rounded-xl p-3 space-y-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => {
              if (heatmapMode !== 'slider') onHeatmapModeChange('slider')
              onTogglePlay()
            }}
            className="w-8 h-8 rounded-lg bg-teal-500/15 hover:bg-teal-500/25 border border-teal-500/35 text-teal-300 flex items-center justify-center shrink-0 transition-colors"
            title={isPlaying ? 'Pause forecast timeline' : 'Animate 0–48h forecast'}
          >
            {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </button>

          <div className="flex-1">
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 mb-1">
              <span>+0h</span>
              <span className="text-teal-300 font-semibold">
                {heatmapMode === 'slider' ? `Offset: +${forecastHour}h` : 'Drag slider to inspect +0h to +48h'}
              </span>
              <span>+48h</span>
            </div>
            <input
              type="range"
              min="0"
              max="48"
              step="1"
              aria-label="Forecast offset hours"
              value={forecastHour}
              onChange={(e) => {
                if (heatmapMode !== 'slider') onHeatmapModeChange('slider')
                onForecastHourChange(Number(e.target.value))
              }}
              className="w-full fleet-slider"
            />
          </div>

          <div className="hidden sm:flex items-center gap-1">
            {QUICK_OFFSETS.map((h) => (
              <button
                key={h}
                type="button"
                onClick={() => {
                  onHeatmapModeChange('slider')
                  onForecastHourChange(h)
                }}
                className={`px-2 py-1 rounded text-[11px] font-mono border transition-colors ${
                  heatmapMode === 'slider' && forecastHour === h
                    ? 'bg-teal-500/20 border-teal-400/50 text-teal-200'
                    : 'bg-navy-900 border-slate-800 text-slate-400 hover:text-slate-200'
                }`}
              >
                +{h}h
              </button>
            ))}
          </div>
        </div>

        {/* Corridor Risk Strip (Lightweight SVG/Flex Bar) */}
        <div>
          <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1.5">
            <span>Corridor Thermal Risk Strip ({selectedRoute.name})</span>
            <div className="flex flex-wrap items-center gap-2.5 font-mono">
              {['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL'].map((lvl) =>
                slotStats[lvl] > 0 ? (
                  <span key={lvl} className="inline-flex items-center gap-1 text-[10px]">
                    <span
                      className="w-2 h-2 rounded-full"
                      style={{ backgroundColor: RISK_CONFIG[lvl].color }}
                    />
                    {RISK_CONFIG[lvl].label}: {slotStats[lvl]}
                  </span>
                ) : null,
              )}
              {slotStats.unavailable > 0 && (
                <span className="inline-flex items-center gap-1 text-[10px] text-slate-300">
                  <AlertCircle className="w-3 h-3 text-slate-400" />
                  Unavailable: {slotStats.unavailable}
                </span>
              )}
            </div>
          </div>

          <div className="h-2.5 w-full rounded-full overflow-hidden bg-navy-900 border border-slate-800 flex">
            {checkpoints.map((cp) => {
              const slot = heatmapMode === 'slider' ? cp.heatmap_48h?.[forecastHour] : null
              const level = heatmapMode === 'slider' ? slot?.k || 'UNAVAILABLE' : cp.risk?.overall_risk
              const available = heatmapMode === 'slider' ? Boolean(slot?.a) : Boolean(cp.weather?.data_available)
              const color = available ? (RISK_CONFIG[level]?.color || '#64748B') : '#475569'
              const weight = Math.max(1, Number(cp.segment_miles || 1))
              return (
                <div
                  key={cp.checkpoint_number}
                  style={{
                    flexGrow: weight,
                    backgroundColor: color,
                    opacity: available ? 0.9 : 0.45,
                  }}
                  title={`CP #${cp.checkpoint_number} (${cp.distance_from_origin_miles} mi): ${
                    available ? level : 'Forecast Unavailable'
                  }`}
                />
              )
            })}
          </div>
        </div>
      </div>
    </section>
  )
}
