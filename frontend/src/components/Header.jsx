import { Link, useLocation } from 'react-router-dom'
import { CloudLightning, FlaskConical, Navigation, Radio, ShieldCheck } from 'lucide-react'

export default function Header({ health, analysisData }) {
  const location = useLocation()

  const isSample = Boolean(analysisData?.is_sample_data)
  const apiHealthy = health?.status === 'ok'
  const routingMode = health?.providers?.routing

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/95 backdrop-blur-md">
      <div className="max-w-[1600px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        {/* Brand */}
        <Link to="/" className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-teal-400 to-teal-600 flex items-center justify-center shadow-lg shadow-teal-500/20">
            <Navigation className="w-5 h-5 text-navy-950 stroke-[2.4]" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm sm:text-base font-bold tracking-tight text-white group-hover:text-teal-300 transition-colors">
                Spotter Route Intelligence
              </span>
              <span className="hidden md:inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider bg-teal-500/10 text-teal-300 border border-teal-500/25">
                Fleet Safety
              </span>
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">
              Weather-Aware Heavy Freight Routing & Risk Telemetry
            </p>
          </div>
        </Link>

        {/* Center Navigation */}
        <nav className="flex items-center gap-1 bg-navy-900/90 p-1 rounded-lg border border-slate-800/80">
          <Link
            to="/"
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors flex items-center gap-1.5 ${
              location.pathname === '/'
                ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Planning Dashboard</span>
          </Link>
          <Link
            to="/scenarios"
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors flex items-center gap-1.5 ${
              location.pathname === '/scenarios'
                ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FlaskConical className="w-3.5 h-3.5" />
            <span>Sample Scenarios & Rules</span>
          </Link>
        </nav>

        {/* Right Weather & API Status */}
        <div className="hidden lg:flex items-center gap-3">
          {isSample ? (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-amber-500/15 border border-amber-500/35 text-amber-300 text-xs font-medium">
              <FlaskConical className="w-3.5 h-3.5" />
              <span>Sample Demo Mode</span>
            </div>
          ) : (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-navy-900 border border-slate-800 text-xs">
              <CloudLightning className="w-3.5 h-3.5 text-teal-400" />
              <span className="text-slate-300">Open-Meteo Hourly</span>
              <span className="text-slate-600">|</span>
              <Radio className={`w-3 h-3 ${apiHealthy ? 'text-emerald-400' : 'text-amber-400'}`} />
              <span className="text-slate-400">
                {routingMode === 'openrouteservice'
                  ? 'ORS HGV'
                  : routingMode === 'osrm_fallback'
                    ? 'OSRM Fallback'
                    : 'API Checking'}
              </span>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
