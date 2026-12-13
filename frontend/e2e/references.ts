import { execFile, execFileSync } from "node:child_process"
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import type { Schemas } from "../src/api/types"
import { evidence, root } from "./services"

export async function referenceComparison(prediction: Schemas["Prediction"]) {
  const path = join(evidence, `http-${prediction.prediction_id}-${prediction.target_date}.json`)
  writeFileSync(path, JSON.stringify(prediction))
  const code = String.raw`
import json,sys
from pathlib import Path
import pandas as pd,numpy as np
from road_risk.ottawa.configuration import load_context
from road_risk.ottawa.data import load_reference
c=load_context(Path(sys.argv[1]));payload=json.loads(Path(sys.argv[2]).read_text())
ref=load_reference(c,payload['period']); day=ref.loc[ref.target_date.eq(pd.Timestamp(payload['target_date']))].sort_values(['calibrated_probability','intersection_id'],ascending=[False,True])
actual=pd.DataFrame(payload['ranking']);assert len(actual)==len(day)==666
assert actual.intersection_id.tolist()==day.intersection_id.tolist()
assert actual.daily_rank.tolist()==list(range(1,667))
differences={}
for name in ['raw_logit','raw_probability','calibrated_probability']:
    np.testing.assert_allclose(actual[name],day[name],rtol=1e-9,atol=1e-10)
    differences[name]=float(np.max(np.abs(actual[name].to_numpy()-day[name].to_numpy())))
assert 'target' not in actual and 'positive_ids' not in payload
print(json.dumps(dict(date=payload['target_date'],rows=666,aligned_ids=True,exact_ranks=True,max_abs_differences=differences,positive_ids=sorted(day.loc[day.target.eq(1),'intersection_id'].tolist()))))
`
  // Keep Playwright's routing/event loop alive while the independent Python
  // oracle validates the full registered reference file. Blocking it can strand
  // genuine in-flight UI requests until their unchanged client timeout expires.
  const output = await new Promise<string>((resolve, reject) => {
    execFile(join(root, ".venv-backend/Scripts/python.exe"), ["-c", code, root, path], { cwd: root, encoding: "utf8", windowsHide: true, timeout: 120000 }, (error, stdout) => {
      if (error) reject(error); else resolve(stdout)
    })
  })
  return JSON.parse(output) as { date: string; rows: number; aligned_ids: boolean; exact_ranks: boolean; max_abs_differences: Record<string, number>; positive_ids: string[] }
}

export function specialDays() {
  const code = String.raw`
import sys,json
from pathlib import Path
from road_risk.ottawa.configuration import load_context
from road_risk.ottawa.data_readiness import load_prepared
c=load_context(Path(sys.argv[1])); result=[]
for period,name in [(2019,'test'),(2020,'stress')]:
    table=load_prepared(c,name); totals=table.groupby('target_date').target.sum()
    zero=totals.loc[totals.eq(0)].index
    missing=table.loc[table.weather_missing.eq(1),'target_date'].drop_duplicates()
    result.append(dict(period=period,no_positive=str(zero[0].date()) if len(zero) else None,missing_weather=str(missing.iloc[0].date()) if len(missing) else None,no_positive_days=len(zero),missing_weather_days=len(missing)))
print(json.dumps(result))
`
  return JSON.parse(execFileSync(join(root, ".venv-backend/Scripts/python.exe"), ["-c", code, root], { cwd: root, encoding: "utf8", windowsHide: true })) as { period: 2019 | 2020; no_positive: string | null; missing_weather: string | null; no_positive_days: number; missing_weather_days: number }[]
}
