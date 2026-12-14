// Gráficos de la historia (Vega-Lite). Los datos salen de notebooks/03_insight_a_historia.ipynb.
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
  "septiembre", "octubre", "noviembre", "diciembre"];
const COLOR = { domain: ["Algarve", "Lisboa"], range: ["#E69F00", "#0072B2"] };
const TEXTO = "#1f2328", TEXTO_2 = "#57606a";

const OPCIONES = {
  actions: false,
  renderer: "svg",
  formatLocale: { decimal: ",", thousands: ".", grouping: [3], currency: ["", " €"] },
  timeFormatLocale: {
    dateTime: "%A, %e de %B de %Y", date: "%d/%m/%Y", time: "%H:%M:%S", periods: ["", ""],
    days: ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"],
    shortDays: ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"],
    months: MESES_LARGOS, shortMonths: MESES
  },
  config: {
    font: "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif",
    view: { stroke: null },
    axis: {
      labelColor: TEXTO_2, titleColor: TEXTO_2, labelFontSize: 12, titleFontSize: 12,
      titleFontWeight: "normal", gridColor: "#eef1f4", domainColor: "#d8dee4", tickColor: "#d8dee4"
    },
    text: { color: TEXTO, fontSize: 12 },
    header: { labelColor: TEXTO, labelFontSize: 14, labelFontWeight: "bold", labelAnchor: "start", title: null }
  }
};

const ejeMes = { field: "mes", type: "ordinal", sort: MESES, title: null, axis: { labelAngle: 0, grid: false } };
const color = { field: "hotel", type: "nominal", scale: COLOR, legend: null };

// Línea por hotel + punto + regla de cursor con tooltip de los dos hoteles
function serieMensual({ url, campo, titulo, formato, filtro, extras = [] }) {
  const transform = filtro ? [{ filter: filtro }] : [];
  return {
    $schema: "https://vega.github.io/schema/vega-lite/v5.json",
    width: "container", height: 300, padding: { right: 70, top: 10 },
    data: { url }, transform,
    encoding: { x: ejeMes },
    layer: [
      { mark: { type: "line", strokeWidth: 2, interpolate: "linear" },
        encoding: { y: { field: campo, type: "quantitative", title: titulo }, color } },
      { mark: { type: "point", filled: true, size: 64, stroke: "white", strokeWidth: 2, opacity: 1 },
        encoding: { y: { field: campo, type: "quantitative" }, color } },
      ...extras,
      { transform: [{ pivot: "hotel", value: campo, groupby: ["mes"] }],
        mark: { type: "rule", color: "#8c959f", strokeWidth: 1 },
        params: [{ name: "cursor", select: { type: "point", fields: ["mes"], nearest: true, on: "pointerover", clear: "pointerout" } }],
        encoding: {
          opacity: { condition: { param: "cursor", empty: false, value: 1 }, value: 0 },
          tooltip: [
            { field: "mes", title: "Mes" },
            { field: "Algarve", type: "quantitative", format: formato, title: "Algarve" },
            { field: "Lisboa", type: "quantitative", format: formato, title: "Lisboa" }
          ]
        } }
    ]
  };
}

// Etiqueta de texto sobre puntos concretos (selectiva, nunca en todos)
const etiqueta = (filtro, campo, plantilla, dy = -14, dx = 0, align = "center") => ({
  transform: [{ filter: filtro }, { calculate: plantilla, as: "etiqueta" }],
  mark: { type: "text", dy, dx, align, fontWeight: "bold" },
  encoding: { y: { field: campo, type: "quantitative" }, text: { field: "etiqueta" } }
});
const nombreFinal = (campo, dyAlg = 0, dyLis = 0) => ({
  transform: [{ filter: "datum.mes == 'dic'" }],
  layer: ["Algarve", "Lisboa"].map((h, i) => ({
    transform: [{ filter: `datum.hotel == '${h}'` }],
    mark: { type: "text", align: "left", dx: 10, dy: i ? dyLis : dyAlg, color: TEXTO_2 },
    encoding: { y: { field: campo, type: "quantitative" }, text: { value: h } }
  }))
});

const graficos = {
  "g-ocupacion": serieMensual({
    url: "datos/estacionalidad_mensual.csv", campo: "indice_ocupacion",
    titulo: "Ocupación (media anual = 100)", formato: ".0f"
  }),

  "g-precio": serieMensual({
    url: "datos/estacionalidad_mensual.csv", campo: "adr_media",
    titulo: "Precio medio por noche (€)", formato: ".0f",
    extras: [
      etiqueta("datum.hotel == 'Algarve' && indexof(['ago','nov'], datum.mes) >= 0", "adr_media", "format(datum.adr_media, '.0f') + ' €'"),
      etiqueta("datum.hotel == 'Algarve' && datum.mes == 'sep'", "adr_media", "format(datum.adr_media, '.0f') + ' €'", 4, 10, "left"),
      etiqueta("datum.hotel == 'Lisboa' && indexof(['ene','ago'], datum.mes) >= 0", "adr_media", "format(datum.adr_media, '.0f') + ' €'"),
      nombreFinal("adr_media")
    ]
  }),

  "g-lleno": serieMensual({
    url: "datos/precio_hotel_lleno.csv", campo: "adr_media",
    titulo: "Precio medio con el hotel casi lleno (€)", formato: ".0f",
    filtro: "datum.noches_llenas >= 10",
    extras: [
      etiqueta("datum.hotel == 'Algarve' && indexof(['may','ago'], datum.mes) >= 0", "adr_media", "format(datum.adr_media, '.0f') + ' €'"),
      etiqueta("datum.hotel == 'Lisboa' && datum.mes == 'may'", "adr_media", "format(datum.adr_media, '.0f') + ' €'")
    ]
  }),

  "g-controles": {
    $schema: "https://vega.github.io/schema/vega-lite/v5.json",
    width: "container", height: { step: 26 }, padding: { top: 24 },
    data: { url: "datos/controles_precio.csv" },
    encoding: {
      y: { field: "control", type: "nominal", sort: null, title: null,
           axis: { labelLimit: 340, labelFontWeight: { condition: { test: "datum.value == 'Todas las noches'", value: "bold" }, value: "normal" },
                   ticks: false, domain: false, grid: false } }
    },
    layer: [
      { mark: { type: "rule", color: "#d0d7de", strokeWidth: 2 },
        encoding: { x: { aggregate: "min", field: "ratio", type: "quantitative", scale: { domain: [1, 4.5] } }, x2: { aggregate: "max", field: "ratio" } } },
      { mark: { type: "point", filled: true, size: 110, stroke: "white", strokeWidth: 2, opacity: 1 },
        encoding: {
          x: { field: "ratio", type: "quantitative", scale: { domain: [1, 4.5] },
               title: "Mes más caro / mes más barato", axis: { format: ".1f", labelExpr: "'×' + datum.label", grid: true } },
          color,
          tooltip: [
            { field: "control", title: "Control" }, { field: "hotel", title: "Hotel" },
            { field: "ratio", type: "quantitative", format: ".2f", title: "Ratio" },
            { field: "mes_barato", title: "Mes más barato" }, { field: "mes_caro", title: "Mes más caro" }
          ]
        } },
      { transform: [{ filter: "datum.control == 'Todas las noches'" }],
        mark: { type: "text", dy: -16, color: TEXTO_2 },
        encoding: { x: { field: "ratio", type: "quantitative" }, text: { field: "hotel" } } }
    ]
  }
};

function dispersion(ancho) {
  const w = anchoFaceta(ancho);
  const resaltado = "datum.mes == mes_sel";
  return {
    $schema: "https://vega.github.io/schema/vega-lite/v5.json",
    data: { url: "datos/ocupacion_precio_diario.csv" },
    params: [{ name: "mes_sel", value: "ago",
               bind: { input: "select", options: MESES, labels: MESES_LARGOS, name: "Mes resaltado:" } }],
    facet: facetaHotel(ancho),
    spec: {
      width: w, height: 300,
      mark: { type: "circle", size: 30 },
      encoding: {
        x: { field: "pct_max", type: "quantitative", title: "Ocupación (% del máximo)",
             scale: { zero: false }, axis: { format: ".0%" } },
        y: { field: "adr_media", type: "quantitative", title: "Precio medio de la noche (€)" },
        color: { condition: { test: resaltado, field: "hotel", type: "nominal", scale: COLOR, legend: null }, value: "#d0d7de" },
        opacity: { condition: { test: resaltado, value: 0.95 }, value: 0.55 },
        order: { condition: { test: resaltado, value: 1 }, value: 0 },
        tooltip: [
          { field: "noche", type: "temporal", format: "%e %b %Y", title: "Noche" },
          { field: "ocupadas", type: "quantitative", title: "Habitaciones ocupadas" },
          { field: "pct_max", type: "quantitative", format: ".0%", title: "% del máximo" },
          { field: "adr_media", type: "quantitative", format: ".0f", title: "Precio medio (€)" }
        ]
      }
    },
    resolve: { scale: { y: "shared" } }
  };
}

// ---- Origen del huésped (colores propios, distintos de los de los hoteles)
const ORIGEN = {
  domain: ["Portugal", "España", "Otros extranjeros"],
  barras: ["#009E73", "#CC79A7", "#D0D7DE"],   // «otros» en gris claro: es el fondo de la escena
  lineas: ["#009E73", "#CC79A7", "#8C959F"]
};
const renombraOrigen = { calculate: "datum.origen == 'Resto de extranjeros' ? 'Otros extranjeros' : datum.origen", as: "origen" };
// En pantallas estrechas los dos paneles van uno encima del otro
const ESTRECHO = 560;
const anchoFaceta = ancho => ancho < ESTRECHO ? Math.max(200, ancho - 70) : Math.max(220, Math.floor((ancho - 110) / 2));
const facetaHotel = ancho => ancho < ESTRECHO
  ? { row: { field: "hotel", type: "nominal", sort: ["Algarve", "Lisboa"], title: null,
             header: { labelAngle: 0, labelOrient: "top", labelAnchor: "start", labelAlign: "left" } } }
  : { column: { field: "hotel", type: "nominal", sort: ["Algarve", "Lisboa"], title: null } };

function origen(ancho) {
  return {
    $schema: "https://vega.github.io/schema/vega-lite/v5.json",
    data: { url: "datos/origen_mensual.csv" },
    transform: [renombraOrigen,
      { calculate: "indexof(['Portugal','España','Otros extranjeros'], datum.origen)", as: "orden" },
      { stack: "pct_noches", groupby: ["hotel", "mes"], sort: [{ field: "orden", order: "ascending" }], as: ["y0", "y1"] },
      { calculate: "(datum.y0 + datum.y1) / 2", as: "ymedio" }],
    facet: facetaHotel(ancho),
    spec: {
      width: anchoFaceta(ancho), height: 260,
      layer: [
        { mark: { type: "bar", stroke: "white", strokeWidth: 1.5, cornerRadius: 1 },
          encoding: {
            x: ejeMes,
            y: { field: "y0", type: "quantitative", title: "% de noches ocupadas", scale: { domain: [0, 100] } },
            y2: { field: "y1" },
            color: { field: "origen", type: "nominal", scale: { domain: ORIGEN.domain, range: ORIGEN.barras }, legend: null },
            tooltip: [
              { field: "mes", title: "Mes" }, { field: "origen", title: "Origen" },
              { field: "pct_noches", type: "quantitative", format: ".0f", title: "% de noches" },
              { field: "adr_media", type: "quantitative", format: ".0f", title: "Precio medio (€)" }
            ]
          } },
        { transform: [{ filter: "datum.mes == 'ago' && datum.origen != 'Otros extranjeros' && datum.pct_noches >= 8" }],
          mark: { type: "text", color: "white", fontWeight: "bold", fontSize: 11 },
          encoding: { x: ejeMes, y: { field: "ymedio", type: "quantitative" },
                      text: { field: "pct_noches", type: "quantitative", format: ".0f" } } }
      ]
    }
  };
}

function antelacion() {
  const orden = ["0-14 días", "15-60 días", "61-120 días", "más de 120 días"];
  return {
    $schema: "https://vega.github.io/schema/vega-lite/v5.json",
    width: "container", height: 280, padding: { right: 70, top: 10 },
    data: { url: "datos/agosto_antelacion.csv" },
    encoding: {
      x: { field: "antelacion", type: "ordinal", title: "Días de antelación de la reserva", sort: orden,
           axis: { labelAngle: 0, grid: false, labelExpr: "replace(replace(datum.label, ' días', ''), 'más de ', '>')" } },
      y: { field: "adr_mediana", type: "quantitative", title: "Precio mediano en agosto (€)", scale: { zero: false, domain: [80, 200] } },
      color
    },
    layer: [
      { mark: { type: "line", strokeWidth: 2 } },
      { mark: { type: "point", filled: true, size: 70, stroke: "white", strokeWidth: 2, opacity: 1 },
        encoding: { tooltip: [
          { field: "hotel", title: "Hotel" }, { field: "antelacion", title: "Antelación" },
          { field: "adr_mediana", type: "quantitative", format: ".0f", title: "Precio mediano (€)" },
          { field: "noches_mediana", type: "quantitative", format: ".0f", title: "Noches (mediana)" },
          { field: "reservas", type: "quantitative", title: "Reservas" }
        ] } },
      { transform: [{ filter: "datum.antelacion == '0-14 días' || datum.antelacion == 'más de 120 días'" }],
        mark: { type: "text", dy: -14, fontWeight: "bold" },
        encoding: { text: { field: "adr_mediana", type: "quantitative", format: ".0f" } } },
      { transform: [{ filter: "datum.antelacion == 'más de 120 días'" }],
        mark: { type: "text", align: "left", dx: 12, fontWeight: "bold" },
        encoding: { text: { field: "hotel" } } }
    ]
  };
}

// ---- Tablas accesibles (alternativa a cada gráfico)
async function leer(url) {
  const texto = await (await fetch(url)).text();
  return vega.read(texto, { type: "csv", parse: "auto" });
}
const num = (v, d = 0) => v == null || Number.isNaN(v) ? "–" : v.toLocaleString("es-ES", { minimumFractionDigits: d, maximumFractionDigits: d });
function tabla(id, cabecera, filas) {
  document.getElementById(id).innerHTML =
    `<table><thead><tr>${cabecera.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>` +
    filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join("")}</tr>`).join("") + "</tbody></table>";
}
const porMes = (datos, hotel, mes) => datos.find(d => d.hotel === hotel && d.mes === mes) || {};

async function tablas() {
  const m = await leer("datos/estacionalidad_mensual.csv");
  tabla("t-ocupacion", ["Mes", "Algarve (índice)", "Lisboa (índice)", "Algarve (hab./noche)", "Lisboa (hab./noche)"],
    MESES.map(k => [k, num(porMes(m, "Algarve", k).indice_ocupacion), num(porMes(m, "Lisboa", k).indice_ocupacion),
                    num(porMes(m, "Algarve", k).ocupadas_media), num(porMes(m, "Lisboa", k).ocupadas_media)]));
  tabla("t-precio", ["Mes", "Algarve (€)", "Lisboa (€)"],
    MESES.map(k => [k, num(porMes(m, "Algarve", k).adr_media), num(porMes(m, "Lisboa", k).adr_media)]));
  const l = await leer("datos/precio_hotel_lleno.csv");
  tabla("t-lleno", ["Mes", "Algarve: noches llenas", "Algarve (€)", "Lisboa: noches llenas", "Lisboa (€)"],
    MESES.map(k => [k, num(porMes(l, "Algarve", k).noches_llenas), num(porMes(l, "Algarve", k).adr_media),
                    num(porMes(l, "Lisboa", k).noches_llenas), num(porMes(l, "Lisboa", k).adr_media)]));
  const c = await leer("datos/controles_precio.csv");
  const controles = [...new Set(c.map(d => d.control))];
  tabla("t-controles", ["Control", "Algarve", "Lisboa"],
    controles.map(k => [k, "×" + num(c.find(d => d.control === k && d.hotel === "Algarve").ratio, 2),
                           "×" + num(c.find(d => d.control === k && d.hotel === "Lisboa").ratio, 2)]));
  const o = await leer("datos/origen_mensual.csv");
  const pct = (h, k, ori) => num((o.find(d => d.hotel === h && d.mes === k && d.origen === ori) || {}).pct_noches);
  tabla("t-origen", ["Mes", "Algarve: Portugal", "España", "Otros", "Lisboa: Portugal", "España", "Otros"],
    MESES.map(k => [k, ...["Algarve", "Lisboa"].flatMap(h =>
      ["Portugal", "España", "Resto de extranjeros"].map(ori => pct(h, k, ori) + " %"))]));
  const a = await leer("datos/agosto_antelacion.csv");
  const ao = await leer("datos/antelacion_origen.csv");
  const pctAnt = (h, ori, ant) => num((ao.find(d => d.hotel === h && d.origen === ori && d.antelacion === ant) || {}).pct_reservas);
  tabla("t-antelacion", ["Hotel", "Antelación", "Precio mediano (€)", "Noches (mediana)", "Reservas",
                         "% de las reservas de Portugal", "España", "Otros extranjeros"],
    a.map(d => [d.hotel, d.antelacion, num(d.adr_mediana), num(d.noches_mediana), num(d.reservas),
                ...["Portugal", "España", "Resto de extranjeros"].map(ori => pctAnt(d.hotel, ori, d.antelacion) + " %")]));
}

// ---- Arranque
for (const [id, spec] of Object.entries(graficos)) vegaEmbed("#" + id, spec, OPCIONES);
// Los gráficos con dos paneles (uno por hotel) necesitan el ancho en píxeles
const facetados = { "g-dispersion": dispersion, "g-origen": origen };
vegaEmbed("#g-antelacion", antelacion(), OPCIONES);
const anchos = {};
function pintaFacetados(forzar) {
  for (const [id, crear] of Object.entries(facetados)) {
    const el = document.getElementById(id);
    if (forzar || Math.abs(el.clientWidth - anchos[id]) > 40) {
      anchos[id] = el.clientWidth;
      vegaEmbed(el, crear(anchos[id]), OPCIONES);
    }
  }
}
pintaFacetados(true);
window.addEventListener("resize", () => pintaFacetados(false));
tablas();

// Paso activo en la barra de navegación
const enlaces = [...document.querySelectorAll(".pasos a")];
const observador = new IntersectionObserver(entradas => {
  entradas.filter(e => e.isIntersecting).forEach(e =>
    enlaces.forEach(a => a.classList.toggle("activo", a.getAttribute("href") === "#" + e.target.id)));
}, { rootMargin: "-40% 0px -55% 0px" });
document.querySelectorAll("main section").forEach(s => observador.observe(s));
