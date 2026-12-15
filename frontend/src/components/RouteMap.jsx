import { useEffect, useMemo, useState } from 'react'
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, useMap } from 'react-leaflet'
import L from 'leaflet'
import { Layers, Map as MapIcon } from 'lucide-react'
import { RISK_CONFIG, ROUTE_COLORS, formatLocalDateTime, formatNumber } from '../utils/formatters'
import RiskBadge from './RiskBadge'

function FitBoundsEffect({ routes, selectedRoute }) {
  const map = useMap()

  useEffect(() => {
    const targetRoutes = routes && routes.length > 0 ? routes : selectedRoute ? [selectedRoute] : []
    const points = []
    targetRoutes.forEach((r) => {
      if (Array.isArray(r.geometry)) {
        r.geometry.forEach((pt) => {
          if (Array.isArray(pt) && pt.length >= 2) {
            points.push([pt[0], pt[1]])
          }
        })
      }
    })
    if (points.length >= 2) {
      const bounds = L.latLngBounds(points)
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 11 })
    }
  }, [map, routes])

  return null
}

export default function RouteMap({
  routes,
  selectedRouteId,
  onSelectRoute,
  heatmapMode,
  forecastHour,
}) {
  const [darkTiles, setDarkTiles] = useState(true)
  const [showHeatmapHalos, setShowHeatmapHalos] = useState(true)

  const selectedRoute = useMemo(
    () => routes?.find((r) => r.route_id === selectedRouteId) || routes?.[0],
    [routes, selectedRouteId],
  )

  // Order routes so selected route renders on top
  const orderedRoutes = useMemo(() => {
    if (!routes) return []
    return [...routes].sort((a, b) => {
      if (a.route_id === selectedRouteId) return 1
      if (b.route_id === selectedRouteId) return -1
      return 0
    })
  }, [routes, selectedRouteId])

  const defaultCenter = [39.8283, -98.5795]

  return (
    <section className="bg-navy-900/90 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
      {/* Map Toolbar */}
      <div className="px-4 py-3 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MapIcon className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold text-white">Interactive Corridor Map</h3>
          <span className="text-xs text-slate-400 hidden sm:inline">
            · Click any route or checkpoint marker for weather telemetry
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowHeatmapHalos((v) => !v)}
            className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors flex items-center gap-1.5 ${
              showHeatmapHalos
                ? 'bg-teal-500/15 border-teal-500/40 text-teal-200'
                : 'bg-navy-950 border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            Corridor Heatmap
          </button>

          <button
            type="button"
            onClick={() => setDarkTiles((v) => !v)}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-navy-950 border border-slate-800 text-slate-300 hover:border-slate-700 transition-colors"
          >
            {darkTiles ? 'Dark OSM' : 'Classic OSM'}
          </button>
        </div>
      </div>

      {/* Leaflet Canvas */}
      <div className={`relative h-[430px] sm:h-[490px] w-full ${darkTiles ? 'osm-dark-tiles' : ''}`}>
        <MapContainer
          center={defaultCenter}
          zoom={4}
          scrollWheelZoom
          className="h-full w-full z-10"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <FitBoundsEffect routes={routes} selectedRoute={selectedRoute} />

          {/* All Route Geometries */}
          {orderedRoutes.map((route) => {
            const isSelected = route.route_id === selectedRoute?.route_id
            const baseColor = ROUTE_COLORS[route.route_index % ROUTE_COLORS.length]
            const hasNoTravel = route.metrics?.has_no_travel

            return (
              <Polyline
                key={route.route_id}
                positions={route.geometry}
                pathOptions={{
                  color: hasNoTravel && isSelected ? '#EF4444' : baseColor,
                  weight: isSelected ? 6 : 4,
                  opacity: isSelected ? 0.95 : 0.45,
                  dashArray: isSelected ? undefined : '8 6',
                }}
                eventHandlers={{
                  click: () => onSelectRoute(route.route_id),
                }}
              />
            )
          })}

          {/* Selected Route Corridor Heatmap Halos + Checkpoint Markers */}
          {selectedRoute?.checkpoints?.map((cp) => {
            const slot = heatmapMode === 'slider' ? cp.heatmap_48h?.[forecastHour] : null
            const dataAvailable =
              heatmapMode === 'slider' ? Boolean(slot?.a) : Boolean(cp.weather?.data_available)

            const riskLevel =
              heatmapMode === 'slider'
                ? slot?.k || 'UNAVAILABLE'
                : cp.risk?.overall_risk || 'UNAVAILABLE'

            const wind = heatmapMode === 'slider' ? slot?.w : cp.weather?.wind_mph
            const rain = heatmapMode === 'slider' ? slot?.r : cp.weather?.rain_in_hr
            const snow = heatmapMode === 'slider' ? slot?.s : cp.weather?.snow_in_hr
            const timeLabel = heatmapMode === 'slider' ? slot?.t : cp.eta_utc

            const riskColor = dataAvailable
              ? RISK_CONFIG[riskLevel]?.color || '#64748B'
              : '#64748B'

            const isEndpoint = cp.is_origin || cp.is_destination

            return (
              <span key={`${selectedRoute.route_id}-cp-${cp.checkpoint_number}`}>
                {showHeatmapHalos && (
                  <CircleMarker
                    center={[cp.lat, cp.lon]}
                    radius={dataAvailable ? (riskLevel === 'LOW' ? 13 : 19) : 12}
                    pathOptions={{
                      stroke: false,
                      fillColor: riskColor,
                      fillOpacity: dataAvailable ? (riskLevel === 'LOW' ? 0.16 : 0.28) : 0.14,
                    }}
                    interactive={false}
                  />
                )}

                <CircleMarker
                  center={[cp.lat, cp.lon]}
                  radius={isEndpoint ? 8 : 6}
                  pathOptions={{
                    color: isEndpoint ? '#FFFFFF' : '#091121',
                    weight: isEndpoint ? 2.5 : 1.5,
                    fillColor: riskColor,
                    fillOpacity: dataAvailable ? 0.95 : 0.6,
                    dashArray: dataAvailable ? undefined : '3 3',
                  }}
                >
                  <Popup minWidth={230}>
                    <div className="space-y-2 text-xs">
                      <div className="flex items-center justify-between gap-2 border-b border-slate-700/80 pb-1.5">
                        <span className="font-bold text-white">
                          Checkpoint #{cp.checkpoint_number}
                          {cp.is_origin ? ' (Origin)' : cp.is_destination ? ' (Destination)' : ''}
                        </span>
                        <RiskBadge level={dataAvailable ? riskLevel : 'UNAVAILABLE'} />
                      </div>

                      <div className="grid grid-cols-2 gap-1.5 text-[11px]">
                        <div>
                          <span className="text-slate-400">Distance:</span>{' '}
                          <span className="font-mono text-slate-100">
                            {formatNumber(cp.distance_from_origin_miles, 1)} mi
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400">Segment:</span>{' '}
                          <span className="font-mono text-slate-100">
                            {formatNumber(cp.segment_miles, 1)} mi
                          </span>
                        </div>
                        <div className="col-span-2">
                          <span className="text-slate-400">
                            {heatmapMode === 'slider' ? `Forecast (+${forecastHour}h):` : 'Est. Arrival:'}
                          </span>{' '}
                          <span className="font-mono text-teal-300">{formatLocalDateTime(timeLabel)}</span>
                        </div>
                      </div>

                      {dataAvailable ? (
                        <div className="bg-navy-950/90 rounded-lg p-2 grid grid-cols-3 gap-1 text-center font-mono">
                          <div>
                            <div className="text-[10px] text-slate-400">WIND</div>
                            <div className="text-slate-100 font-semibold">
                              {formatNumber(wind, 1)} mph
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-slate-400">RAIN</div>
                            <div className="text-slate-100 font-semibold">
                              {formatNumber(rain, 2)} in/h
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-slate-400">SNOW</div>
                            <div className="text-slate-100 font-semibold">
                              {formatNumber(snow, 2)} in/h
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div className="bg-slate-800/70 border border-slate-600/60 rounded-lg p-2 text-[11px] text-slate-300">
                          Forecast data unavailable for this timestamp (beyond provider horizon).
                        </div>
                      )}

                      {heatmapMode === 'eta' && cp.risk?.load_rule_applied && (
                        <div className="text-[11px] text-amber-300 bg-amber-500/10 border border-amber-500/30 rounded px-2 py-1">
                          {cp.risk.load_rule_applied}
                        </div>
                      )}
                    </div>
                  </Popup>
                </CircleMarker>
              </span>
            )
          })}
        </MapContainer>

        {/* Floating Risk Legend */}
        <div className="absolute bottom-3 left-3 z-[400] bg-navy-950/90 backdrop-blur-sm border border-slate-800 rounded-xl px-3 py-2 flex flex-wrap items-center gap-3 text-[11px] shadow-lg">
          {['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL', 'UNAVAILABLE'].map((lvl) => (
            <span key={lvl} className="inline-flex items-center gap-1.5 text-slate-300">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: RISK_CONFIG[lvl].color }}
              />
              {RISK_CONFIG[lvl].label}
            </span>
          ))}
        </div>
      </div>
    </section>
  )
}
