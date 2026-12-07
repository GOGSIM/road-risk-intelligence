# Road Accident Risk Intelligence

## Application V1 — Implementation Roadmap

**Project:** Project A  
**Research version:** Ottawa V2  
**Official model:** ottawa_v2_lr_01  
**Application version:** V1.0  
**Architecture:** Local Modular Monolith  
**Status:** Planned

---

# 1. Purpose

This roadmap defines the implementation sequence for transforming the completed Ottawa V2 ML research into a reproducible local web application.

The original ML research must remain preserved.

Application engineering consists of extracting reusable ML components, building the backend, implementing the approved interface, integrating real data and providing a reliable local launch workflow.

---

# 2. Sources of Truth

Before implementing any task, read:

- `docs/APPLICATION_SPEC.md`
- `docs/IMPLEMENTATION_ROADMAP.md`
- `docs/IMPLEMENTATION_STATUS.md`, if available
- `docs/design/risk_explorer.png`
- `docs/design/model_lab.png`
- `README.md`
- Existing project configuration files
- Relevant research notebooks and reports

The application specification defines functional requirements and acceptance criteria.

The roadmap defines implementation order.

The status document records actual implementation progress and verification evidence.

Design references define visual direction, not actual ML metrics, features or geographical coordinates.

The existing repository is the source of truth for implemented functionality.

If documentation contradicts verified research results, preserve the research and document the discrepancy before making changes.

---

# 3. Global Implementation Rules

These rules apply to every implementation stage.

## 3.1. Repository-first approach

Before starting implementation:

- Inspect the actual repository state.
- Inspect Git history and working tree.
- Determine whether prerequisites are satisfied.
- Identify existing implementations.
- Determine whether the current task is already partially or fully completed.
- Reuse existing code where appropriate.
- Avoid duplicate implementations.
- Adjust the proposed file structure to the actual repository.

Do not blindly create new directories, classes or modules.

## 3.2. Scope control

Implement only the current assigned stage.

Do not automatically proceed to subsequent stages.

Do not introduce unrelated features or technologies.

Do not perform unnecessary architectural refactoring.

Changes outside the current stage require justification.

## 3.3. Research preservation

Do not modify without explicit approval:

- Official target definition.
- Historical cohort.
- Temporal split strategy.
- Feature definitions.
- Feature availability rules.
- Official model hyperparameters.
- Frozen calibration parameters.
- Official model artifact.
- Official evaluation metrics.
- Original research results.

Preserve Toronto V1 and Ottawa V2 research notebooks.

Do not silently regenerate official research artifacts.

Keep newly generated experiment artifacts separate.

## 3.4. No fabricated functionality

Do not introduce:

- Fabricated ML metrics.
- Random predictions presented as official results.
- Artificial geographical coordinates.
- Fake training progress.
- Non-functional buttons presented as implemented features.
- Placeholder API responses presented as real calculations.

Unavailable functionality must be disabled, hidden or clearly identified as not implemented.

Synthetic fixtures may be used for automated testing only, with explicit separation from real research data.

## 3.5. Dependency policy

Use the approved technology stack.

Preserve the verified ML dependency versions wherever possible.

Application dependencies must be pinned and documented separately.

Do not upgrade existing ML dependencies without compatibility verification and explicit justification.

Do not introduce PostgreSQL, Redis, Celery, Docker, Kubernetes or cloud infrastructure as mandatory application dependencies.

## 3.6. Testing policy

Every implementation stage must include relevant tests.

Critical ML operations must be verified against existing research outputs.

A stage is not complete solely because the code compiles or the frontend renders.

Do not weaken assertions to make tests pass.

Do not claim verification on platforms or environments that were not actually tested.

## 3.7. Completion reporting

After implementation:

- Run relevant tests.
- Report actual results.
- List created and modified files.
- Explain important technical decisions.
- Identify completed acceptance criteria.
- Identify partially completed or blocked acceptance criteria.
- Document remaining limitations.
- Update `docs/IMPLEMENTATION_STATUS.md`.
- Explicitly state whether the assigned stage is complete.

Do not mark incomplete work as completed.

## 3.8. Git policy

Create logical commits only after meaningful implementation stages.

Inspect staged changes before committing.

Do not commit:

- Credentials.
- Virtual environments.
- Temporary files.
- Dependency caches.
- Node modules.
- Local user experiments.
- Data with unconfirmed redistribution rights.

Do not rewrite existing Git history.

Do not force-push.

A proposed commit message does not authorize an automatic commit or push unless explicitly requested.

---

# 4. Stage 01 — Repository Audit & Application Foundation

**Stage ID:** APP-01

**Dependencies:** Completed research phase.

## Objective

Prepare a clean engineering foundation without changing the existing ML research.

## Tasks

- Inspect the current repository and existing modules.
- Review all application documentation and design references.
- Verify the official model artifact and frozen configuration.
- Inspect current data availability.
- Review existing dependency management.
- Inspect `.gitignore` and `.gitattributes`.
- Determine the appropriate application directory structure.
- Identify existing reusable ML components.
- Establish application configuration conventions.
- Establish official artifact protection rules.
- Define runtime and user experiment directories.
- Create `docs/IMPLEMENTATION_STATUS.md`.
- Record the initial state of all 24 acceptance criteria.
- Document unresolved dependencies and blockers.

## Expected Deliverables

- Repository audit.
- Confirmed application directory structure.
- Implementation status tracker.
- Dependency strategy.
- Research preservation strategy.
- Updated ignore rules, if necessary.
- Initial application configuration, if necessary.

## Out of Scope

- Implementing the complete ML Core.
- Building REST API endpoints.
- Building frontend pages.
- Creating the interactive map.
- Training new models.

## Verification

- Existing research files remain intact.
- Official artifact fingerprints remain unchanged.
- Documentation and design references are accessible.
- Runtime files are separated from official artifacts.
- Existing functionality is not broken.

## Acceptance Criteria

- AC-01 — initial research integrity verification.
- AC-24 — initial repository integrity verification.

These criteria remain partially verified until final application acceptance.

## Suggested Commit

`chore: establish application foundation and implementation tracking`

---

# 5. Stage 02 — Reusable ML Core

**Stage ID:** APP-02

**Dependencies:** APP-01.

## Objective

Extract the existing research logic into reusable, independently testable Python modules.

## Reference Notebooks

- 18 — Dataset construction.
- 19–21 — Model development and temporal optimization.
- 22 — Extended feature engineering.
- 23 — Final model selection.
- 24 — Calibration.
- 25 — Independent dataset construction.
- 26 — Evaluation.
- 27 — Model interpretation.
- 29 — Model serialization and inference.
- 30 — Environment verification.

## Tasks

Implement or reuse components for:

- Dataset loading.
- Feature contract validation.
- Temporal split validation.
- Official model artifact loading.
- Frozen preprocessing.
- Raw logit calculation.
- Raw probability calculation.
- Sigmoid calibration.
- Daily batch inference.
- Deterministic ranking.
- Relative risk percentile.
- TOP-K selection.
- Historical Risk baseline.
- Evaluation metrics.
- Logistic Regression contribution decomposition.
- Official model retraining.
- Reusable training components for previously investigated model families.

Separate the ML Core from frontend and backend frameworks.

## Expected Deliverables

Reusable modules in the existing or extended `src/` structure.

Possible module areas:

- data
- features
- modeling
- inference
- evaluation
- interpretation

Actual paths must be determined after repository inspection.

## Mandatory Verification

Compare ML Core predictions with saved reference predictions for:

- Development 2018: 242,424 observations.
- Independent test 2019: 242,424 observations.
- Stress test 2020: 243,090 observations.

Total: 727,938 observations.

Verify:

- Raw logits.
- Raw probabilities.
- Calibrated probabilities.
- Deterministic daily ranking.
- TOP-K selection.
- Historical baseline scores.
- Feature contribution reconstruction.

Use the original numerical tolerances:

- rtol = 1e-9
- atol = 1e-10

Do not increase tolerances merely to hide discrepancies.

## Out of Scope

- New model research.
- New hyperparameter optimization.
- REST API.
- Frontend.
- Geographic visualization.

## Acceptance Criteria

- AC-01 — Research Integrity.
- AC-02 — Prediction Equivalence.
- AC-03 — Temporal Integrity.
- Relevant ML portions of AC-07, AC-09, AC-10 and AC-22.

## Suggested Commit

`feat: extract and verify reusable Ottawa ML core`

---

# 6. Stage 03 — Data Bootstrap & Geographic Data

**Stage ID:** APP-03

**Dependencies:** APP-01, APP-02.

## Objective

Ensure that the application can obtain, validate and prepare its required data without manual modification of source code.

## Tasks

- Inspect data manifests and source registries.
- Identify datasets available after clean cloning.
- Identify datasets excluded from Git.
- Verify licensing and redistribution restrictions.
- Implement supported data acquisition.
- Validate expected schemas.
- Verify SHA-256 fingerprints.
- Implement reusable raw-to-processed dataset preparation.
- Preserve the original feature engineering rules.
- Verify prepared datasets against reference snapshots.
- Document unavailable or changed upstream snapshots.
- Implement data readiness checks.

## Geographic Data

- Inspect the official intersection registry.
- Verify coordinate reference systems.
- Obtain official WGS84 geometry where necessary.
- Match geometry to the existing historical cohort.
- Preserve string identifiers and leading zeros.
- Verify 666 unique matched intersections.
- Validate geographic coordinate ranges.
- Create an application-ready GeoJSON representation.
- Retain source attribution.

Geographic coordinates are visualization metadata, not new ML features.

Do not perform unnecessary GIS analysis.

## Basemap Selection

Select a MapLibre-compatible basemap based on:

- Licence conditions.
- Attribution requirements.
- Availability.
- Appropriate usage limits.
- Compatibility with the approved visual design.
- No mandatory paid subscription.
- No committed secrets or private API keys.

Do not implement prohibited bulk tile downloading.

## Verification

- All expected dataset schemas are validated.
- Snapshot mismatches are detected.
- Missing datasets are reported clearly.
- Prepared features match the original feature contract.
- Exactly 666 real cohort intersections are available.
- Coordinates are valid WGS84 coordinates.
- Data provenance and attribution are preserved.

If original snapshots are unavailable, document a blocker rather than silently substituting different data.

## Acceptance Criteria

- AC-03 — Temporal Integrity.
- AC-04 — Data Bootstrap.
- AC-05 — Geographic Data.
- Relevant portions of AC-19 and AC-22.

## Suggested Commit

`feat: implement data bootstrap and verified intersection geography`

---

# 7. Stage 04 — Backend & REST API

**Stage ID:** APP-04

**Dependencies:** APP-02, APP-03.

## Objective

Expose the verified ML Core and research data through a functional local backend.

## Technology

- FastAPI.
- Pydantic.
- Uvicorn.

## Tasks

Implement:

- Application startup.
- Health and readiness endpoints.
- Official model loading.
- Available historical dates.
- Intersection registry.
- Daily inference.
- Historical baseline ranking.
- TOP-K operations.
- Intersection details.
- Historical risk series.
- Model metadata.
- Feature registry.
- Model coefficients.
- Model contribution explanations.
- Official evaluation metrics.
- Calibration diagnostics.
- Performance curves.
- TOP-K evaluation reports.
- Error analysis reports.
- CSV export.
- Structured API errors.

Use `/api/v1` for versioned application endpoints.

Define and document typed API contracts.

## Runtime Behaviour

- Load the official model once where appropriate.
- Reuse validated datasets.
- Cache daily predictions when beneficial.
- Include dataset and model identity in cache keys.
- Do not use future observations during inference.
- Do not fit the model during prediction requests.
- Bind to localhost by default.
- Load only trusted model artifacts.
- Validate all dates, identifiers and parameters.

Training job management is implemented during APP-08.

## Verification

- API returns real model predictions.
- Daily prediction contains exactly 666 intersections.
- API ranking matches ML Core ranking.
- Invalid dates and identifiers are rejected.
- Missing data produces structured errors.
- Model and evaluation responses agree with existing reports.
- CSV exports preserve identifier strings.
- Pytest API tests pass.

## Acceptance Criteria

Relevant backend portions of:

- AC-06 through AC-13.
- AC-17.
- AC-19.
- AC-22.

Visual acceptance remains pending.

## Suggested Commit

`feat: expose Ottawa predictions and research analytics through local API`

---

# Milestone I — Functional ML Backend

After APP-04:

- Existing research is preserved.
- ML Core is reusable and tested.
- Required datasets can be validated and prepared where source snapshots are available.
- Geographic coordinates are verified.
- A functional local API exposes predictions and research analytics.

Do not proceed without documenting unresolved data or prediction-equivalence blockers.

---

# 8. Stage 05 — Frontend Foundation & Design System

**Stage ID:** APP-05

**Dependencies:** APP-01, APP-04 API contracts.

## Objective

Implement the shared frontend foundation and approved visual system.

## Technology

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- shadcn/ui.
- Lucide Icons.

## Design References

- `docs/design/risk_explorer.png`
- `docs/design/model_lab.png`

## Tasks

- Initialize or reuse the frontend project.
- Configure TypeScript.
- Configure frontend dependencies.
- Define shared design tokens.
- Implement typography and spacing.
- Implement the global header.
- Implement the project logo.
- Implement Risk Explorer navigation.
- Implement Model Lab navigation.
- Implement shared form controls.
- Implement shared table components.
- Implement tooltips.
- Implement accordions and drawers.
- Implement loading indicators.
- Implement error and empty states.
- Implement typed API client.
- Implement application readiness state.
- Implement shared formatting utilities.

## Visual Requirements

- Warm neutral background.
- Terracotta accent.
- Compact information density.
- Thin separators.
- Restrained corner radii.
- No excessive gradients.
- No generic purple dashboard theme.
- No unnecessary decorative cards.
- English interface.

## Verification

- Frontend build succeeds.
- TypeScript checks pass.
- Shared navigation works.
- Actual backend readiness state is displayed.
- Desktop layouts are usable.
- Unimplemented functions are clearly marked or hidden.
- No fabricated research values are presented.

## Acceptance Criteria

Initial frontend portions of:

- AC-18 — Visual Acceptance.
- AC-19 — Error States.
- AC-22 — Automated Tests.

## Suggested Commit

`feat: establish React frontend and approved application design system`

---

# 9. Stage 06 — Risk Explorer

**Stage ID:** APP-06

**Dependencies:** APP-03, APP-04, APP-05.

## Objective

Implement the complete map-based historical risk exploration workflow.

## Layout

Follow the approved Risk Explorer reference:

- Global header.
- Horizontal prediction toolbar.
- Left intersection ranking panel.
- Large interactive map.
- Floating intersection details panel.
- Bottom status and actions bar.

## Tasks

### Prediction Toolbar

- Evaluation period selection.
- Historical target date selection.
- Previous and next date navigation.
- Ranking method selection.
- TOP-K selection.
- Run Prediction.
- Pending Changes state.

### Map

- MapLibre integration.
- Real Ottawa basemap.
- Verified GeoJSON.
- All 666 cohort intersections.
- Relative risk coloring.
- TOP-K highlighting.
- Selected intersection highlighting.
- Hover tooltip.
- Zoom controls.
- Reset and fit controls.
- Map attribution.
- All intersections / TOP-K view.
- Basemap unavailable state.

### Ranking Panel

- Actual daily ranking.
- Intersection names and IDs.
- Calibrated probabilities or historical counts.
- Search.
- TOP-K / all intersections.
- Selection synchronization with map.

### Intersection Details

- Model probability or baseline score.
- Daily rank.
- Relative risk percentile.
- Priority status.
- Historical collision counts.
- Traffic characteristics.
- Lagged weather.
- Historical risk series.
- Model contributions.
- Missing data indicators.

### Historical Outcomes

- Default disabled.
- Actual observed positive intersections.
- Captured positives.
- Missed positives.
- Daily precision.
- Daily recall.
- Separate visual symbols for observed outcomes.

### Export

- Current TOP-K.
- All intersections.
- Selected intersection.
- Explicit optional inclusion of observed outcomes.

## Behaviour Requirements

Changing TOP-K must not trigger retraining or unnecessary inference.

Changing the selected intersection must not trigger model fitting.

Changing the map viewport must not modify predictions.

Observed outcomes must not modify scores or ranking.

All visible components must use the same applied prediction.

Requested settings and applied settings must remain distinct.

Old asynchronous responses must not overwrite newer applied predictions.

## Verification

- Real daily prediction workflow works.
- Map contains 666 verified intersections.
- TOP-K values 5, 10, 20, 50 and 100 work.
- Ranking and map selection stay synchronized.
- Historical baseline displays counts rather than probabilities.
- Intersection details agree with backend data.
- Outcomes agree with stored targets.
- Exports agree with the applied result.
- Navigation preserves the user's state.
- No unnecessary full map recreation.

## Acceptance Criteria

- AC-06 — Risk Explorer.
- AC-07 — TOP-K.
- AC-08 — Ranking Synchronization.
- AC-09 — Historical Baseline.
- AC-10 — Intersection Details.
- AC-11 — Observed Outcomes.
- AC-17 — relevant export requirements.
- AC-18, AC-19 and AC-22 — relevant page requirements.

## Suggested Commit

`feat: implement interactive Ottawa risk explorer`

---

# 10. Stage 07 — Model Lab Analytics

**Stage ID:** APP-07

**Dependencies:** APP-04, APP-05.

## Objective

Expose the completed ML research through a professional analytical interface.

## Technology

- Plotly.js.
- react-plotly.js.
- Shared application design system.

## Tasks

### Overview

- Official model metadata.
- Frozen model status.
- Evaluation period selection.
- KPI strip.
- Precision–Recall curve.
- Calibration curve.
- Model coefficients.
- Development model comparison.
- Experiment history preview.

### Features

- Original feature registry.
- Feature groups.
- Preprocessing information.
- Temporal availability rules.
- Missing value information.
- Transformed coefficients.
- Odds ratios.
- Feature group contributions.

### Calibration

- Raw and calibrated probability comparisons.
- Reliability curves.
- Brier Score.
- Log Loss.
- Actual prevalence.
- Mean predicted probability.
- Expected-to-Observed Ratio.
- Temporal calibration drift.

### Validation

- Temporal evaluation protocol.
- Expanding-window validation.
- Precision–Recall and ROC curves.
- TOP-K metrics.
- Historical baseline comparison.
- Theoretical random selection expectation.
- Temporal generalization.
- Error analysis.
- Selection concentration.
- Research limitations.

## Scientific Integrity

- Use Average Precision terminology correctly.
- Do not invent independent evaluations for untested model families.
- Distinguish development, test and stress periods.
- Distinguish ranking metrics from calibration metrics.
- Preserve macro and micro recall definitions.
- Do not interpret coefficients as causal effects.
- Clearly label TOP-20-only error analysis reports.

## Verification

- All displayed metrics match source reports.
- Evaluation period changes update corresponding results.
- Graphs use actual prediction or report data.
- Missing metrics are displayed honestly.
- Official research records remain read-only.
- Visual layout follows the approved Model Lab reference.

## Acceptance Criteria

- AC-12 — Model Lab Metrics.
- AC-13 — Error Analysis.
- Relevant portions of AC-18, AC-19 and AC-22.

## Suggested Commit

`feat: implement model lab research analytics and diagnostics`

---

# 11. Stage 08 — Model Lab Training & Experiments

**Stage ID:** APP-08

**Dependencies:** APP-02, APP-04, APP-05, APP-07.

## Objective

Allow users to reproduce official training and conduct controlled local ML experiments.

## Tasks

### Official Model Reproduction

- Read frozen configuration.
- Validate training data.
- Fit preprocessing and Logistic Regression on 2017 data.
- Restore frozen calibration parameters.
- Verify reference predictions.
- Save reproduction results separately.

### Custom Experiments

Support:

- Logistic Regression.
- Decision Tree.
- Random Forest.
- Histogram Gradient Boosting.

Implement:

- Model-specific hyperparameter forms.
- Parameter validation.
- Feature group selection.
- Nonlinear feature dependencies.
- Optional temporal cross-validation.
- Development validation.
- Metric calculation.
- Comparison against the official development results.
- Experiment configuration export.

Do not use 2019 or 2020 for custom model selection or interactive tuning.

### Local Training Jobs

- Separate subprocess execution.
- One active training job.
- Training lifecycle management.
- Real stage reporting.
- Elapsed time.
- Status polling.
- Cancellation.
- Error reporting.
- Recovery of interrupted job state.

Use bounded resource settings.

Do not introduce Redis or Celery.

### Experiment Storage

Persist:

- Unique experiment ID.
- Model type.
- Hyperparameters.
- Feature contract.
- Training and validation periods.
- Dataset fingerprint.
- Random seed.
- Environment metadata.
- Metrics.
- Training duration.
- Creation timestamp.
- Final status.

Store user artifacts separately from official artifacts.

Implement safe experiment deletion with confirmation.

## Verification

- Official reproduction actually performs training.
- Each supported custom model can be trained.
- Invalid hyperparameters are rejected.
- Invalid feature combinations are rejected.
- Training can be cancelled.
- Concurrent training is prevented.
- Risk Explorer remains usable during training.
- Experiments persist after restart.
- Official model artifact and research reports remain unchanged.

## Acceptance Criteria

- AC-14 — Official Model Reproduction.
- AC-15 — Custom Experiments.
- AC-16 — Training Job Management.
- Relevant portions of AC-03, AC-17, AC-19 and AC-22.

## Suggested Commit

`feat: add reproducible training and isolated local ML experiments`

---

# Milestone II — Functional Application

After APP-08:

- Risk Explorer works with the official model.
- The historical baseline works.
- Real intersection data appears on the map.
- Model Lab displays actual research results.
- Official training can be reproduced.
- Custom experiments can be executed.
- User experiments cannot overwrite official research.
- The two pages form a coherent application.

---

# 12. Stage 09 — Quick Launch & Integration

**Stage ID:** APP-09

**Dependencies:** APP-03 through APP-08.

## Objective

Provide an easy local launch workflow suitable for a GitHub portfolio project.

## Tasks

Implement cross-platform bootstrap and application launch scripts.

The target command interface is:

`python scripts/bootstrap.py`

`python scripts/run_app.py`

Adapt filenames only if justified by existing project structure.

### Bootstrap

- Check Python version.
- Check Node.js compatibility.
- Prepare the virtual environment.
- Install pinned ML and application dependencies.
- Install frontend dependencies using the lockfile.
- Validate data availability.
- Prepare missing datasets where permitted.
- Verify the official model artifact.
- Build the frontend.
- Report missing prerequisites clearly.

### Application Launch

- Start the local backend.
- Serve the compiled frontend.
- Avoid requiring two terminals.
- Display the actual local application URL.
- Handle occupied ports.
- Provide useful startup errors.
- Support clean shutdown.

### Full Research Reproduction

Provide a separate documented command or workflow for:

- Raw data acquisition.
- Dataset construction.
- Feature engineering.
- Official model training.
- Calibration fitting.
- Evaluation.

Do not overwrite official reference artifacts.

If an upstream snapshot is unavailable, preserve and document the blocker.

## Verification

- Bootstrap is repeatable.
- Existing valid datasets are not unnecessarily downloaded again.
- Frontend builds successfully.
- Application starts using the documented command.
- No manual source code editing is required.
- Ordinary demo usage does not require notebook execution.
- Startup and shutdown work correctly.

## Acceptance Criteria

- AC-20 — Clean Clone Launch.
- Relevant portions of AC-04, AC-19, AC-21 and AC-23.

Platform-specific criteria remain pending until independently verified.

## Suggested Commit

`feat: provide repeatable local bootstrap and application launcher`

---

# 13. Stage 10 — Testing & Cross-Platform Verification

**Stage ID:** APP-10

**Dependencies:** APP-09.

## Objective

Verify the entire application as an integrated product.

## Testing Layers

### Pytest

- Data validation.
- Feature engineering consistency.
- Prediction equivalence.
- Temporal integrity.
- Model calibration.
- Ranking.
- TOP-K.
- Evaluation metrics.
- Model interpretation.
- API contracts.
- Experiment isolation.
- Training lifecycle.
- File access restrictions.

### Vitest

- Requested versus applied prediction state.
- Date navigation.
- TOP-K behaviour.
- Map and list synchronization logic.
- Metric formatting.
- Component interactions.
- Error states.
- Training status transitions.

### Playwright

- Application startup.
- Global navigation.
- Historical date selection.
- Daily prediction.
- Map interaction.
- Intersection selection.
- TOP-K selection.
- Historical baseline.
- Observed outcomes.
- CSV export.
- Model Lab navigation.
- Experiment execution.
- Missing data states.

## Visual Verification

Test at:

- 1280 × 720.
- 1440 × 900.
- 1920 × 1080.

Compare actual screenshots with approved design references.

Verify typography, spacing, layout, contrast, overflow and component behaviour.

## Platform Verification

Perform actual tests on:

- Windows.
- macOS, including Apple Silicon.

Record:

- OS.
- CPU architecture.
- Python version.
- Node.js version.
- ML library versions.
- Test commands.
- Actual results.

Do not claim macOS compatibility based solely on Windows execution.

## Performance Verification

Measure:

- Warm startup.
- Daily inference.
- TOP-K updates.
- Intersection details.
- Map interaction.
- Training responsiveness.

Compare measured results with targets in the application specification.

## Acceptance Criteria

- AC-18 — Visual Acceptance.
- AC-19 — Error States.
- AC-20 — Clean Clone Launch.
- AC-21 — Cross-platform Verification.
- AC-22 — Automated Tests.
- Final verification of AC-01 through AC-17.

## Suggested Commit

`test: verify end-to-end application workflows and ML integrity`

---

# Milestone III — Release Candidate

After APP-10:

- Application functionality has been implemented.
- Critical workflows have been tested.
- Available platform verification has been documented.
- Acceptance criteria have verification evidence.
- Remaining blockers are explicitly identified.

The project must not be declared fully complete while mandatory acceptance criteria remain blocked.

---

# 14. Stage 11 — Final Portfolio Release

**Stage ID:** APP-11

**Dependencies:** APP-10.

## Objective

Prepare the finished application for professional presentation on GitHub.

## Tasks

### README

Rewrite the README to reflect the actual completed application.

Include:

- Project overview.
- Application screenshots.
- Quick Start.
- System prerequisites.
- Data preparation.
- Risk Explorer demonstration.
- Model Lab demonstration.
- Official training reproduction.
- Custom experiments.
- Architecture.
- Actual ML results.
- Testing instructions.
- Reproducibility status.
- Data sources.
- Licensing.
- Research limitations.

Do not document unimplemented commands.

### Additional Documentation

Prepare:

- Architecture overview.
- Ethics and privacy documentation.
- Productionization backlog.
- Data usage and attribution notes.
- Acceptance verification report.
- Two or three evidence-based resume bullets.

### Repository Review

- Check Git status.
- Inspect committed file sizes.
- Review notebook outputs.
- Review secrets.
- Verify data redistribution conditions.
- Verify dependency files.
- Verify artifact integrity.
- Verify documentation links.
- Preserve research history.

### Portfolio Materials

Create actual application screenshots.

Prepare a concise demonstration scenario.

Optional: record a short application demo.

Only use screenshots of the working application in final portfolio materials.

## Final Acceptance

Review all acceptance criteria from AC-01 to AC-24.

Each criterion must be assigned one status:

- Passed.
- Partial.
- Blocked.
- Not verified.

Every Passed criterion requires evidence.

Only declare full Application V1 completion when all mandatory criteria are passed.

## Suggested Commit

`docs: finalize Ottawa V2 application and portfolio documentation`

---

# 15. Acceptance Criteria Traceability

| Criterion | Primary Stage |
|---|---|
| AC-01 — Research Integrity | APP-02, APP-10 |
| AC-02 — Prediction Equivalence | APP-02 |
| AC-03 — Temporal Integrity | APP-02, APP-03, APP-08 |
| AC-04 — Data Bootstrap | APP-03, APP-09 |
| AC-05 — Geographic Data | APP-03 |
| AC-06 — Risk Explorer | APP-06 |
| AC-07 — TOP-K | APP-02, APP-06 |
| AC-08 — Ranking Synchronization | APP-06 |
| AC-09 — Historical Baseline | APP-02, APP-06 |
| AC-10 — Intersection Details | APP-02, APP-06 |
| AC-11 — Observed Outcomes | APP-06 |
| AC-12 — Model Lab Metrics | APP-07 |
| AC-13 — Error Analysis | APP-07 |
| AC-14 — Official Model Reproduction | APP-08 |
| AC-15 — Custom Experiments | APP-08 |
| AC-16 — Training Job Management | APP-08 |
| AC-17 — Export | APP-04, APP-06, APP-08 |
| AC-18 — Visual Acceptance | APP-05 through APP-10 |
| AC-19 — Error States | APP-04 through APP-10 |
| AC-20 — Clean Clone Launch | APP-09, APP-10 |
| AC-21 — Cross-platform Verification | APP-10 |
| AC-22 — Automated Tests | APP-02 through APP-10 |
| AC-23 — Documentation | APP-11 |
| AC-24 — Repository Integrity | APP-01, APP-11 |

A criterion may be implemented across several stages.

Its final status is determined by actual verification, not by the completion of a related implementation stage alone.

---

# 16. Implementation Status Tracking

Maintain `docs/IMPLEMENTATION_STATUS.md` throughout development.

For each stage record:

- Stage ID.
- Stage title.
- Status.
- Dependencies.
- Implemented functionality.
- Created and modified files.
- Tests executed.
- Test results.
- Acceptance criteria affected.
- Remaining issues.
- Git commit hash, if committed.

Supported stage statuses:

- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED
- VERIFIED
- BLOCKED

IMPLEMENTED does not automatically mean VERIFIED.

Update the status document after every assigned implementation task.

---

# 17. Final Definition of Done

The application is considered portfolio-ready only when:

- The original ML research is preserved.
- The official model reproduces verified predictions.
- The real interactive map works.
- Risk Explorer uses actual historical data.
- Model Lab displays actual research results.
- Official training can be reproduced.
- Custom experiments work and remain isolated.
- The application has a verified local launch workflow.
- Relevant automated tests pass.
- Required platform checks are completed.
- Data licensing requirements are respected.
- Documentation matches actual functionality.
- All mandatory acceptance criteria are verified.

The goal is not merely to create a visually attractive dashboard.

The goal is to deliver a complete, reproducible, scientifically honest ML application built on the existing Ottawa V2 research.