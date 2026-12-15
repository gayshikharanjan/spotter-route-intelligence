import { useEffect, useMemo } from 'react'
import { AlertCircle, AlertTriangle, Compass, FlaskConical, Info, Loader2 } from 'lucide-react'
import CheckpointTable from '../components/CheckpointTable'
import ForecastHeatmapControl from '../components/ForecastHeatmapControl'
import RecommendationPanel from '../components/RecommendationPanel'
import RouteComparison from '../components/RouteComparison'
import RouteInputForm from '../components/RouteInputForm'
import RouteMap from '../components/RouteMap'

export default function DashboardPage({
  formValues,
  setFormValues,
  samples,
  analysis,
  loading,
  error,
  selectedRouteId,
  setSelectedRouteId,
  heatmapMode,
  setHeatmapMode,
  forecastHour,
  setForecastHour,
  isPlaying,
  setIsPlaying,
  onSubmitLive,
  onRunSample,
}) {
  // Play/pause loop for 0-48h forecast slider
  useEffect(() => {
    if (!isPlaying) return undefined
    const timer = setInterval(() => {
      setForecastHour((prev) => (prev >= 48 ? 0 : prev + 1))
    }, 450)
    return () => clearInterval(timer)
  }, [isPlaying, setForecastHour])

  const selectedRoute = useMemo(() => {
    if (!analysis?.routes?.length) return null
    return analysis.routes.find((r) => r.route_id === selectedRouteId) || analysis.routes[0]
  }, [analysis, selectedRouteId])

  return (
    <main className="max-w-[1600px] mx-auto px-4 sm:px-6 py-5 space-y-5">
      <RouteInputForm
        formValues={formValues}
        onChange={setFormValues}
        onSubmitLive={onSubmitLive}
        onRunSample={onRunSample}
        samples={samples}
        loading={loading}
      />

      {/* API Error Banner */}
      {error && (
        <div
          role="alert"
          className="bg-rose-950/50 border border-rose-500/50 rounded-2xl p-4 flex items-start gap-3 text-rose-200"
        >
          <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div className="text-sm">
            <p className="font-semibold text-rose-100">Route Analysis Could Not Complete</p>
            <p className="text-rose-200/90 mt-0.5">{error}</p>
          </div>
        </div>
      )}

      {/* Provider / Sample Notices */}
      {analysis?.warnings?.length > 0 && (
        <div
          className={`rounded-2xl border p-3.5 flex items-start gap-3 text-xs ${
            analysis.is_sample_data
              ? 'bg-amber-950/35 border-amber-500/40 text-amber-200'
              : 'bg-navy-900/90 border-slate-700/80 text-slate-300'
          }`}
        >
          {analysis.is_sample_data ? (
            <FlaskConical className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          ) : (
            <Info className="w-4 h-4 text-teal-400 shrink-0 mt-0.5" />
          )}
          <ul className="space-y-1">
            {analysis.warnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="bg-navy-900/80 border border-slate-800/80 rounded-2xl p-12 flex flex-col items-center justify-center text-center">
          <Loader2 className="w-9 h-9 text-teal-400 animate-spin mb-3" />
          <h3 className="text-base font-semibold text-white">
            Evaluating Driving Corridors & Hourly Forecasts
          </h3>
          <p className="text-xs text-slate-400 mt-1 max-w-md">
            Geocoding locations, generating alternative routes, sampling checkpoints, and querying
            Open-Meteo hourly weather telemetry...
          </p>
        </div>
      )}

      {/* Empty State */}
      {!loading && !analysis && !error && (
        <div className="bg-navy-900/75 border border-slate-800/80 rounded-2xl p-10 flex flex-col items-center justify-center text-center">
          <div className="w-12 h-12 rounded-2xl bg-teal-500/10 border border-teal-500/30 flex items-center justify-center mb-4">
            <Compass className="w-6 h-6 text-teal-400" />
          </div>
          <h3 className="text-lg font-semibold text-white">Ready to Analyze Freight Routes</h3>
          <p className="text-sm text-slate-400 max-w-xl mt-1.5">
            Enter an origin, destination, departure schedule, truck load weight, and checkpoint
            interval above — or click <strong className="text-amber-300">Load Sample</strong> to
            inspect verified wind, rain, snow, and NO TRAVEL scenarios immediately.
          </p>

          {samples.length > 0 && (
            <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
              {samples.slice(0, 4).map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => onRunSample(s.id, true)}
                  className="px-3 py-1.5 rounded-xl bg-navy-950 hover:bg-navy-800 border border-slate-800 hover:border-teal-500/40 text-xs text-slate-300 transition-colors"
                >
                  Try: <span className="text-teal-300 font-medium">{s.category}</span> ({s.origin} →{' '}
                  {s.destination})
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Active Analysis Dashboard */}
      {!loading && analysis && (
        <>
          <RecommendationPanel analysis={analysis} />

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            {/* Left Column: Route Comparison + Weather Checkpoint Table */}
            <div className="xl:col-span-5 space-y-5">
              <RouteComparison
                routes={analysis.routes}
                selectedRouteId={selectedRoute?.route_id}
                onSelectRoute={setSelectedRouteId}
              />

              {selectedRoute?.metrics?.load_rules_triggered?.length > 0 && (
                <div className="bg-amber-950/35 border border-amber-500/40 rounded-2xl p-3.5 flex items-start gap-2.5 text-xs text-amber-200">
                  <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <div>
                    <span className="font-semibold">Load Escalation Rules Active: </span>
                    {selectedRoute.metrics.load_rules_triggered.join(' · ')}
                  </div>
                </div>
              )}

              <CheckpointTable route={selectedRoute} />
            </div>

            {/* Right Column: Interactive Map + 0-48h Weather Heatmap Slider */}
            <div className="xl:col-span-7 space-y-5">
              <ForecastHeatmapControl
                selectedRoute={selectedRoute}
                heatmapMode={heatmapMode}
                onHeatmapModeChange={(mode) => {
                  setHeatmapMode(mode)
                  if (mode === 'eta') setIsPlaying(false)
                }}
                forecastHour={forecastHour}
                onForecastHourChange={setForecastHour}
                isPlaying={isPlaying}
                onTogglePlay={() => setIsPlaying((p) => !p)}
              />

              <RouteMap
                routes={analysis.routes}
                selectedRouteId={selectedRoute?.route_id}
                onSelectRoute={setSelectedRouteId}
                heatmapMode={heatmapMode}
                forecastHour={forecastHour}
              />
            </div>
          </div>
        </>
      )}
    </main>
  )
}
