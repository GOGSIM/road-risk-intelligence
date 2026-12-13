<a id="road-accident-risk-intelligence"></a>
<div align="center">

<img src="docs/portfolio/brand/intersection-mark.svg" alt="Road Accident Risk Intelligence intersection mark" width="88" height="88">
<h1>Road Accident Risk Intelligence</h1>
<p><strong>От исторических данных о ДТП к интерактивному ML-приложению</strong></p>
<p>Ottawa V2 · Риск на следующий день · Валидация по времени · Локальное приложение</p>

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python" height="28">
  <img src="https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&amp;logo=scikitlearn&amp;logoColor=white" alt="scikit-learn" height="28">
  <img src="https://img.shields.io/badge/pandas-150458?style=for-the-badge&amp;logo=pandas&amp;logoColor=white" alt="pandas" height="28">
  <img src="https://img.shields.io/badge/NumPy-4D77CF?style=for-the-badge&amp;logo=numpy&amp;logoColor=white" alt="NumPy" height="28">
</p>
<p>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white" alt="FastAPI" height="28">
  <img src="https://img.shields.io/badge/React-087EA4?style=for-the-badge&amp;logo=react&amp;logoColor=white" alt="React" height="28">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&amp;logo=typescript&amp;logoColor=white" alt="TypeScript" height="28">
</p>
<p>
  <img src="https://img.shields.io/badge/MapLibre-396CB2?style=for-the-badge&amp;logo=maplibre&amp;logoColor=white" alt="MapLibre" height="28">
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&amp;logo=plotly&amp;logoColor=white" alt="Plotly" height="28">
  <img src="https://img.shields.io/badge/Tailwind_CSS-0F766E?style=for-the-badge&amp;logo=tailwindcss&amp;logoColor=white" alt="Tailwind CSS" height="28">
</p>

<p>
  <a href="README.md">English</a> · <strong>Русский</strong> · <a href="README-ml.md"><strong>Подробный ML-разбор →</strong></a>
</p>
<p>
  <a href="#quick-start"><strong>Быстрый запуск</strong></a> · <a href="#screenshots">Смотреть приложение</a> · <a href="README-ml.md">Изучить исследование</a>
</p>
</div>

---

[О проекте](#overview) · [Скриншоты](#screenshots) · **[Быстрый запуск](#quick-start)** · [Путь проекта](#journey) · [Возможности](#features) · [Результаты](#results) · [Структура](#structure) · [Архитектура](#architecture) · [Воспроизводимость](#reproducibility) · [Применение](#applications) · [Статус](#status) · [Документация](#documentation)

<a id="overview"></a>
## О проекте

| 666 перекрёстков | 20 → 37 признаков | 727,938 эталонных наблюдений | Один локальный origin |
| --- | --- | --- | --- |
| Фиксированная когорта Оттавы | Признаки до → после преобразования | Отдельная проверка загруженной и переобученной моделей | Собранный React UI + FastAPI API |

**Исследовательский вопрос:** какие перекрёстки аналитику следует проверить в первую очередь при ограниченном ресурсе и оценке риска зарегистрированного ДТП на следующий день?

Проект объединяет классификацию редких событий, детерминированное ранжирование и калибровку вероятностей с реальным приложением. Он предназначен для исторического анализа и проверки аналитиком, а не для сервиса реального времени прогнозирования ДТП или доказательства предотвращённых аварий.

<a id="screenshots"></a>
## Работающее приложение

Реальные экраны работающего приложения с проверенными историческими данными и отчётами.

### Risk Explorer · Оттава на карте

[![Живая карта Оттавы с реальными историческими прогнозами 2019, рейтингом перекрёстков и контурами TOP-20](docs/portfolio/screenshots/risk-explorer-map.png)](docs/portfolio/screenshots/risk-explorer-map.png)

*Исторический прогноз на 2019-01-02 · Когорта из 666 перекрёстков · Calibrated LR · TOP-20. Цвет показывает относительный ранг, а не абсолютную безопасность.*

Картографические источники: [OpenFreeMap](https://openfreemap.org/) · [OpenMapTiles](https://www.openmaptiles.org/) · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · City of Ottawa. Attribution сохранена и на каждом скриншоте карты.

<table>
<tr>
<td width="50%" align="center">
<strong>Карточка перекрёстка и история риска</strong><br><br>
<a href="docs/portfolio/screenshots/risk-explorer-details.png"><img src="docs/portfolio/screenshots/risk-explorer-details.png" alt="Реальная карточка перекрёстка, история вероятностей за 30 дней и выбранная точка карты" width="100%"></a>
<p><sub>2020-02-29 · Применённая вероятность, ранг и фактическая история за 30 дней.</sub></p>
</td>
<td width="50%" align="center">
<strong>Model Lab и диагностика исследования</strong><br><br>
<a href="docs/portfolio/screenshots/model-lab-overview.png"><img src="docs/portfolio/screenshots/model-lab-overview.png" alt="Реальные KPI 2019, precision-recall, calibration, коэффициенты и сравнение моделей" width="100%"></a>
<p><sub>2019 Independent Test · Реальные метрики и кривые из проверенных источников.</sub></p>
</td>
</tr>
</table>

*Нажмите на скриншот, чтобы рассмотреть его в полном разрешении.*

<details>
<summary><strong>Ещё четыре экрана: наблюдаемые исходы, эксперименты, калибровка и признаки</strong></summary>

#### Наблюдаемые исходы · только после явного включения

![Фактические положительные исходы поверх живой карты, найденные и пропущенные наблюдения, precision и recall за день](docs/portfolio/screenshots/risk-explorer-outcomes.png)

*2020-02-29 · Семь положительных наблюдений «перекрёсток-день»; два выявлены и пять пропущены при TOP-20. Исходы выключены до явного включения.*

#### Эксперименты · реальные настройки без постановочного результата обучения

![Реальные формы воспроизведения официальной модели и настройки пользовательского эксперимента](docs/portfolio/screenshots/model-lab-experiments.png)

*Воспроизведение зафиксированной модели и настраиваемое обучение используют существующий локальный менеджер заданий. Для этих кадров обучение не запускалось.*

#### Калибровка · видимый дрейф

![Calibration с реальными reliability и temporal overprediction за 2020](docs/portfolio/screenshots/model-lab-calibration.png)

*2020 Stress Test · Predicted/observed positives = 1.815; интерфейс показывает это ограничение.*

#### Признаки · все коэффициенты модели

![Features со всеми 37 signed transformed coefficients модели](docs/portfolio/screenshots/model-lab-features.png)

*Все 37 transformed coefficients. Знаковые коэффициенты — диагностика, а не мера причинного влияния.*

</details>

Семь реальных экранов приложения: без макетов, вымышленных заданий и метрик. Кадры карты содержат современную геометрию и исторические производные прогнозы; attribution сохранена. Исходные файлы, детализированные выгрузки прогнозов и пользовательские результаты не включены. Права на публикацию содержимого остаются предметом проверки. [Происхождение изображений](docs/portfolio/README.md) · [Права на данные](docs/DATA_USAGE_AND_RIGHTS.md).

<a id="quick-start"></a>
## Быстрый запуск

**Проверенное окружение:** Windows AMD64, 64-bit **CPython 3.11.7**, **Node.js 26.13.0**, **npm 11.20.0**. Сначала установите необходимые инструменты. Ручная активация окружения и выполнение ноутбуков не нужны.

```bash
git clone https://github.com/GOGSIM/road-risk-intelligence.git
cd road-risk-intelligence
python scripts/bootstrap.py
python scripts/run_app.py
```

Откройте **http://127.0.0.1:8000**. FastAPI обслуживает production frontend и API на одном origin; отдельный терминал Vite не требуется. Обычный запуск никогда не обучает модель.

| Режим подготовки | Команда | Фактическое поведение |
| --- | --- | --- |
| Только окружение/UI | `python scripts/bootstrap.py --skip-data` | Без получения и реконструкции наборов данных; доступная агрегированная аналитика работает при частичной готовности |
| Проверенные локальные оригиналы | `python scripts/bootstrap.py --local-data "C:\path to\verified research checkout"` | Локальный импорт с точным совпадением хешей и реконструкция; это не новая сетевая загрузка |
| Полная локальная подготовка | `python scripts/bootstrap.py` | Установка зависимостей, сборка и получение отсутствующих разрешённых данных через существующий процесс подготовки |

**Данные не включены в репозиторий.** После клонирования отсутствуют исходные/обработанные снимки данных, география, детализированные эталоны и пользовательские результаты. Нужны точные исторические снимки и доступные источники; изменённые файлы отклоняются. Bootstrap по умолчанию не гарантирует, что каждый исходный снимок по-прежнему доступен. Официальная модель не переобучается скрытно.

```bash
python scripts/run_app.py --no-browser --port 8018
python scripts/run_app.py --stop --port 8018
```

Ctrl+C корректно останавливает принадлежащее launcher приложение. Занятый порт сопровождается ошибкой; занимающий его процесс не завершается. [Полная инструкция, exit codes и troubleshooting](docs/QUICK_START.md).

[↑ К началу](#road-accident-risk-intelligence)

<a id="journey"></a>
## От исторических данных к работающей ML-системе

Документированная история начинается с **Ottawa V2**:

1. **Единица решения.** Фиксированная когорта из 666 перекрёстков и бинарная целевая переменная: зарегистрированное ДТП на следующий день.
2. **Проверяемые данные.** Регистрация 16 исходных снимков, схем и SHA-256; реконструкция пяти обработанных наборов без скрытой подмены изменённых оригиналов.
3. **Признаки на момент прогноза.** История ДТП, исторические измерения трафика, календарь целевой даты и погода с задержкой; 20 итоговых признаков с явными правилами доступности и пропусков.
4. **Валидация по времени.** Фолды с расширяющимся окном внутри 2017, разработка и выбор модели в 2018, независимая оценка в 2019 и стресс-проверка в 2020.
5. **Фиксация и проверка модели.** Выбор интерпретируемой LR, калибровка исходного логита на 2018, фиксация артефакта/конфигурации и проверка точного совпадения прогнозов/рангов.
6. **Переиспользуемые вычисления.** Перенос вычислений из ноутбуков в независимое от веб-фреймворка ML Core с типизированными API-контрактами и проверкой загружаемых ресурсов.
7. **Рабочий сценарий аналитика.** Risk Explorer, Model Lab, явное включение наблюдаемых исходов, CSV и изолированные задания обучения с настоящими отменой и восстановлением состояния.
8. **Повторяемый запуск.** Bootstrap, запуск на одном origin, частичная готовность и отдельно зафиксированные научные, браузерные и платформенные проверки.

Исследование представлено в ноутбуках Ottawa **17–31**. При разработке приложения использовались **AI-assisted инструменты**; проверки подтверждают фактическое поведение, а не утверждение, что каждая строка приложения написана вручную.

<a id="features"></a>
## Возможности приложения

| Рабочая область | Реализованные возможности |
| --- | --- |
| Risk Explorer | Historical replay 2019/2020; calibrated LR или 365-day count baseline; полный ranking; TOP-5/10/20/50/100; синхронизированные map/list/card и поиск |
| Intersection details | Raw features/N/A, четыре history windows, collision/traffic/weather context, logit contributions и отдельная calibration |
| Outcomes и export | Outcomes выключены по умолчанию; captured/missed positives и daily metrics; CSV all/TOP-K/selected с отдельным outcomes opt-in |
| Model Lab | Реальные reports, PR/ROC/reliability curves, coefficients, temporal validation и fixed TOP-20 diagnostic slices |
| Reproduction и experiments | Fresh frozen-classifier fit с восстановленной calibration; четыре custom families, optional temporal CV, один собственный subprocess, cancellation/recovery и isolated durable history |

Запрошенные настройки и применённый результат разделены. Изменение K переиспользует готовый рейтинг; пользовательские модели не заменяют зафиксированный артефакт в Risk Explorer. Для отсутствующих данных, модели, географии или кривых предусмотрены независимые состояния с инструкциями. [Demo walkthrough](docs/DEMO_SCENARIO.md).

<a id="results"></a>
## Реальные результаты, включая ограничения

Официальная модель: **Calibrated Logistic Regression · `ottawa_v2_lr_01`**. Значения округлены из [проверенного scorecard](reports/ottawa/final/final_model_scorecard.csv). Probability metrics относятся к calibrated outputs; AP — Average Precision, не PR-AUC. **2018 — development/in-sample calibration evaluation, а не independent test.**

| Показатель | 2018 Development / Calibration | 2019 Independent Test | 2020 Stress Test |
| --- | ---: | ---: | ---: |
| Average Precision | 0.051825 | 0.056418 | 0.043150 |
| ROC-AUC | 0.837184 | 0.838782 | 0.844720 |
| Micro Recall@20 | 21.62% | 21.98% | 25.64% |
| Precision@20 | 6.99% | 7.61% | 5.48% |
| Brier score · calibrated | 0.009390 | 0.010027 | 0.006327 |

В 2019 TOP-20 охватывает **3.003%** перекрёстков ежедневно и выявляет **554 из 2,521** положительных наблюдений «перекрёсток-день». Исторический baseline выявляет **548**; прирост невелик, несмотря на более высокий AP у LR (0.056418 против 0.051851). Положительное наблюдение не является количеством аварий.

В 2020 средняя предсказанная частота составляет **1.815×** от наблюдаемой. Более низкий Brier при меньшей доле положительного класса не доказывает лучшую калибровку. Полный научный разбор — данные/пропуски, baselines, все K и концентрация отбора — вынесен в **[README-ml.md](README-ml.md)**.

<a id="structure"></a>
## Структура проекта

```text
backend/                    FastAPI, проверка ресурсов, analytics, local job manager
frontend/                   React/TypeScript UI, typed client, MapLibre и Plotly
src/road_risk/ottawa/        Features, inference, ranking, evaluation и training
notebooks/                  Исследование; Ottawa V2 раскрыт в notebooks 17–31
configs/ottawa/             Frozen scientific configuration и manifests
configs/application/        Решения по разрешённым data sources и basemap
artifacts/ottawa/           Доверенная официальная модель и metadata
reports/ottawa/             Aggregate reports, figures и provenance
scripts/bootstrap.py        Подготовка application environment/assets/нужных inputs
scripts/run_app.py          Запуск/остановка одного собственного локального приложения
scripts/verify_ottawa_core.py
                            Проверка scientific equivalence и frozen retraining
tests/                      Scientific/backend/data/job/launch tests
docs/                       Contracts, setup, methodology, ethics и evidence
docs/portfolio/             Реальные aggregate-only UI captures и report figures
data/ · .runtime/ · experiments/user/
                            Локальные inputs/evidence/user results; ignored
```

<a id="architecture"></a>
## Архитектура и границы доверия

```mermaid
flowchart LR
    UI[React / TypeScript / MapLibre / Plotly] -->|same-origin localhost HTTP| API[FastAPI + compiled frontend]
    API --> Core[Ottawa ML Core]
    Core --> Frozen[Read-only artifact / config / validated data]
    API --> Reports[Verified read-only reports]
    API --> Worker[One local Python training subprocess]
    Worker --> Core
    Worker --> Store[Isolated local experiments]
    Prepare[Explicit data preparation] --> Frozen
```

Backend оркестрирует существующие ML-вычисления; frontend не пересчитывает оценки и метрики. Официальные исследовательские входы доступны только для чтения, пользовательские артефакты хранятся отдельно. Запуск поддерживает частичную готовность и отложенную загрузку. Браузер запрашивает ресурсы подложки для текущей области просмотра, а не передаёт исследовательские наборы данных. [Архитектура](docs/ARCHITECTURE.md) · [REST API](docs/BACKEND_API.md).

<a id="reproducibility"></a>
## Воспроизведение и проверка

| Уровень | Что подтверждено |
| --- | --- |
| Load frozen model | Доверенные artifact/config/environment identities; без fit при обычном inference |
| Verify predictions | Зафиксированы сравнения 727,938 aligned observations 2018–2020 на каждую loaded/retrained model; исходные tolerances, точный daily order и все пять K |
| Reproduce classifier training | Fresh fit preprocessing/classifier на 2017, восстановленный frozen sigmoid, отдельно сохранённый artifact и verification |
| Full raw-to-report research | Документирован isolated workflow с calibrator refit; полное end-to-end execution/equivalence не подтверждено |

При наличии нужных локальных данных сначала посмотрите параметры проверки:

```powershell
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --help
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --skip-retraining
```

Вторая команда проверяет эталоны и метрики, а не запускает новое обучение. Сравнение с сохранёнными эталонами и резервная проверка по исходному артефакту/агрегатам при отсутствии эталонов — разные утверждения. [ML Core](docs/ML_CORE.md) · [Training](docs/MODEL_LAB_TRAINING.md) · [Full research workflow](docs/FULL_RESEARCH_REPRODUCTION.md).

<a id="applications"></a>
## Где может применяться проект

- **Ретроспективный анализ дорожной безопасности:** изучение того, как фиксированный бюджет проверки меняет охват положительных наблюдений «перекрёсток-день».
- **Обучение ML engineering и разбор портфолио:** изучение защиты от временной утечки, калибровки вероятностей, зафиксированных контрактов и реального приложения поверх исследования.
- **Основа будущего исследования поддержки решений:** переиспользование валидации данных, ML Core, API и контролируемых экспериментов с разрешёнными и заново проверенными данными.

Это исследовательские/учебные сценарии и потенциальные направления, а не подтверждённое внедрение муниципалитетом, операционная безопасность, fairness или переносимость на другую географию. Для нового города или работы в реальном времени нужны свежие доказательства доступности данных и независимая валидация. Рейтинги не должны самостоятельно определять автоматизированные решения с существенными последствиями.

<a id="status"></a>
## Статус проверки и ограничения

**Локальная функциональность реализована; окончательная приёмка не закрыта.** Зафиксированы Windows-проверки: 242 full Pytest и 105 Vitest, отдельные 18 live functional + два performance browser scenarios и более поздний targeted run из четырёх сценариев. Эти прогоны не объединяются в вымышленный единый pass. Screenshots получены отдельной real-browser capture check.

- **APP-10: BLOCKED.** TOP-K latency остаётся PARTIAL: 7/18 samples превысили 200 ms в последнем untraced fit benchmark; единственный trace дал 0/18, но остался INCONCLUSIVE для slow tail.
- **macOS/Apple Silicon: NOT_VERIFIED.** Windows evidence не является cross-platform certification.
- **Научные ограничения:** fixed cohort, старые traffic measurements, одна weather station, непроверенные operational reporting delays, calibration drift, concentrated selection, отсутствие доказанных causal/prevention effects и geographic generalization.
- **Ограничения публикации:** права на source/layer/ECCC/derived content и решение владельца о code licence не закрыты. Source examples notebooks 17–18 остаются в текущих файлах/reachable history; существующая публичность не означает clearance. Владелец разрешил публикацию этого черновика документации в Git; это не является release и не закрывает вопросы прав.

[Verification](docs/TESTING_AND_VERIFICATION.md) · [Portfolio readiness](docs/PORTFOLIO_READINESS.md) · [Ethics & Privacy](docs/ETHICS_AND_PRIVACY.md) · [Data rights](docs/DATA_USAGE_AND_RIGHTS.md).

<a id="documentation"></a>
## Куда перейти дальше

| Цель читателя | С чего начать |
| --- | --- |
| Подробно изучить ML-исследование | **[README-ml.md](README-ml.md)** |
| Прочитать этот обзор на английском | **[README.md](README.md)** |
| Запустить приложение | [Quick Start](docs/QUICK_START.md) |
| Пройти короткое demo | [Demo scenario](docs/DEMO_SCENARIO.md) |
| Изучить contracts/computation | [Backend API](docs/BACKEND_API.md) / [ML Core](docs/ML_CORE.md) |
| Изучить подготовку data/geometry | [Data Bootstrap](docs/DATA_BOOTSTRAP.md) / [Geography](docs/GEOGRAPHIC_DATA.md) |
| Посмотреть evidence и дальнейшую работу | [Portfolio readiness](docs/PORTFOLIO_READINESS.md) / [Backlog](docs/PRODUCTIONIZATION_BACKLOG.md) |

Source snapshots и detailed records здесь не распространяются. Contains information licensed under the Open Government Licence – City of Ottawa. Based on Environment and Climate Change Canada data. Endorsement провайдеров не подразумевается; связанный rights review описывает нерешённые вопросы.

[↑ К началу](#road-accident-risk-intelligence) · [English overview](README.md) · [ML deep dive](README-ml.md)
