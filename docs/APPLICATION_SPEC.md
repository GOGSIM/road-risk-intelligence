# Road Accident Risk Intelligence

## Application V1 — Product & Technical Specification

**Project:** Project A  
**Product:** Road Accident Risk Intelligence  
**ML version:** Ottawa V2  
**Model version:** ottawa_v2_lr_01  
**Application version:** V1.0  
**Application type:** Local ML Decision-Support Web Application  
**Architecture:** Modular Monolith  
**Target platforms:** Windows, macOS  
**Interface language:** English

---

# 1. Product Vision

Road Accident Risk Intelligence — локальное веб-приложение для исследования, прогнозирования и ранжирования дорожных перекрёстков по риску зарегистрированных дорожно-транспортных происшествий.

Приложение является продолжением самостоятельно реализованного ML-исследования Ottawa V2.

Главная цель — превратить исследовательский репозиторий с Jupyter notebooks в законченный ML-продукт, который пользователь сможет:

- Скачать с GitHub.
- Подготовить к работе с минимальным количеством команд.
- Запустить локально на своём компьютере.
- Использовать готовую обученную модель.
- Исследовать прогнозы на интерактивной карте.
- Анализировать качество модели.
- Самостоятельно повторить обучение.
- Проводить контролируемые ML-эксперименты.
- Сохранять и сравнивать результаты.

Приложение предназначено для исторического исследования риска и демонстрации возможностей Machine Learning.

Оно не является системой оперативного управления дорожным движением, навигатором или инструментом гарантированного предотвращения ДТП.

# 2. Scope

## 2.1. Application V1 включает

- Переиспользуемый ML Core.
- Локальный REST API.
- Интерактивную карту Оттавы.
- Historical Risk Replay.
- Daily Intersection Ranking.
- TOP-K prioritization.
- Intersection Details.
- Model Interpretation.
- Model Evaluation Dashboard.
- Error Analysis.
- Probability Calibration Analysis.
- Official Model Reproduction.
- Custom ML Experiments.
- Local Experiment History.
- CSV Export.
- Data Bootstrap.
- Быстрый локальный запуск.
- Автоматизированные проверки.
- Обновлённую документацию.

## 2.2. Application V1 не включает

- Прогнозирование в реальном времени.
- Live traffic data.
- Маршрутизацию автомобилей.
- Мобильное приложение.
- Авторизацию и регистрацию.
- Многопользовательский режим.
- Облачное хранение.
- Публичный hosting.
- PostgreSQL или PostGIS.
- Распределённые вычисления.
- LLM-ассистента.
- Новые ML-модели, отсутствующие в исследовании.
- Изменение официальной frozen model.
- Обязательное использование Docker.

---

# 3. Approved Technology Stack

## Frontend

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- shadcn/ui.
- Lucide Icons.

## Geographic Visualization

- MapLibre GL JS.
- GeoJSON.
- WGS84 geographic coordinates.
- OpenStreetMap-based basemap с подходящими условиями использования.

## Data Visualization

- Plotly.js.
- react-plotly.js.

## Backend

- Python.
- FastAPI.
- Pydantic.
- Uvicorn.
- Local subprocess-based training execution.

## Machine Learning

- Scikit-learn.
- Pandas.
- NumPy.
- SciPy.
- Joblib.
- Matplotlib для существующих исследовательских notebooks.

## Local Storage

- CSV.
- JSON.
- GeoJSON.
- Joblib.

## Testing

- Pytest.
- Vitest.
- Playwright.

## Version Control

- Git.
- GitHub.

Конкретные версии новых зависимостей определяются после проверки совместимости с зафиксированным ML-окружением.

Не обновлять существующие ML-зависимости без обоснованной необходимости.

---

# 4. Architecture

Приложение состоит из четырёх основных уровней.

## 4.1. Presentation Layer

React frontend.

Ответственность:

- Отображение данных.
- Интерактивная карта.
- Пользовательские настройки.
- Управление состоянием интерфейса.
- Отображение прогнозов.
- Таблицы и графики.
- Запуск пользовательских операций через API.

Frontend не содержит альтернативной реализации ML-модели и не обучает её самостоятельно.

## 4.2. Application Layer

FastAPI backend.

Ответственность:

- REST API.
- Валидация запросов.
- Управление datasets.
- Загрузка модели.
- Получение прогнозов.
- Управление локальными экспериментами.
- Запуск training jobs.
- Работа с исследовательскими отчётами.
- Экспорт результатов.
- Обработка ошибок.

## 4.3. ML Core

Переиспользуемая Python-реализация существующего исследования.

Ответственность:

- Dataset preparation.
- Feature engineering.
- Preprocessing.
- Model training.
- Probability calibration.
- Inference.
- Ranking.
- Evaluation.
- Model interpretation.

ML Core не зависит от FastAPI, React или других компонентов интерфейса.

Должна существовать возможность использовать ML Core без запуска веб-приложения.

## 4.4. Data & Artifact Layer

Существующие локальные файлы:

- Raw datasets.
- Processed datasets.
- Model configurations.
- Model artifacts.
- Experiment reports.
- Data provenance manifests.
- Geographic data.
- User experiment results.

Новая база данных не требуется.

---

# 5. Existing Research Preservation

Существующее исследование является источником истины для ML-логики.

Notebooks №01–31 должны быть сохранены.

Toronto V1 остаётся исторической частью исследования.

При выделении ML Core необходимо переиспользовать проверенную реализацию из существующих notebooks.

Запрещено без отдельного согласования изменять:

- Target definition.
- Prediction horizon.
- Historical cohort.
- Feature definitions.
- Temporal split strategy.
- Feature availability rules.
- Official hyperparameters.
- Calibration parameters.
- Official evaluation metrics.
- Frozen model artifact.

Инженерный рефакторинг допускается при подтверждении математической эквивалентности.

Существующие научные результаты не должны заменяться новыми результатами, полученными в пользовательских экспериментах.

---

# 6. ML Contract

## 6.1. Prediction Task

Prediction unit: intersection-day.

Target: наличие хотя бы одного зарегистрированного ДТП, соответствующего принятому определению eligible collision, на конкретном перекрёстке в следующий календарный день.

Prediction horizon: one day.

Fixed cohort: 666 intersections.

Geography: Ottawa, Canada.

Историческая когорта не представляет все перекрёстки города.

## 6.2. Evaluation Protocol

| Period | Purpose |
|---|---|
| 2013–2016 | Historical warm-up and traffic measurements |
| 2017 | Model training |
| 2018 | Development validation and probability calibration |
| 2019 | Independent test |
| 2020 | Temporal stress test |

2018 год не является независимым тестом.

## 6.3. Official Model

- Calibrated Logistic Regression.
- Model version: ottawa_v2_lr_01.
- 20 original features.
- 37 transformed features.
- Frozen preprocessing.
- Frozen sigmoid calibration.
- Training observations: 242,424.
- Training positive observations: 2,470.

Фактические значения и параметры загружаются из существующих конфигураций и отчётов.

## 6.4. Input Features

### Calendar

- day_of_week
- month
- is_weekend

### Collision History

- historical_collision_count
- collisions_7d
- collisions_30d
- collisions_90d
- collisions_365d
- log_historical_collision_count

### Traffic

- aadt
- truck_percentage
- pedestrian_volume
- bicycle_volume
- traffic_measurement_age
- log_aadt

### Weather

- temperature_lag_2d
- precipitation_lag_2d
- snowfall_lag_2d
- is_freezing
- weather_missing

Порядок признаков берётся исключительно из frozen configuration.

## 6.5. Official Prediction Output

Для каждого перекрёстка доступны:

- Intersection ID.
- Prediction Date.
- Target Date.
- Raw Logit.
- Raw Probability.
- Calibrated Probability.
- Daily Rank.
- Relative Risk Percentile.
- TOP-K Selection Status.

Положительный класс соответствует target = 1.

Для одинаковых scores используется детерминированная сортировка по Intersection ID.

Идентификаторы должны храниться как строки с сохранением ведущих нулей.

## 6.6. Historical Baseline

Второй метод ранжирования:

Historical Risk — Previous 365 Days.

Использует collisions_365d.

Historical score является количеством ДТП, а не вероятностью.

При равных значениях применяется тот же детерминированный tie-breaking.

---

# 7. Data Bootstrap

После чистого клонирования репозитория часть datasets может отсутствовать.

Приложение должно определять фактическую доступность необходимых файлов.

## 7.1. Data Preparation

Необходимо предусмотреть:

- Проверку наличия данных.
- Загрузку разрешённых источниками datasets.
- Проверку SHA-256.
- Проверку схем данных.
- Восстановление исторической когорты.
- Подготовку development dataset.
- Подготовку independent test dataset.
- Подготовку stress test dataset.
- Восстановление необходимых features.
- Подготовку географических данных.

Использовать существующие Data Manifest и Data Source Registry.

## 7.2. Data Integrity

Если загруженный snapshot отличается от зарегистрированного:

- Сообщить о расхождении.
- Не перезаписывать эталонный snapshot автоматически.
- Не представлять изменённые данные как оригинальные.
- Не утверждать, что официальный эксперимент воспроизведён.

Если исходный snapshot больше недоступен, приложение должно объяснить это ограничение.

Нельзя заменять отсутствующие реальные данные синтетическими, выдавая их за результаты Ottawa V2.

## 7.3. Licensing

Должны соблюдаться условия использования City of Ottawa и Environment and Climate Change Canada.

Не публиковать datasets, для которых право повторного распространения не подтверждено.

Предпочтительно загружать такие данные из официальных источников при подготовке приложения.

---

# 8. Visual Design System

Оба предоставленных изображения являются утверждёнными визуальными референсами.

Первое изображение — Model Lab.

Второе изображение — Risk Explorer.

Фиксируются общая стилистика, композиция и визуальный язык, но не изображённые на макетах метрики или вымышленные признаки.

## 8.1. Design Principles

- Desktop-first.
- Минималистичный профессиональный интерфейс.
- Светлая тёплая цветовая схема.
- Компактная плотность информации.
- Тонкие разделители.
- Небольшие скругления.
- Читаемая типографика.
- Минимальное количество декоративных компонентов.
- Терракотовый акцент.
- Контурные иконки.
- Отсутствие избыточных анимаций.

## 8.2. Proposed Design Tokens

| Token | Color |
|---|---|
| Background | #F7F5F1 |
| Surface | #FCFBF8 |
| Border | #DED8D0 |
| Primary Text | #292927 |
| Secondary Text | #77736D |
| Accent | #A34E32 |
| Primary Button | #363633 |
| Selection Background | #EAD9CF |
| Success | #46834B |
| Warning | #C58B36 |
| Error | #B44339 |

Значения могут незначительно корректироваться для читаемости и доступности интерфейса.

Не использовать стандартный внешний вид shadcn/ui без адаптации под дизайн-референсы.

## 8.3. Responsive Layout

Основные размеры экранов для проверки:

- 1280 × 720.
- 1440 × 900.
- 1920 × 1080.

На небольших экранах допускается сворачивание второстепенных панелей.

Не должно возникать горизонтальной прокрутки всей страницы при обычном desktop-разрешении.

Допускается прокрутка отдельных таблиц и панелей.

---

# 9. Global Application Shell

В приложении две глобальные страницы:

- Risk Explorer.
- Model Lab.

## 9.1. Header

Слева:

- Логотип в форме стилизованного пересечения дорог.
- Road Accident Risk Intelligence.
- Ottawa V2.

По центру:

- Risk Explorer.
- Model Lab.

Активная страница подчёркивается терракотовой линией.

Справа:

- Local Mode.
- Model Ready / Data Missing / Model Unavailable.
- Индикатор версии модели.
- GitHub link.
- About / Information.

Если поддерживается только одна официальная версия модели, версия отображается информационно, без неработающего dropdown.

## 9.2. Navigation Behaviour

Переключение страниц не запускает повторное обучение.

Состояние Risk Explorer сохраняется при переходе в Model Lab и обратно.

Запущенный training job продолжает выполняться при переключении страниц.

Пользователь не теряет уже полученные результаты из-за навигации.

---

# 10. Risk Explorer

## 10.1. Page Layout

Структура соответствует второму визуальному референсу:

1. Global Header.
2. Горизонтальная Prediction Toolbar.
3. Левая панель Priority Intersections.
4. Большая интерактивная карта.
5. Плавающая Intersection Details Panel.
6. Нижняя Status & Actions Bar.

Карта занимает основную часть экрана.

Левая панель компактная, с ориентировочной шириной 240–300 px.

Карточка перекрёстка имеет ориентировочную ширину 320–380 px и появляется только при выборе объекта.

## 10.2. Prediction Toolbar

Содержит:

- Historical Risk Replay label.
- Evaluation Period.
- Target Date.
- Previous Day.
- Next Day.
- Ranking Method.
- TOP-K.
- Run Prediction.

### Evaluation Period

Доступны:

- 2019 — Independent Test.
- 2020 — Stress Test.

По умолчанию: 2019.

### Target Date

Доступны только даты, присутствующие в соответствующем dataset.

Для 2019 и 2020 годов ожидаемый диапазон — со 2 января по 31 декабря включительно.

Фактические границы проверяются по данным.

Под датой отображается:

Prediction issued: previous calendar day.

Не разрешать выбор сегодняшней даты или даты за пределами подготовленных данных.

### Ranking Method

- Ottawa V2 — Calibrated LR.
- Historical Baseline — 365d.

### TOP-K

- 5.
- 10.
- 20.
- 50.
- 100.

Default: 20.

### Run Prediction

Выполняет inference с использованием официального model artifact или строит Historical Baseline ranking.

Не запускает fit модели.

## 10.3. State Management

Необходимо различать:

- Requested settings — выбранные пользователем параметры.
- Applied settings — параметры фактически рассчитанного результата.

При изменении даты или Ranking Method появляется состояние Pending Changes.

Старые результаты остаются явно привязаны к предыдущей применённой дате и методу.

После нажатия Run Prediction все связанные элементы обновляются согласованно.

TOP-K применяется немедленно к уже рассчитанному рейтингу.

Изменение TOP-K не запускает новый inference.

Если пользователь меняет настройки во время выполняющегося запроса, устаревший ответ не должен перезаписать более актуальный результат.

## 10.4. Priority Intersections

Левая панель содержит:

- Название Priority Intersections.
- Количество выбранных объектов.
- Search input.
- Rank.
- Intersection name или ID.
- Risk / Historical Score.
- Прокручиваемый список.

По умолчанию показывается TOP-K.

Дополнительно доступно переключение на All Intersections.

Поиск по Intersection ID и подтверждённым названиям улиц.

Поиск не изменяет официальный ранг перекрёстка.

Выбор строки:

- Выделяет маркер на карте.
- При необходимости центрирует карту.
- Открывает карточку.
- Выделяет активную строку.

Выбор маркера выполняет обратную синхронизацию со списком.

## 10.5. Map

Используется MapLibre GL JS.

Географическая основа должна соответствовать реальному городу Оттава.

Нельзя использовать условную карту или вымышленные координаты.

Перед интеграцией необходимо:

- Проверить систему координат исходных данных.
- При необходимости получить официальную точечную геометрию в WGS84.
- Проверить соответствие Intersection ID.
- Подтвердить наличие 666 уникальных объектов.
- Проверить корректность диапазонов координат.

Координаты используются только для визуализации.

### Map Layers

1. Basemap.
2. All Intersections.
3. Relative Risk Visualization.
4. TOP-K Highlight.
5. Selected Intersection.
6. Observed Outcomes — optional overlay.

### Risk Colors

Используется последовательная цветовая шкала:

- Neutral Grey.
- Light Yellow.
- Amber.
- Orange.
- Terracotta.
- Dark Red.

Цвет определяется относительным рангом, а не абсолютной гарантией безопасности.

Одна и та же шкала применяется последовательно при изменении даты.

TOP-K дополнительно выделяется контуром.

Selected Intersection имеет отдельный визуальный акцент.

### Map Controls

- Zoom In.
- Zoom Out.
- Reset View.
- Fit All Intersections.
- Fullscreen.
- Show All / TOP-K Only.

При изменении прогноза не пересоздавать карту полностью.

Без необходимости не сбрасывать положение и масштаб карты.

### Map Attribution

Постоянно отображать обязательную атрибуцию источника картографической основы.

Поставщик тайлов должен поддерживать выбранный сценарий использования.

### Map Unavailable

Если карта не может загрузить внешний basemap:

- Показать понятное предупреждение.
- Сохранить доступность рейтинга и прогнозов.
- При возможности оставить локальный слой точек на нейтральном фоне.

Недоступность картографического сервиса не должна блокировать ML Core или Model Lab.

## 10.6. Intersection Details

Карточка выбранного перекрёстка.

### Header

- Intersection name.
- Intersection ID.
- Close button.
- Center on Map.

### Primary Indicator

В ML Model mode:

- Estimated Next-Day Risk.
- Rank.
- Relative Risk Percentile.
- TOP-K Priority Status.

В Historical Baseline mode:

- Collisions During Previous 365 Days.
- Rank.
- Relative Risk Percentile.

Не отображать historical collision count как probability.

### Risk History

Небольшой интерактивный график.

Периоды:

- 7 days.
- 30 days.
- 90 days.
- 365 days.

Показывать доступную историю до выбранной даты включительно.

При недостаточном количестве исторических данных явно указывать сокращённый диапазон.

В Baseline mode отображается история historical score, а не вероятность официальной модели.

### Collision History

Раскрывающаяся секция:

- Last 7 Days.
- Last 30 Days.
- Last 90 Days.
- Last 365 Days.
- Total Recorded Historical Collisions.

### Traffic Characteristics

- AADT.
- Truck Percentage.
- Pedestrian Volume.
- Bicycle Volume.
- Measurement Age.

Пояснение: traffic measurements originate from 2015–2016.

### Weather Conditions

- Mean Temperature.
- Precipitation.
- Snowfall.
- Freezing Conditions.
- Missing Weather Indicator.

Пояснение: weather features are lagged by two days relative to prediction date.

Не выдавать эти значения за прогноз погоды на target date.

### Model Explanation

Только для ML Model mode.

Показывать:

- Collision History contribution.
- Traffic contribution.
- Calendar contribution.
- Weather contribution.
- Base intercept.

Вклады рассчитываются по существующей аддитивной Logistic Regression.

Использовать единицы logit contribution.

Сумма вкладов и intercept должна воспроизводить raw logit модели.

Калибровка отображается как отдельное преобразование raw logit.

Не представлять вклады как проценты причин возникновения ДТП.

### Interaction Behaviour

При изменении TOP-K выбранный перекрёсток остаётся выбранным.

Меняется только его priority status.

При расчёте нового прогноза карточка обновляется для новой применённой даты.

При закрытии карточки карта и рейтинг сохраняются.

## 10.7. Observed Outcomes

Переключатель в нижней панели:

Show Observed Outcomes.

Default: OFF.

При включении отображаются фактические положительные intersection-days на выбранную target date.

Наблюдавшиеся события обозначаются отдельным визуальным символом.

Прогнозируемый риск и фактический target должны оставаться визуально различимыми.

Дополнительные показатели:

- Observed Positive Intersections.
- Captured Positives.
- Missed Positives.
- Daily Precision.
- Daily Recall.

Если в выбранный день нет положительных наблюдений, Daily Recall отображается как N/A.

Включение фактических результатов не изменяет:

- Model predictions.
- Scores.
- Daily ranking.
- TOP-K selection.

Observed outcomes не используются при inference на соответствующую дату.

## 10.8. Status Bar

Нижняя горизонтальная панель:

- 666 Intersections.
- Selected K.
- Coverage Percentage.
- Historical Mode.
- Show Observed Outcomes.
- Export CSV.

При K = 20 охват составляет приблизительно 3.0%.

## 10.9. CSV Export

Возможности:

- Export Current TOP-K.
- Export All Intersections.
- Export Selected Intersection.

CSV должен содержать идентификаторы, применённую дату, метод ранжирования, score, rank и TOP-K status.

Фактический target включается только при явно выбранном экспорте исторических outcomes.

---

# 11. Model Lab

## 11.1. Page Layout

Структура соответствует первому визуальному референсу.

- Global Header.
- Левая вертикальная навигация.
- Верхняя панель текущей модели.
- Основная аналитическая область.
- Таблицы и графики.

Левая навигация:

- Overview.
- Experiments.
- Features.
- Calibration.
- Validation.

## 11.2. Overview

Главная аналитическая страница Model Lab.

### Model Header

- Ottawa V2 (LR).
- Calibrated Logistic Regression.
- Frozen Model.
- Artifact Verified — только если проверка действительно пройдена.

Не использовать статус Deployed, поскольку приложение не развёрнуто как production service.

### Evaluation Period

- 2018 — Development.
- 2019 — Independent Test.
- 2020 — Stress Test.

Default: 2019.

### KPI Strip

Четыре основных показателя:

- Average Precision.
- Micro Recall@20.
- Brier Score.
- ROC-AUC.

AP Lift и дополнительные метрики доступны в подробной информации.

Использовать Average Precision, а не произвольное обозначение PR-AUC: это разные определения метрики.

Не использовать значения метрик из визуального референса.

Все значения загружаются из фактических отчётов.

### Main Charts

Три аналитических блока:

- Precision–Recall Curve.
- Calibration Curve.
- Model Coefficients.

Model Coefficients отражает коэффициенты преобразованных признаков.

Не называть их причинной Feature Importance.

### Model Comparison

Для 2018 года доступны результаты исследованных семейств моделей.

Для 2019 и 2020 годов отображаются только реально оценённые модели и baselines.

Нельзя показывать вымышленные независимые результаты Random Forest, Decision Tree или Gradient Boosting.

### Experiment History Preview

Компактная таблица существующих экспериментов.

Поля:

- Experiment ID.
- Model.
- Feature Count.
- Training Period.
- Evaluation Protocol.
- Average Precision.
- ROC-AUC.
- Status.

Официальные результаты и пользовательские эксперименты должны визуально различаться.

Основное действие:

New Experiment.

---

# 12. Model Lab — Experiments

## 12.1. Modes

- Reproduce Official Model.
- Custom Experiment.

## 12.2. Reproduce Official Model

Повторное обучение официальной модели с исходной frozen configuration.

Отображаются:

- Training Year: 2017.
- Calibration Year: 2018.
- Feature Count: 20.
- Frozen Hyperparameters.
- Random State.
- Dataset Status.
- Reference Artifact Status.

Параметры недоступны для редактирования.

Основная кнопка:

Reproduce Training.

После запуска:

1. Validate Dataset.
2. Build Preprocessing Pipeline.
3. Fit Model.
4. Restore Frozen Calibration.
5. Verify Reference Predictions.
6. Save Reproduction Result.

Отдельно необходимо указывать, что этот режим проверяет воспроизводимость повторного обучения классификатора с восстановлением калибратора.

Полное воспроизведение калибровки и исходных datasets относится к Full Research Reproduction.

Результат не должен перезаписывать официальный артефакт.

## 12.3. Custom Experiment

Позволяет обучать модели из уже исследованных семейств:

- Logistic Regression.
- Decision Tree.
- Random Forest.
- Histogram Gradient Boosting.

### Logistic Regression

- Regularization Strength — C.
- Class Weight.
- Maximum Iterations.

### Decision Tree

- Maximum Depth.
- Minimum Samples per Leaf.
- Class Weight.

### Random Forest

- Number of Estimators.
- Maximum Depth.
- Minimum Samples per Leaf.
- Class Weight.

### Histogram Gradient Boosting

- Learning Rate.
- Maximum Iterations.
- Maximum Leaf Nodes.
- L2 Regularization.

Допустимые диапазоны параметров ограничиваются проверенными возможностями моделей и разумной локальной вычислительной нагрузкой.

### Feature Selection

Доступны:

- Calendar.
- Collision History.
- Traffic.
- Weather.
- Nonlinear Transformations.

Производные признаки доступны только при наличии соответствующих базовых групп.

Запрещено начинать обучение без допустимого набора признаков.

### Validation Protocol

Training: 2017.

Development Validation: 2018.

При включённом Temporal CV используются только временные folds внутри training period.

2019 и 2020 не используются для интерактивного hyperparameter tuning.

Пользователь не может изменить официальный evaluation protocol.

### Training Actions

- Train Model.
- Reset Parameters.
- Cancel Training.
- Save Experiment.
- Compare Results.
- Export Results.

### Experiment Results

Отображаются:

- Model Configuration.
- Feature Set.
- Training Time.
- Average Precision.
- AP Lift.
- ROC-AUC.
- Precision@20.
- Micro Recall@20.
- Macro Recall@20.
- Temporal CV Results — если выполнены.

Brier Score и Log Loss могут отображаться для вероятностных выходов с явным обозначением Raw или Calibrated.

Нельзя автоматически применять официальный LR calibrator к пользовательским моделям.

Custom calibration не входит в обязательный MVP.

## 12.4. Experiment History

Локально сохраняются:

- Experiment ID.
- Model type.
- Hyperparameters.
- Feature set.
- Training period.
- Evaluation protocol.
- Random seed.
- Dataset fingerprint.
- Library versions.
- Metrics.
- Training duration.
- Creation timestamp.
- Status.

Эксперименты доступны после перезапуска приложения.

Действия:

- View Details.
- Load Configuration.
- Compare.
- Export.
- Delete Local Experiment — with confirmation.

Удаление пользовательского эксперимента не затрагивает официальный model artifact или research reports.

## 12.5. Training Execution

Обучение выполняется в отдельном локальном процессе.

В V1 одновременно разрешён один training job.

Статусы:

- Queued.
- Running.
- Completed.
- Failed.
- Cancelled.

Frontend получает фактическое состояние через API polling.

Не требуется WebSocket.

Показывать реальные стадии обучения и elapsed time.

Не использовать вымышленные проценты прогресса.

При перезапуске приложения незавершённый или прерванный job не должен ошибочно отображаться как Completed.

---

# 13. Model Lab — Features

Раздел интерпретации модели и описания признаков.

## 13.1. Feature Registry

Таблица 20 исходных features:

- Feature Name.
- Feature Group.
- Description.
- Unit.
- Preprocessing.
- Temporal Availability.
- Missing Value Rate.

Источником является существующий feature registry.

## 13.2. Model Coefficients

Горизонтальный график коэффициентов.

Фильтры:

- All.
- Positive.
- Negative.
- Feature Group.

Подробности:

- Original Feature.
- Transformed Feature.
- Coefficient.
- Calibrated Coefficient.
- Odds Ratio.

Не утверждать, что абсолютные коэффициенты являются универсальной мерой важности признаков.

## 13.3. Group Contributions

Показывать диагностические вклады:

- Collision History.
- Traffic.
- Calendar.
- Weather.

Отдельно отображать установленное свойство модели:

Calendar and weather features can change estimated probabilities but do not change the within-day intersection ranking when all other features are fixed.

---

# 14. Model Lab — Calibration

## 14.1. Calibration Curve

Переключатели:

- Development 2018.
- Independent Test 2019.
- Stress Test 2020.
- Raw / Calibrated.

Отображать реально доступные calibration diagnostics.

## 14.2. Calibration Metrics

- Brier Score.
- Log Loss.
- Actual Prevalence.
- Mean Predicted Probability.
- Calibration Bias.
- Expected-to-Observed Ratio.

## 14.3. Calibration Drift

Сравнение прогнозируемой и наблюдаемой частоты положительных событий по периодам.

Для 2020 года необходимо явно обозначить ухудшение абсолютной калибровки.

Не скрывать отрицательные результаты ради привлекательности интерфейса.

---

# 15. Model Lab — Validation

## 15.1. Temporal Validation

Отображать временную схему:

- Training.
- Development.
- Independent Test.
- Stress Test.

Отдельно — фактические expanding-window folds.

## 15.2. Performance Curves

- Precision–Recall Curve.
- ROC Curve.
- Temporal Metric Comparison.

Кривые рассчитываются из сохранённых predictions или проверенных reports.

## 15.3. TOP-K Evaluation

Переключатель:

5 | 10 | 20 | 50 | 100

Показывать:

- Daily Coverage.
- Captured Positives.
- Missed Positives.
- Precision@K.
- Micro Recall@K.
- Macro Recall@K.
- Precision Lift.

Сравнивать итоговую модель и Historical Baseline.

Дополнительно отображать theoretical random selection expectation, явно обозначенную как математическое ожидание, а не фактический проведённый эксперимент.

## 15.4. Error Analysis

Срезы:

- Month.
- Season.
- Day of Week.
- Temperature.
- Precipitation.
- Snowfall.
- Traffic Volume.
- Truck Percentage.
- Recent Collision History.
- Historical Risk.
- Intersection Selection Concentration.

Данные загружаются из существующих Error Analysis reports.

Для срезов, рассчитанных только при TOP-20, значение K фиксируется и явно отображается.

Не выдавать эти результаты за пересчитанный анализ произвольного TOP-K.

## 15.5. Research Limitations

Отображать:

- Fixed historical cohort.
- Outdated traffic measurements.
- Single weather station.
- Unverified operational reporting delays.
- Calibration drift.
- TOP-K selection concentration.
- No verified geographic generalization.
- No causal inference.
- Historical replay only.

---

# 16. Backend API

REST API с версионированием через /api/v1.

Предварительный контракт:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Application health |
| GET | /api/v1/status | Model and data readiness |
| GET | /api/v1/models | Available models and metadata |
| GET | /api/v1/dates | Available historical dates |
| GET | /api/v1/intersections | Intersection registry |
| POST | /api/v1/predictions | Daily inference and ranking |
| GET | /api/v1/intersections/{id}/history | Historical scores |
| GET | /api/v1/evaluation | Official metrics |
| GET | /api/v1/evaluation/curves | Analytical curves |
| GET | /api/v1/evaluation/top-k | TOP-K results |
| GET | /api/v1/evaluation/errors | Error analysis |
| GET | /api/v1/features | Feature registry |
| GET | /api/v1/models/{id}/coefficients | Model interpretation |
| GET | /api/v1/experiments | Saved experiments |
| POST | /api/v1/experiments | Start training job |
| GET | /api/v1/experiments/{id} | Experiment details and status |
| POST | /api/v1/experiments/{id}/cancel | Cancel job |
| DELETE | /api/v1/experiments/{id} | Delete custom experiment |
| GET | /api/v1/exports | Export selected results |

Точные Pydantic schemas и окончательные маршруты определяются на этапе API implementation.

Не допускаются неработающие endpoints, представленные как готовые функции.

Все ошибки должны возвращаться в структурированном формате.

---

# 17. State and Performance

## 17.1. Caching

Backend может кешировать:

- Loaded model artifact.
- Processed datasets.
- Intersection coordinates.
- Static evaluation reports.
- Previously calculated daily predictions.

Ключ кеша должен учитывать:

- Model version.
- Dataset identity.
- Prediction date.
- Ranking method.

Не использовать устаревшие predictions после изменения исходных данных.

## 17.2. Frontend State

Использовать стандартное React state management.

Не внедрять Redux без необходимости.

Раздельно хранить:

- Requested date and method.
- Applied prediction.
- TOP-K.
- Selected intersection.
- Map viewport.
- Observed outcomes visibility.
- Model Lab period.
- Active training job.

## 17.3. Performance Targets

Предварительные цели для обычного современного ноутбука после подготовки данных:

- Daily inference для 666 перекрёстков: до 2 секунд после прогрева.
- TOP-K update: до 200 ms.
- Открытие карточки с уже загруженными данными: до 200 ms.
- Warm application startup: до 10 секунд.
- Плавное взаимодействие с картой.
- Возможность работать с Risk Explorer во время training job.

Это целевые значения, а не уже измеренные характеристики.

Финальные результаты производительности должны сопровождаться информацией об оборудовании и условиях тестирования.

---

# 18. Error Handling

## Missing Data

Показывать:

Required historical datasets are missing.

Доступные действия:

- View Setup Instructions.
- Retry.
- Prepare Data — если операция реализована.

## Model Unavailable

Объяснить отсутствие или несовместимость model artifact.

Не подменять результаты случайными прогнозами.

## Invalid Input

Валидировать дату, TOP-K, Intersection ID, feature configuration и hyperparameters.

## Map Unavailable

Отдельное предупреждение о недоступности картографической основы.

Аналитические функции продолжают работать, если необходимые локальные данные доступны.

## Training Failed

Показывать:

- Failed stage.
- Error summary.
- Technical details.
- Возможность повторного запуска после устранения ошибки.

## Empty States

Понятные состояния при:

- Отсутствии выбранного перекрёстка.
- Отсутствии пользовательских экспериментов.
- Пустом поисковом результате.
- Отсутствии исторических данных в выбранном диапазоне.

Не заполнять пустые состояния демонстрационными фальшивыми результатами.

---

# 19. Security and Local Execution

Приложение по умолчанию слушает localhost.

Не требуется публичный сетевой доступ.

Основные ограничения:

- Загружать только доверенные Joblib artifacts.
- Проверять пути локальных файлов.
- Не разрешать произвольное выполнение команд через API.
- Валидировать hyperparameters.
- Запускать training только с разрешёнными model configurations.
- Не публиковать credentials и API keys.
- Не передавать исходные datasets сторонним сервисам.
- Сохранять обязательную атрибуцию картографических и исследовательских данных.
- Не включать скрытую телеметрию.

---

# 20. Local Launch

Предусмотреть два основных сценария.

## 20.1. Quick Demo

Цель: максимально быстро открыть готовое приложение с официальной моделью.

После установки prerequisites пользователь выполняет подготовку и запуск.

Предпочтительный интерфейс команд:

`python scripts/bootstrap.py`

`python scripts/run_app.py`

Названия являются целевым контрактом, а не утверждением о существующих файлах.

Bootstrap должен:

- Проверить Python.
- Проверить Node.js при необходимости.
- Подготовить virtual environment.
- Установить pinned dependencies.
- Проверить доступность datasets.
- Подготовить недостающие данные разрешённым способом.
- Проверить model artifact.
- Собрать frontend.

Run command должен запускать приложение без необходимости вручную открывать два терминала.

Собранный React frontend обслуживается локальным FastAPI server.

## 20.2. Full Research Reproduction

Отдельный режим воспроизведения:

- Raw data acquisition.
- Snapshot validation.
- Dataset construction.
- Feature engineering.
- Model training.
- Calibration.
- Evaluation.
- Ranked intersection list.

Этот режим должен быть отделён от быстрого запуска готового приложения.

Результаты воспроизведения сохраняются отдельно от эталонных исследовательских артефактов.

## 20.3. Platform Support

Обязательно проверить:

- Windows.
- macOS, включая Apple Silicon.

Linux — дополнительная совместимость.

Не утверждать поддержку платформы до фактической проверки.

GPU не требуется.

Для первоначальной загрузки данных, зависимостей и картографической основы может понадобиться интернет.

---

# 21. Repository Organization

Существующая структура исследовательского репозитория сохраняется.

Предварительные новые области:

- frontend/
- backend/
- scripts/
- tests/
- experiments/
- docs/

Переиспользуемая ML-логика размещается в существующей или расширенной src/ структуре.

Не перемещать без необходимости:

- notebooks/
- data/
- configs/
- artifacts/
- reports/

Не нарушать существующие относительные пути и зафиксированные fingerprints.

Отдельно хранить:

- Official research artifacts.
- Application configuration.
- User experiments.
- Generated runtime files.

Пользовательские experiments, caches и временные datasets не должны автоматически попадать в Git.

---

# 22. Acceptance Criteria

Все перечисленные ниже критерии являются проверяемыми требованиями.

Наличие frontend-кнопки без работающего backend или фактической операции не считается выполненной функцией.

## AC-01. Research Integrity

- Frozen configuration не изменена.
- Официальный model artifact не перезаписан.
- Существующие notebooks сохранены.
- Контрольные суммы официальных файлов совпадают с зарегистрированными.
- ML Core воспроизводит исходные predictions.

Проверка: сравнение артефактов, конфигураций и эталонных результатов.

## AC-02. Prediction Equivalence

ML Core должен воспроизвести:

- 242,424 predictions за 2018.
- 242,424 predictions за 2019.
- 243,090 predictions за 2020.

Всего: 727,938 reference observations.

Проверяются raw logits, raw probabilities и calibrated probabilities.

На исходном проверенном окружении применяется существующий допуск:

- rtol = 1e-9.
- atol = 1e-10.

Для другой платформы любое отклонение исследуется и документируется. Допуски нельзя увеличивать только ради прохождения тестов.

## AC-03. Temporal Integrity

- Training использует только допустимые наблюдения 2017 года.
- Official calibration соответствует 2018 году.
- 2019 и 2020 не участвуют в пользовательском hyperparameter tuning.
- Фактический target не используется для inference на соответствующую дату.
- Признаки сохраняют исходные temporal availability rules.

## AC-04. Data Bootstrap

- Приложение обнаруживает отсутствующие datasets.
- Подготовка данных не требует ручного редактирования Python-файлов.
- Проверяется соответствие snapshots.
- Несовпадающие хеши не игнорируются.
- Соблюдаются условия распространения данных.

## AC-05. Geographic Data

- Проверены 666 уникальных Intersection IDs.
- Каждый объект сопоставлен с официальным реестром.
- Координаты имеют подтверждённую CRS.
- Передаваемая геометрия соответствует WGS84.
- На карте нет вымышленных объектов.

## AC-06. Risk Explorer

- Страница соответствует утверждённой композиции референса.
- Карта занимает основную часть экрана.
- Пользователь может выбрать доступную дату.
- Run Prediction возвращает 666 корректных scores.
- Прогноз формируется без повторного обучения.
- Рейтинг согласован с backend.

## AC-07. TOP-K

Для K = 5, 10, 20, 50, 100:

- Выделяется ровно K перекрёстков.
- Список соответствует ежедневному рейтингу.
- Coverage рассчитывается как K / 666.
- Individual probabilities не изменяются.
- Повторный inference не выполняется только из-за изменения K.

## AC-08. Ranking Synchronization

- Выбор строки выделяет точку карты.
- Выбор точки выделяет соответствующий объект в списке.
- Открывается правильная Intersection Details Panel.
- Поиск не изменяет оригинальный ранг.
- При изменении даты все элементы относятся к одному applied prediction.

## AC-09. Historical Baseline

- Используется collisions_365d.
- Сортировка детерминирована.
- Historical score не отображается как probability.
- TOP-K соответствует выбранному методу.
- Переключение обратно восстанавливает корректный ML ranking.

## AC-10. Intersection Details

- Отображаются фактические данные выбранного перекрёстка.
- Сохраняется Intersection ID.
- Погодные и транспортные данные имеют корректные пояснения.
- История риска ограничена доступными датами.
- Feature contributions соответствуют модели.
- Сумма raw logit contributions совпадает с исходным logit в пределах допуска.

## AC-11. Observed Outcomes

- По умолчанию выключены.
- Фактические события соответствуют target.
- Включение outcomes не меняет scores и ranking.
- Daily Precision и Recall рассчитываются корректно.
- При отсутствии положительных наблюдений Recall = N/A.

## AC-12. Model Lab Metrics

- KPI загружаются из проверенных источников.
- Development и independent results не смешиваются.
- Average Precision обозначается корректно.
- Отсутствующие метрики не заменяются вымышленными.
- Графики соответствуют фактическим predictions и reports.

## AC-13. Error Analysis

- Доступны реализованные диагностические срезы.
- Сохраняются исходные определения метрик.
- TOP-20 segment reports явно обозначены как TOP-20.
- Отображаются ограничения calibration drift и selection concentration.

## AC-14. Official Model Reproduction

- Training job действительно запускает fit.
- Используются frozen hyperparameters.
- Доступна фактическая информация о стадии выполнения.
- Результаты сравниваются с reference predictions.
- Официальная модель остаётся неизменной.

## AC-15. Custom Experiments

- Можно обучить каждое из четырёх предусмотренных семейств моделей.
- Hyperparameters проходят валидацию.
- Feature selection применяется корректно.
- Используется допустимый development protocol.
- Пользовательский эксперимент сохраняется отдельно.
- Официальные метрики не перезаписываются.

## AC-16. Training Job Management

- UI остаётся доступным во время обучения.
- Одновременно выполняется не более одного training job.
- Ошибки отображаются корректно.
- Cancel действительно останавливает выполняемый процесс.
- Прерванный job не получает статус Completed.
- После перезапуска сохранённые результаты доступны.

## AC-17. Export

- CSV содержит фактические результаты.
- Intersection IDs сохраняют ведущие нули.
- Дата и Ranking Method соответствуют выбранному прогнозу.
- TOP-K export содержит ровно K записей.
- Экспорт outcomes выполняется отдельно или по явному выбору.

## AC-18. Visual Acceptance

Проверка на 1280×720, 1440×900 и 1920×1080.

- Общая композиция соответствует утверждённым референсам.
- Сохраняется тёплая нейтральная палитра.
- Интерфейс не перегружен.
- Нет обрезанных элементов и наложений.
- Нет ненужной горизонтальной прокрутки страницы.
- Состояния кнопок понятны.
- Карта и графики корректно масштабируются.
- Все видимые действия работают.
- Управление основными элементами доступно с клавиатуры.
- Цвет не является единственным способом обозначения важных статусов.

## AC-19. Error States

Проверяются сценарии:

- Missing dataset.
- Invalid date.
- Invalid Intersection ID.
- Invalid hyperparameters.
- Unavailable model.
- Unavailable basemap.
- Failed training.
- Empty experiment history.

Приложение не должно завершаться необработанным исключением при таких ситуациях.

## AC-20. Clean Clone Launch

На чистом клоне репозитория:

- Выполняются документированные команды подготовки.
- Устанавливаются зависимости.
- Подготавливаются необходимые данные.
- Собирается frontend.
- Запускается приложение.
- Risk Explorer выполняет исторический прогноз.
- Model Lab отображает реальные результаты.
- Доступен запуск воспроизведения обучения.

Не требуется вручную запускать 31 notebook для обычного использования.

Если необходимый исторический snapshot недоступен, ограничение фиксируется как blocker, а критерий не отмечается выполненным.

## AC-21. Cross-platform Verification

- Выполнена проверка на Windows.
- Выполнена отдельная проверка на macOS.
- Зафиксированы версии Python и Node.js.
- Документированы особенности платформ.
- Проверены обучение, загрузка модели и inference.

Непроверенные платформы не обозначаются как гарантированно поддерживаемые.

## AC-22. Automated Tests

Pytest:

- Data validation.
- Feature consistency.
- Frozen model prediction equivalence.
- Ranking.
- TOP-K.
- Metrics.
- API validation.
- Experiment isolation.

Vitest:

- UI state transitions.
- TOP-K behaviour.
- Date selection.
- Formatting.
- Component interactions.

Playwright:

- Application startup.
- Risk Explorer user flow.
- Model Lab navigation.
- Prediction request.
- Intersection selection.
- Export.
- Experiment user flow.
- Error states.

Не требовать бессмысленного формального процента покрытия. Приоритет — критические пользовательские и ML-сценарии.

## AC-23. Documentation

README должен содержать:

- Project Overview.
- Application screenshots.
- Quick Start.
- System prerequisites.
- Data preparation.
- Model reproduction.
- Architecture.
- Actual ML results.
- Limitations.
- Data sources and licensing.
- Testing instructions.

Дополнительно:

- Ethics & Privacy.
- Productionization Backlog.
- 2–3 resume bullets.
- Техническая спецификация.

## AC-24. Final Repository Integrity

- Нет секретов.
- Нет временных файлов.
- Нет случайно опубликованных пользовательских экспериментов.
- Нет недопустимых datasets.
- Сохранена история исследования.
- Dependency files согласованы.
- Git history содержит логические коммиты.
- Финальный Git status проверен.
- Все заявленные проверки имеют фактическое подтверждение.

---

# 23. Definition of Done

Application V1 считается полностью завершённым, когда:

1. Пользователь может подготовить и запустить приложение после чистого клонирования GitHub.
2. Risk Explorer работает с реальной картой и всеми 666 перекрёстками.
3. Прогнозы соответствуют официальной frozen model.
4. Historical Baseline и TOP-K корректно работают.
5. Model Lab отображает реальные результаты исследования.
6. Доступно повторное обучение официальной модели.
7. Доступны контролируемые пользовательские эксперименты.
8. Официальное исследование не повреждено.
9. Выполнены необходимые тесты.
10. Проверены Windows и macOS.
11. Документация соответствует фактической реализации.
12. Соблюдены условия использования данных.
13. Проект готов к демонстрации работодателю.
14. Все обязательные acceptance criteria подтверждены.

Не считать приложение завершённым исключительно на основании готового frontend, успешного запуска сервера или наличия красивых скриншотов.