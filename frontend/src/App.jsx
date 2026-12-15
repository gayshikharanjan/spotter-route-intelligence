import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router-dom'
import {
  analyzeRoutes,
  extractApiError,
  fetchHealth,
  fetchSampleScenarios,
} from './api/client'
import Header from './components/Header'
import DashboardPage from './pages/DashboardPage'
import ScenariosPage from './pages/ScenariosPage'
import { getDefaultDepartureInputs } from './utils/formatters'

export default function App() {
  const defaults = getDefaultDepartureInputs()
  const [formValues, setFormValues] = useState({
    origin: 'Chicago, IL',
    destination: 'Indianapolis, IN',
    departureDate: defaults.departureDate,
    departureTime: defaults.departureTime,
    loadWeightLbs: '35000',
    intervalMiles: 25,
    scenarioId: 'high_wind',
  })

  const [health, setHealth] = useState(null)
  const [samples, setSamples] = useState([])
  const [analysis, setAnalysis] = useState(null)
  const [selectedRouteId, setSelectedRouteId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const [heatmapMode, setHeatmapMode] = useState('eta')
  const [forecastHour, setForecastHour] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth(null))
    fetchSampleScenarios().then(setSamples).catch(() => setSamples([]))
  }, [])

  const applyAnalysisResponse = (data) => {
    setAnalysis(data)
    setSelectedRouteId(data.recommended_route_id || data.routes?.[0]?.route_id || null)
    setHeatmapMode('eta')
    setForecastHour(0)
    setIsPlaying(false)
  }

  const handleSubmitLive = async () => {
    setLoading(true)
    setError(null)
    try {
      const payload = {
        mode: 'live',
        origin: formValues.origin.trim(),
        destination: formValues.destination.trim(),
        departure_date: formValues.departureDate,
        departure_time: formValues.departureTime,
        utc_offset_minutes: new Date().getTimezoneOffset(),
        load_weight_lbs: Number(formValues.loadWeightLbs),
        interval_miles: Number(formValues.intervalMiles),
      }
      const data = await analyzeRoutes(payload)
      applyAnalysisResponse(data)
    } catch (err) {
      setError(extractApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const handleRunSample = async (scenarioId, useScenarioDefaults = false) => {
    const scenarioMeta = samples.find((s) => s.id === scenarioId)
    const nextLoad =
      useScenarioDefaults && scenarioMeta
        ? String(scenarioMeta.default_load_lbs)
        : formValues.loadWeightLbs || (scenarioMeta ? String(scenarioMeta.default_load_lbs) : '35000')
    const nextInterval =
      useScenarioDefaults && scenarioMeta
        ? scenarioMeta.default_interval_miles
        : formValues.intervalMiles || (scenarioMeta ? scenarioMeta.default_interval_miles : 25)

    if (scenarioMeta) {
      setFormValues((prev) => ({
        ...prev,
        origin: scenarioMeta.origin,
        destination: scenarioMeta.destination,
        loadWeightLbs: nextLoad,
        intervalMiles: nextInterval,
        scenarioId,
      }))
    }

    setLoading(true)
    setError(null)
    try {
      const payload = {
        mode: 'sample',
        scenario_id: scenarioId,
        departure_date: formValues.departureDate,
        departure_time: formValues.departureTime,
        utc_offset_minutes: new Date().getTimezoneOffset(),
        load_weight_lbs: Number(nextLoad),
        interval_miles: Number(nextInterval),
      }
      const data = await analyzeRoutes(payload)
      applyAnalysisResponse(data)
    } catch (err) {
      setError(extractApiError(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 flex flex-col">
      <Header health={health} analysisData={analysis} />
      <div className="flex-1">
        <Routes>
          <Route
            path="/"
            element={
              <DashboardPage
                formValues={formValues}
                setFormValues={setFormValues}
                samples={samples}
                analysis={analysis}
                loading={loading}
                error={error}
                selectedRouteId={selectedRouteId}
                setSelectedRouteId={setSelectedRouteId}
                heatmapMode={heatmapMode}
                setHeatmapMode={setHeatmapMode}
                forecastHour={forecastHour}
                setForecastHour={setForecastHour}
                isPlaying={isPlaying}
                setIsPlaying={setIsPlaying}
                onSubmitLive={handleSubmitLive}
                onRunSample={handleRunSample}
              />
            }
          />
          <Route
            path="/scenarios"
            element={<ScenariosPage samples={samples} onRunSample={handleRunSample} />}
          />
        </Routes>
      </div>
    </div>
  )
}
