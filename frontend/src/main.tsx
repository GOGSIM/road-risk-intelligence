import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import App from "./App"
import { ReadinessProvider } from "./hooks/readiness"
import "./styles/index.css"
import "./styles/explorer.css"
import "./styles/lab.css"
import "./styles/training.css"

const root = document.getElementById("root")
if (!root) throw new Error("Application root is missing")
createRoot(root).render(<StrictMode><ReadinessProvider><App /></ReadinessProvider></StrictMode>)
