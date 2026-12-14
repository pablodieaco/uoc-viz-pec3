# PEC3 · Visualización de datos (UOC)

Análisis del dataset *Hotel booking demand* (Antonio, Almeida y Nunes, 2019):
dos hoteles portugueses, uno en Lisboa (City Hotel) y otro en el Algarve
(Resort Hotel), con llegadas entre julio de 2015 y agosto de 2017.

## Estructura

- `notebooks/` (R, kernel «R 4.5 (uoc-viz-pec3)»):
  - `01_exploracion_minguillon.ipynb`: notebook del profesor en celdas (apartado 1.2). No se publica: es material del aula.
  - `02_preguntas_e_insights.ipynb`: preguntas propias, contraste y tabla de insights (1.2-1.3).
  - `03_insight_a_historia.ipynb`: selección del insight, storyboard y datos para la web (2.1-2.2).
- `R/comun.R`: limpieza del `.R` del profesor y funciones comunes.
- `data/raw/hotel_bookings.csv`: dataset original.
- `docs/`: visualización final (GitHub Pages: https://pablodieaco.github.io/uoc-viz-pec3/); `docs/datos/` lo genera el notebook 03.
- `src/` y `salidas/`: primera exploración en Python (Altair), previa al paso a R.

## Entorno R (WSL)

```bash
mamba create -n uoc-viz-pec3 -c conda-forge "r-base=4.5" r-irkernel r-tidyverse r-ggstatsplot \
  r-fitdistrplus r-countrycode r-lubridate r-mass r-survival r-languageserver r-httpgd r-scales jupyterlab
conda activate uoc-viz-pec3
Rscript -e 'install.packages("marimekko", repos = "https://cloud.r-project.org")'
Rscript -e 'IRkernel::installspec(name = "ir-uoc-viz-pec3", displayname = "R 4.5 (uoc-viz-pec3)")'
```

En VS Code (WSL): extensiones Jupyter y R; al abrir un notebook, elegir el kernel
«R 4.5 (uoc-viz-pec3)». Los notebooks se ejecutan desde `notebooks/` (rutas `../`).
