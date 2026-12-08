import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react"
import { Map as LibreMap, Popup, LngLatBounds, setWorkerUrl, type GeoJSONSource, type StyleSpecification, type ExpressionSpecification } from "maplibre-gl"
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url"
import "maplibre-gl/dist/maplibre-gl.css"
import { Expand, LocateFixed, Minus, Plus, RotateCcw, Scan } from "lucide-react"
import { IconButton, SegmentedControl } from "@/components/shared"
import { formatCount, formatProbability } from "@/lib/format"
import type { Schemas } from "@/api/types"
import type { Geography, Prediction } from "./contracts"

const neutral = (): StyleSpecification => ({ version: 8, transition: { duration: 0, delay: 0 }, sources: {}, layers: [{ id: "neutral-background", type: "background", paint: { "background-color": "#F7F5F1" } }] })
// Vite relocates optimized modules; the v6 worker must be an explicit local asset.
setWorkerUrl(workerUrl)
const palette = ["#a7a5a0", "#e9dba3", "#dfb854", "#d88b40", "#b85c39", "#842d24"]
type Props = { geography: Geography; applied: Prediction | null; selected: string | null; outcomes: Schemas["Outcomes"] | null; onSelect: (id: string) => void; centerRequest: number; active: boolean }

export default function RiskMap(props: Props) {
  const { geography, applied, selected, outcomes } = props
  const container = useRef<HTMLDivElement>(null)
  const outer = useRef<HTMLDivElement>(null)
  const mapRef = useRef<LibreMap | null>(null)
  const latest = useRef(props); latest.current = props
  const instance = useId()
  const [mode, setMode] = useState<"all" | "top-k">("all")
  const modeRef = useRef(mode); modeRef.current = mode
  const [basemap, setBasemap] = useState<"loading" | "ready" | "unavailable">("loading")
  const [mapError, setMapError] = useState(false)
  const [view, setView] = useState({ center: "", zoom: "", rendered: 0 })
  const [sourceReady, setSourceReady] = useState({ prediction: "", k: "", priority: 0, observed: 0, selected: "" })
  const sourceGeneration = useRef(0)
  const uploaded = useRef<{ source: GeoJSONSource; identity: string; complete: Promise<void> } | null>(null)
  const featureStates = useRef<{ source: GeoJSONSource | null; priority: Set<string>; observed: Set<string>; selected: string }>({ source: null, priority: new Set(), observed: new Set(), selected: "" })
  const lastCenterRequest = useRef(0)
  const [ready, setReady] = useState(false)
  const [fullscreenError, setFullscreenError] = useState(false)
  const data = useMemo(() => {
    const ranking = new Map(applied?.ranking.map(row => [row.intersection_id, row]))
    return { type: "FeatureCollection" as const, features: geography.features.map(feature => {
      const id = feature.properties.intersection_id; const row = ranking.get(id)
      return { ...feature, id, properties: { ...feature.properties, scored: !!row, score: row?.score ?? null, percentile: row?.risk_percentile ?? 0 } }
    }) }
  }, [geography, applied])
  const dataRef = useRef(data); dataRef.current = data

  const recordView = useCallback(() => {
    const map = mapRef.current
    if (!map || !map.getLayer("risk-points")) return
    const center = map.getCenter()
    const priority = new Set(latest.current.applied?.ranking.filter(row => row.selected_top_k).map(row => row.intersection_id))
    const ids = new Set(map.queryRenderedFeatures(undefined, { layers: ["risk-points"] }).filter(feature => modeRef.current !== "top-k" || !latest.current.applied || priority.has(String(feature.id))).map(feature => feature.id))
    const next = { center: `${center.lng},${center.lat}`, zoom: String(map.getZoom()), rendered: ids.size }
    setView(previous => previous.center === next.center && previous.zoom === next.zoom && previous.rendered === next.rendered ? previous : next)
  }, [])
  const updateLayers = useCallback(() => {
    const map = mapRef.current
    if (!map?.getSource("cohort")) return
    const generation = ++sourceGeneration.current
    const data = dataRef.current; const applied = latest.current.applied
    const source = map.getSource("cohort") as GeoJSONSource
    const priority = applied?.ranking.filter(row => row.selected_top_k).map(row => row.intersection_id) ?? []
    const observed = latest.current.outcomes?.positive_ids ?? []
    const identity = `${latest.current.geography.fingerprint}:${applied?.prediction_id ?? "unapplied"}`
    const markRendered = () => {
      if (mapRef.current !== map || generation !== sourceGeneration.current) return
      const selected = latest.current.selected ?? ""
      map.once("render", () => { if (mapRef.current === map && generation === sourceGeneration.current) setSourceReady({ prediction: applied?.prediction_id ?? "", k: applied ? String(applied.top_k) : "", priority: priority.filter(id => map.getFeatureState({source:"cohort",id}).priority === true).length, observed: observed.filter(id => map.getFeatureState({source:"cohort",id}).observed === true).length, selected: selected && map.getFeatureState({source:"cohort",id:selected}).chosen === true ? selected : "" }) })
      map.triggerRepaint()
    }
    // K, selection and outcomes update feature state; unchanged scores/geometry
    // need no worker upload. A new applied identity uploads the 666-row source.
    if (uploaded.current?.source === source && uploaded.current.identity === identity) void uploaded.current.complete.then(markRendered).catch(() => { if (mapRef.current === map && generation === sourceGeneration.current) setMapError(true) })
    else {
      const complete = source.setData(data)
      uploaded.current = { source, identity, complete }
      void complete.then(markRendered).catch(() => { if (mapRef.current === map && map.getSource("cohort") === source && generation === sourceGeneration.current) setMapError(true) })
    }
    if (featureStates.current.source !== source) featureStates.current = { source, priority: new Set(), observed: new Set(), selected: "" }
    for (const [name, ids] of [["priority", priority], ["observed", observed]] as const) {
      const next = new Set(ids); const previous = featureStates.current[name]
      previous.forEach(id => { if (!next.has(id)) map.setFeatureState({ source: "cohort", id }, { [name]: false }) })
      next.forEach(id => { if (!previous.has(id)) map.setFeatureState({ source: "cohort", id }, { [name]: true }) })
      featureStates.current[name] = next
    }
    const chosen = latest.current.selected ?? ""
    if (featureStates.current.selected !== chosen) {
      if (featureStates.current.selected) map.setFeatureState({ source: "cohort", id: featureStates.current.selected }, { chosen: false })
      if (chosen) map.setFeatureState({ source: "cohort", id: chosen }, { chosen: true })
      featureStates.current.selected = chosen
    }
    const opacity: number | ExpressionSpecification = modeRef.current === "top-k" && applied ? ["case", ["boolean", ["feature-state", "priority"], false], 1, 0] : 1
    map.setPaintProperty("risk-points", "circle-opacity", opacity); map.setPaintProperty("risk-points", "circle-stroke-opacity", opacity)
  }, [])

  useEffect(() => {
    if (!container.current) return
    let map: LibreMap
    try {
      map = new LibreMap({ container: container.current, style: neutral(), attributionControl: false, fadeDuration: 0, maxTileCacheSize: 128,
        transformRequest: url => {
          const parsed = new URL(url)
          if (parsed.protocol !== "https:" || parsed.hostname !== "tiles.openfreemap.org") throw new Error("Unapproved basemap resource")
          return { url, credentials: "same-origin" }
        } })
    } catch { setMapError(true); return }
    mapRef.current = map
    const popup = new Popup({ closeButton: false, closeOnClick: true, offset: 12 })
    const controller = new AbortController()
    let alive = true; let fitted = false; let failed = false; let baseStyleApplied = false
    const fallback = () => {
      if (!alive || failed) return
      failed = true; clearTimeout(timer); controller.abort(); setBasemap("unavailable")
      // Replacing a style preserves the Map instance and camera. Local layers
      // are reinstalled by style.load even if the remote style never completed.
      map.setStyle(neutral())
    }
    const timer = setTimeout(fallback, 12000)
    const install = () => {
      if (!alive) return
      if (!map.getSource("cohort")) {
        // Promoting the string property preserves leading zeros through vector
        // tiling and keeps feature-state IDs aligned with backend identities.
        map.addSource("cohort", { type: "geojson", data: dataRef.current, promoteId: "intersection_id" })
        map.addLayer({ id: "risk-points", type: "circle", source: "cohort", paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 8, 3, 14, 5], "circle-color": ["case", ["get", "scored"], ["interpolate", ["linear"], ["get", "percentile"], 0, palette[0]!, 0.2, palette[1]!, 0.4, palette[2]!, 0.6, palette[3]!, 0.8, palette[4]!, 1, palette[5]!], palette[0]!], "circle-stroke-width": 0.7, "circle-stroke-color": "#FCFBF8" } })
        map.addLayer({ id: "priority-outline", type: "circle", source: "cohort", paint: { "circle-radius": 7, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": "#a34e32", "circle-stroke-width": 2, "circle-stroke-opacity": ["case", ["boolean", ["feature-state", "priority"], false], 1, 0] } })
        map.addLayer({ id: "observed-outcomes", type: "circle", source: "cohort", paint: { "circle-radius": 4, "circle-color": "#177b9a", "circle-stroke-color": "#ffffff", "circle-stroke-width": 2, "circle-opacity": ["case", ["boolean", ["feature-state", "observed"], false], 1, 0], "circle-stroke-opacity": ["case", ["boolean", ["feature-state", "observed"], false], 1, 0] } })
        map.addLayer({ id: "selected-point", type: "circle", source: "cohort", paint: { "circle-radius": 11, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": "#292927", "circle-stroke-width": 2, "circle-stroke-opacity": ["case", ["boolean", ["feature-state", "chosen"], false], 1, 0] } })
      }
      updateLayers()
      if (!fitted) {
        const bounds = new LngLatBounds(); latest.current.geography.features.forEach(feature => bounds.extend(feature.geometry.coordinates))
        map.fitBounds(bounds, { padding: 48, duration: 0 }); fitted = true
      }
      setReady(true)
    }
    map.on("style.load", install)
    map.on("error", fallback)
    map.on("moveend", recordView); map.on("idle", recordView)
    map.on("sourcedata", event => { if (event.sourceId === "cohort" && event.isSourceLoaded) map.once("render", recordView) })
    map.on("idle", () => { if (baseStyleApplied && !failed) { clearTimeout(timer); setBasemap("ready") } })
    map.on("click", event => {
      if (!map.getLayer("risk-points")) return
      const feature = map.queryRenderedFeatures(event.point, { layers: ["risk-points"] }).find(feature => modeRef.current !== "top-k" || !latest.current.applied || latest.current.applied.ranking.some(row => row.intersection_id === feature.properties.intersection_id && row.selected_top_k))
      const id: unknown = feature?.properties.intersection_id
      if (typeof id === "string") latest.current.onSelect(id)
    })
    map.on("mousemove", event => {
      if (!map.getLayer("risk-points")) return
      const feature = map.queryRenderedFeatures(event.point, { layers: ["risk-points"] }).find(feature => modeRef.current !== "top-k" || !latest.current.applied || latest.current.applied.ranking.some(row => row.intersection_id === feature.properties.intersection_id && row.selected_top_k))
      map.getCanvas().style.cursor = feature ? "pointer" : ""
      const id: unknown = feature?.properties.intersection_id
      const point = latest.current.geography.features.find(item => item.properties.intersection_id === id)
      if (!point) { popup.remove(); return }
      const row = latest.current.applied?.ranking.find(item => item.intersection_id === id)
      const content = document.createElement("div"); const title = document.createElement("strong"); const text = document.createElement("p")
      title.textContent = point.properties.display_name; text.textContent = `${point.properties.intersection_id}${row ? ` · Rank ${row.daily_rank} · ${latest.current.applied?.score_kind === "count" ? `${formatCount(row.historical_count)} collisions` : formatProbability(row.calibrated_probability)}` : " · No applied prediction"}`
      content.append(title, text); popup.setLngLat(point.geometry.coordinates).setDOMContent(content).addTo(map)
    })
    map.getCanvas().setAttribute("aria-label", "Ottawa intersection map. Arrow keys pan; plus and minus zoom. Intersections are also selectable from the ranking list.")
    const resize = new ResizeObserver(() => { if (container.current?.clientWidth) map.resize() })
    resize.observe(container.current)
    const styleUrl: unknown = latest.current.geography.basemap.style_url
    if (styleUrl !== "https://tiles.openfreemap.org/styles/positron") fallback()
    else void fetch(styleUrl, { signal: controller.signal, credentials: "omit" }).then(async response => {
      if (!response.ok) throw new Error("Basemap style unavailable")
      const style: unknown = await response.json()
      if (!style || typeof style !== "object" || !("version" in style) || style.version !== 8 || !("layers" in style) || !Array.isArray(style.layers) || !("sources" in style)) throw new Error("Invalid basemap style")
      if (alive && !failed) { baseStyleApplied = true; map.setStyle({ ...style as StyleSpecification, transition: { duration: 0, delay: 0 } }) }
    }).catch(() => { if (alive && !failed) fallback() })
    return () => { alive = false; controller.abort(); clearTimeout(timer); resize.disconnect(); popup.remove(); map.remove(); mapRef.current = null }
  }, [recordView, updateLayers])

  useEffect(() => { if (ready) updateLayers() }, [data, selected, outcomes, mode, ready, updateLayers])
  useEffect(() => {
    const map = mapRef.current
    const point = latest.current.geography.features.find(feature => feature.properties.intersection_id === selected)
    if (!map || !point || !ready) return
    const pixel = map.project(point.geometry.coordinates); const width = map.getContainer().clientWidth; const height = map.getContainer().clientHeight
    if (pixel.x < 54 || pixel.x > width - 380 || pixel.y < 90 || pixel.y > height - 100) map.easeTo({ center: point.geometry.coordinates, offset: [-Math.min(180, width / 5), 0], duration: 0 })
  }, [selected, ready])
  useEffect(() => {
    if (!props.active) return
    const frame = requestAnimationFrame(() => { mapRef.current?.resize(); recordView() })
    return () => cancelAnimationFrame(frame)
  }, [props.active, recordView])
  useEffect(() => {
    if (!props.centerRequest || !selected || props.centerRequest === lastCenterRequest.current) return
    lastCenterRequest.current = props.centerRequest
    const point = geography.features.find(feature => feature.properties.intersection_id === selected)
    if (point) mapRef.current?.easeTo({ center: point.geometry.coordinates, zoom: Math.max(mapRef.current.getZoom(), 12), duration: 0 })
  }, [props.centerRequest, selected, geography])
  const fit = () => {
    const bounds = new LngLatBounds(); geography.features.forEach(feature => bounds.extend(feature.geometry.coordinates))
    mapRef.current?.fitBounds(bounds, { padding: 48, duration: 0, bearing: 0, pitch: 0 })
  }
  const fullscreen = async () => {
    try { if (document.fullscreenElement) await document.exitFullscreen(); else await outer.current?.closest(".explorer-workspace")?.requestFullscreen(); setFullscreenError(false) }
    catch { setFullscreenError(true) }
  }
  return <div ref={outer} className="risk-map" role="region" aria-label="Ottawa map" data-map-instance={instance} data-point-count={data.features.length} data-selected-id={selected ?? ""} data-visible-count={view.rendered} data-map-center={view.center} data-map-zoom={view.zoom} data-outcome-count={outcomes?.positive_ids.length ?? 0} data-rendered-prediction={sourceReady.prediction} data-rendered-k={sourceReady.k} data-rendered-priority={sourceReady.priority} data-rendered-observed={sourceReady.observed} data-rendered-selected={sourceReady.selected}>
    <div ref={container} className="map-canvas" />
    {!mapError && applied && (sourceReady.prediction !== applied.prediction_id || sourceReady.k !== String(applied.top_k)) && <div className="local-layer-update" role="status">Updating local map layers · {applied.target_date}</div>}
    {mapError ? <div role="alert" className="map-warning">Interactive map unavailable in this browser. Ranking, details and export remain available.</div> : <>
      <div className="map-controls"><IconButton label="Zoom in" onClick={() => mapRef.current?.zoomIn({ duration: 0 })}><Plus /></IconButton><IconButton label="Zoom out" onClick={() => mapRef.current?.zoomOut({ duration: 0 })}><Minus /></IconButton><IconButton label="Reset map view" onClick={fit}><RotateCcw /></IconButton><IconButton label="Fit all intersections" onClick={fit}><Scan /></IconButton><IconButton label="Toggle map fullscreen" onClick={() => void fullscreen()}><Expand /></IconButton><IconButton label="Center selected intersection" disabled={!selected} onClick={() => { const point = geography.features.find(f => f.properties.intersection_id === selected); if (point) mapRef.current?.easeTo({ center: point.geometry.coordinates, duration: 0 }) }}><LocateFixed /></IconButton></div>
      <div className="map-view-control"><SegmentedControl label="Map visibility" value={mode} onChange={setMode} options={[{ value: "all", label: "All points" }, { value: "top-k", label: "TOP-K only" }]} /></div>
      {basemap !== "ready" && <div className="map-warning" role="status">{basemap === "loading" ? "Loading basemap · local points available" : "Basemap unavailable · local WGS84 points remain available"}</div>}
      {fullscreenError && <p className="fullscreen-error" role="alert">Fullscreen could not open. Browser permission may be required.</p>}
    </>}
    <div className="risk-legend"><strong>Relative {applied?.score_kind === "count" ? "historical rank" : "risk rank"}</strong><div><span className="legend-ramp">{palette.map(color => <i key={color} style={{ background: color }} />)}</span><span className="legend-priority">◯ TOP-K</span>{outcomes && <span className="legend-outcomes">● Observed positive</span>}</div><small>Lower → Higher · Rank is not absolute safety</small></div>
    <div className="map-attribution"><a href="https://openfreemap.org/" target="_blank" rel="noreferrer">OpenFreeMap</a> · <a href="https://www.openmaptiles.org/" target="_blank" rel="noreferrer">OpenMapTiles</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a> · <a href={typeof geography.provenance.licence_url === "string" && /^https:\/\/([a-z0-9-]+\.)*ottawa\.ca\//i.test(geography.provenance.licence_url) ? geography.provenance.licence_url : "https://ottawa.ca/"} title={geography.attribution} target="_blank" rel="noreferrer">City of Ottawa</a></div>
  </div>
}
