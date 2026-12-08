import { useEffect, useState } from "react"

export const labSections = ["overview", "experiments", "features", "calibration", "validation"] as const
export type LabSection = (typeof labSections)[number]
export type Route = { page: "risk" } | { page: "lab"; section: LabSection }

export function readRoute(hash: string): Route {
  const section = hash.replace(/^#\/?/, "").split("/")
  if (section[0] !== "model-lab") return { page: "risk" }
  return { page: "lab", section: labSections.find(value => value === section[1]) ?? "overview" }
}
export function useNavigation() {
  const [route, setRoute] = useState<Route>(() => readRoute(window.location.hash))
  const [lastLab, setLastLab] = useState<LabSection>(() => {
    const current = readRoute(window.location.hash)
    return current.page === "lab" ? current.section : "overview"
  })
  useEffect(() => {
    const change = () => {
      const next = readRoute(window.location.hash)
      setRoute(next)
      if (next.page === "lab") setLastLab(next.section)
    }
    window.addEventListener("hashchange", change)
    return () => window.removeEventListener("hashchange", change)
  }, [])
  return { route, lastLab }
}
