import { useState } from 'react'
import {
  Calendar,
  Clock,
  FlaskConical,
  Loader2,
  MapPin,
  Navigation2,
  Route,
  Scale,
  Sparkles,
} from 'lucide-react'

const INTERVAL_OPTIONS = [10, 25, 50]

export default function RouteInputForm({
  formValues,
  onChange,
  onSubmitLive,
  onRunSample,
  samples,
  loading,
}) {
  const [errors, setErrors] = useState({})
  const [selectedSampleId, setSelectedSampleId] = useState(
    formValues.scenarioId || (samples[0]?.id ?? 'high_wind'),
  )

  const updateField = (field, value) => {
    onChange({ ...formValues, [field]: value })
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: null }))
    }
  }

  const validateLiveForm = () => {
    const nextErrors = {}
    const origin = (formValues.origin || '').trim()
    const destination = (formValues.destination || '').trim()

    if (!origin) {
      nextErrors.origin = 'Enter an origin city, address, or "lat, lon".'
    }
    if (!destination) {
      nextErrors.destination = 'Enter a destination city, address, or "lat, lon".'
    } else if (origin && origin.toLowerCase() === destination.toLowerCase()) {
      nextErrors.destination = 'Origin and destination must be different.'
    }

    if (!formValues.departureDate) {
      nextErrors.departureDate = 'Select a departure date.'
    }
    if (!formValues.departureTime) {
      nextErrors.departureTime = 'Select a departure time.'
    }

    const weight = Number(formValues.loadWeightLbs)
    if (!formValues.loadWeightLbs || Number.isNaN(weight) || weight <= 0 || weight > 200000) {
      nextErrors.loadWeightLbs = 'Enter a load weight between 1 and 200,000 lb.'
    }

    if (!INTERVAL_OPTIONS.includes(Number(formValues.intervalMiles))) {
      nextErrors.intervalMiles = 'Select 10, 25, or 50 miles.'
    }

    setErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!validateLiveForm()) return
    onSubmitLive()
  }

  const handleSampleTrigger = () => {
    const id = selectedSampleId || samples[0]?.id
    if (!id) return
    onRunSample(id)
  }

  return (
    <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl p-5 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Route className="w-4 h-4 text-teal-400" />
            <span>Dispatch Route Planner</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Enter route parameters for live Open-Meteo weather analysis, or test verified sample scenarios.
          </p>
        </div>

        {/* Sample Demonstration Quick Bar */}
        <div className="flex flex-wrap items-center gap-2 bg-navy-950/90 border border-amber-500/25 rounded-xl px-3 py-1.5">
          <FlaskConical className="w-3.5 h-3.5 text-amber-400 shrink-0" />
          <span className="text-[11px] font-semibold uppercase tracking-wider text-amber-300">
            Demo Mode:
          </span>
          <select
            aria-label="Sample scenario"
            value={selectedSampleId}
            onChange={(e) => {
              const id = e.target.value
              setSelectedSampleId(id)
              const meta = samples.find((s) => s.id === id)
              if (meta) {
                onChange({
                  ...formValues,
                  origin: meta.origin,
                  destination: meta.destination,
                  loadWeightLbs: String(meta.default_load_lbs),
                  intervalMiles: meta.default_interval_miles,
                  scenarioId: id,
                })
              }
            }}
            disabled={loading}
            className="bg-navy-900 border border-slate-700/80 rounded-lg px-2 py-1 text-xs text-slate-200 focus:outline-none focus:border-amber-400 max-w-[230px]"
          >
            {samples.map((s) => (
              <option key={s.id} value={s.id}>
                {s.category}: {s.origin} → {s.destination}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleSampleTrigger}
            disabled={loading || samples.length === 0}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-xs font-medium transition-colors disabled:opacity-50"
          >
            <Sparkles className="w-3 h-3" />
            Load Sample
          </button>
        </div>
      </div>

      <form onSubmit={handleSubmit} noValidate className="space-y-3.5">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-3.5">
          {/* Origin */}
          <div className="lg:col-span-3">
            <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Origin Location
            </label>
            <div className="relative">
              <MapPin className="w-4 h-4 text-teal-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                type="text"
                value={formValues.origin}
                onChange={(e) => updateField('origin', e.target.value)}
                placeholder="e.g., Chicago, IL"
                className={`w-full bg-navy-950 border rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500/30 transition-colors ${
                  errors.origin ? 'border-rose-500' : 'border-slate-700/80 focus:border-teal-400'
                }`}
              />
            </div>
            {errors.origin && <p className="text-[11px] text-rose-400 mt-1">{errors.origin}</p>}
          </div>

          {/* Destination */}
          <div className="lg:col-span-3">
            <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Destination Location
            </label>
            <div className="relative">
              <Navigation2 className="w-4 h-4 text-sky-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                type="text"
                value={formValues.destination}
                onChange={(e) => updateField('destination', e.target.value)}
                placeholder="e.g., Indianapolis, IN"
                className={`w-full bg-navy-950 border rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500/30 transition-colors ${
                  errors.destination ? 'border-rose-500' : 'border-slate-700/80 focus:border-teal-400'
                }`}
              />
            </div>
            {errors.destination && (
              <p className="text-[11px] text-rose-400 mt-1">{errors.destination}</p>
            )}
          </div>

          {/* Departure Date */}
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Departure Date
            </label>
            <div className="relative">
              <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                type="date"
                value={formValues.departureDate}
                onChange={(e) => updateField('departureDate', e.target.value)}
                className={`w-full bg-navy-950 border rounded-xl pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-teal-500/30 ${
                  errors.departureDate ? 'border-rose-500' : 'border-slate-700/80 focus:border-teal-400'
                }`}
              />
            </div>
            {errors.departureDate && (
              <p className="text-[11px] text-rose-400 mt-1">{errors.departureDate}</p>
            )}
          </div>

          {/* Departure Time */}
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Departure Time
            </label>
            <div className="relative">
              <Clock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                type="time"
                value={formValues.departureTime}
                onChange={(e) => updateField('departureTime', e.target.value)}
                className={`w-full bg-navy-950 border rounded-xl pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-teal-500/30 ${
                  errors.departureTime ? 'border-rose-500' : 'border-slate-700/80 focus:border-teal-400'
                }`}
              />
            </div>
            {errors.departureTime && (
              <p className="text-[11px] text-rose-400 mt-1">{errors.departureTime}</p>
            )}
          </div>

          {/* Load Weight */}
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Truck Load Weight (lb)
            </label>
            <div className="relative">
              <Scale className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                type="number"
                inputMode="numeric"
                min="1"
                max="200000"
                step="1"
                value={formValues.loadWeightLbs}
                onChange={(e) => updateField('loadWeightLbs', e.target.value)}
                placeholder="35000"
                aria-label="Truck load weight in pounds"
                className={`w-full bg-navy-950 border rounded-xl pl-9 pr-9 py-2 text-sm font-mono text-white focus:outline-none focus:ring-2 focus:ring-teal-500/30 ${
                  errors.loadWeightLbs ? 'border-rose-500' : 'border-slate-700/80 focus:border-teal-400'
                }`}
              />
              <span className="text-[11px] font-mono text-slate-500 absolute right-3 top-2.5 pointer-events-none">
                lb
              </span>
            </div>
            {errors.loadWeightLbs && (
              <p className="text-[11px] text-rose-400 mt-1">{errors.loadWeightLbs}</p>
            )}
          </div>
        </div>

        {/* Bottom Controls: Checkpoint Interval + Calculate Action */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1 border-t border-slate-800/70">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              Weather Checkpoint Interval
            </span>
            <div className="grid grid-cols-3 bg-navy-950 border border-slate-700/80 rounded-xl p-0.5 min-w-[210px]">
              {INTERVAL_OPTIONS.map((opt) => {
                const active = Number(formValues.intervalMiles) === opt
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => updateField('intervalMiles', opt)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-mono font-medium transition-colors ${
                      active
                        ? 'bg-teal-500 text-navy-950 font-semibold shadow'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {opt} mi
                  </button>
                )
              })}
            </div>
            <span className="text-[11px] text-slate-500 hidden md:inline">
              Wind escalation triggers above 30,000 lb (45–54 mph) and 40,000 lb (35–44 mph)
            </span>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-teal-500 hover:bg-teal-400 text-navy-950 font-semibold text-sm shadow-lg shadow-teal-500/20 transition-all disabled:opacity-60 whitespace-nowrap"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Analyzing Routes...</span>
              </>
            ) : (
              <span>Calculate Routes</span>
            )}
          </button>
        </div>
      </form>
    </section>
  )
}
