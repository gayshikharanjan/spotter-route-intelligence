import { useNavigate } from 'react-router-dom'
import { ArrowRight, FlaskConical, Scale, ShieldCheck } from 'lucide-react'
import RiskBadge from '../components/RiskBadge'

const THRESHOLD_ROWS = [
  { factor: 'Wind (mph)', low: '< 25', mod: '25 – 34', high: '35 – 44', severe: '45 – 54', noTravel: '≥ 55' },
  { factor: 'Rain (in/hr)', low: '< 0.10', mod: '0.10 – 0.25', high: '> 0.25 – 0.50', severe: '> 0.50 – 1.00', noTravel: '> 1.00' },
  { factor: 'Snow (in/hr)', low: '< 0.5', mod: '0.5 – 1.0', high: '> 1.0 – 2.0', severe: '> 2.0 – 3.0', noTravel: '> 3.0' },
]

export default function ScenariosPage({ samples, onRunSample }) {
  const navigate = useNavigate()

  const handleLaunch = (scenarioId) => {
    navigate('/')
    onRunSample(scenarioId, true)
  }

  return (
    <main className="max-w-[1400px] mx-auto px-4 sm:px-6 py-6 space-y-6">
      {/* Sample Demonstration Scenarios */}
      <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl p-5 shadow-xl">
        <div className="flex items-center gap-2 mb-1">
          <FlaskConical className="w-5 h-5 text-amber-400" />
          <h1 className="text-lg font-bold text-white">Sample Demonstration Scenarios</h1>
        </div>
        <p className="text-xs text-slate-400 mb-5">
          Deterministic route and hourly weather fixtures executed through the production risk &
          recommendation engine. Clearly flagged as sample mode and never presented as live API data.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {samples.map((s) => (
            <div
              key={s.id}
              className="bg-navy-950/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between hover:border-teal-500/40 transition-colors"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="px-2 py-0.5 rounded bg-amber-500/15 border border-amber-500/35 text-amber-300 text-[10px] font-semibold uppercase tracking-wider">
                    {s.category}
                  </span>
                  <span className="text-[11px] font-mono text-slate-400">
                    {s.route_count} routes · {s.default_interval_miles}m
                  </span>
                </div>
                <h3 className="text-sm font-semibold text-white">{s.title}</h3>
                <p className="text-xs text-teal-300 font-mono mt-1">
                  {s.origin} → {s.destination}
                </p>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{s.description}</p>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between">
                <span className="text-[11px] font-mono text-slate-400">
                  {Number(s.default_load_lbs).toLocaleString()} lb
                </span>
                <button
                  type="button"
                  onClick={() => handleLaunch(s.id)}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-navy-950 text-xs font-semibold transition-colors"
                >
                  Run Scenario
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Risk Engine Rules & Threshold Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <section className="lg:col-span-7 bg-navy-900/90 border border-slate-800/80 rounded-2xl p-5 shadow-xl">
          <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-teal-400" />
            Weather Risk Assessment Thresholds
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-3">Parameter</th>
                  <th className="py-2 px-2"><RiskBadge level="LOW" /></th>
                  <th className="py-2 px-2"><RiskBadge level="MODERATE" /></th>
                  <th className="py-2 px-2"><RiskBadge level="HIGH" /></th>
                  <th className="py-2 px-2"><RiskBadge level="SEVERE" /></th>
                  <th className="py-2 pl-2"><RiskBadge level="NO_TRAVEL" /></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 font-mono">
                {THRESHOLD_ROWS.map((row) => (
                  <tr key={row.factor}>
                    <td className="py-3 pr-3 font-sans font-semibold text-slate-200">{row.factor}</td>
                    <td className="py-3 px-2 text-slate-300">{row.low}</td>
                    <td className="py-3 px-2 text-slate-300">{row.mod}</td>
                    <td className="py-3 px-2 text-slate-300">{row.high}</td>
                    <td className="py-3 px-2 text-slate-300">{row.severe}</td>
                    <td className="py-3 pl-2 text-red-300 font-semibold">{row.noTravel}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-slate-400 mt-3">
            Overall checkpoint risk equals the highest individual risk across wind (after load
            rules), rain, and snow. Lower conditions never offset a higher hazard.
          </p>
        </section>

        <section className="lg:col-span-5 bg-navy-900/90 border border-slate-800/80 rounded-2xl p-5 shadow-xl space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-white mb-2 flex items-center gap-2">
              <Scale className="w-4 h-4 text-teal-400" />
              Truck Load Escalation & Ranking Rules
            </h2>
            <ul className="space-y-1.5 text-xs text-slate-300 list-disc list-inside">
              <li>Wind ≥ 55 mph: <strong>NO TRAVEL</strong> for every load weight.</li>
              <li>Wind 45–54 mph + load &gt; 30,000 lb: upgraded to <strong>NO TRAVEL</strong>.</li>
              <li>Wind 35–44 mph + load &gt; 40,000 lb: upgraded to <strong>SEVERE</strong>.</li>
            </ul>
          </div>

          <div className="pt-3 border-t border-slate-800">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-teal-300 mb-2">
              Lexicographic Route Recommendation Priority
            </h3>
            <ol className="space-y-1 text-xs text-slate-300 list-decimal list-inside font-mono">
              <li>Exclude routes with any NO TRAVEL condition</li>
              <li>Fewest SEVERE segment miles</li>
              <li>Fewest HIGH-risk segment miles</li>
              <li>Lowest distance-weighted average risk score</li>
              <li>Shortest estimated travel duration</li>
            </ol>
          </div>
        </section>
      </div>
    </main>
  )
}
