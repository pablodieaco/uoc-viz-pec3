"""Gráficos de exploración de las preguntas A, B y C (PEC3).

No son los gráficos de la historia final: sirven para mirar los datos y decidir.
Título = pregunta; subtítulo = observación calculada aquí, nunca escrita a mano.
Salida: salidas/graficos/*.png y salidas/graficos/index.html
Uso: python src/graficos_exploracion.py
"""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import vl_convert as vlc

import explorar_preguntas as ep

CARPETA = Path(__file__).resolve().parent.parent / "salidas" / "graficos"
MESES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
HOTELES = {ep.LISBOA: "Lisboa", ep.ALGARVE: "Algarve"}
# Okabe-Ito: distinguible con daltonismo, sin rojo-verde
COLOR_ORIGEN = alt.Scale(domain=["Portugal", "España", "Resto de extranjeros"],
                         range=["#0072B2", "#E69F00", "#8C8C8C"])
COLOR_PRT_EXT = alt.Scale(domain=["Portugal", "Extranjeros"], range=["#0072B2", "#8C8C8C"])
COLOR_HOTEL = alt.Scale(domain=["Lisboa", "Algarve"], range=["#0072B2", "#E69F00"])
ANCHO = 560


def titulo(pregunta, observacion):
    return alt.TitleParams(pregunta, subtitle=observacion, anchor="start", fontSize=16,
                           subtitleFontSize=12, subtitleColor="#555")


def preparar(x):
    x = x.copy()
    x["hotel_es"] = x.hotel.map(HOTELES)
    x["mes_es"] = x.mes.cat.codes.map(dict(enumerate(MESES_ES)))
    return x


# ---------- A · ¿Lisboa para quién? ----------
def graficos_a(x, x_sin_dup):
    ok = x[(x.hotel == ep.LISBOA) & (x.is_canceled == 0) & (x.origen != "Desconocido")]
    peso = ok.groupby("mes_es", observed=True).origen.apply(lambda s: 100 * (s == "Portugal").mean())
    peso = peso.reindex(MESES_ES).rename("pct").reset_index()
    media = 100 * (ok.origen == "Portugal").mean()
    minimo = peso.loc[peso.pct.idxmin()]
    barras = alt.Chart(peso).mark_bar(color="#0072B2").encode(
        x=alt.X("mes_es:N", sort=MESES_ES, title=None),
        y=alt.Y("pct:Q", title="% de estancias de huéspedes portugueses"),
        tooltip=[alt.Tooltip("mes_es:N", title="Mes"), alt.Tooltip("pct:Q", format=".1f", title="%")])
    regla = alt.Chart(pd.DataFrame({"m": [media]})).mark_rule(strokeDash=[4, 4]).encode(y="m:Q")
    a1 = (barras + regla).properties(width=ANCHO, title=titulo(
        "¿Cuántos huéspedes del hotel de Lisboa son portugueses?",
        f"{media:.0f} de cada 100 estancias de media (línea); mínimo en {minimo.mes_es} "
        f"({minimo.pct:.0f} %). Solo reservas no canceladas."))

    pareja = ok[(ok.adults == 2) & (ok.children == 0)].copy()
    pareja["grupo"] = pareja.origen.where(pareja.origen == "Portugal", "Extranjeros")
    precio = pareja.groupby(["mes_es", "grupo"], observed=True).adr.median().rename("adr").reset_index()
    ancho = precio.pivot(index="mes_es", columns="grupo", values="adr")
    meses_mas = int((ancho.Extranjeros > ancho.Portugal).sum())
    a2 = alt.Chart(precio).mark_line(point=True).encode(
        x=alt.X("mes_es:N", sort=MESES_ES, title=None),
        y=alt.Y("adr:Q", title="Tarifa mediana por noche (€)", scale=alt.Scale(zero=False)),
        color=alt.Color("grupo:N", scale=COLOR_PRT_EXT, title=None),
        tooltip=["mes_es:N", "grupo:N", alt.Tooltip("adr:Q", format=".1f", title="€/noche")],
    ).properties(width=ANCHO, title=titulo(
        "¿Pagan más los extranjeros que los portugueses en Lisboa?",
        f"Parejas sin niños, mismo mes: los extranjeros pagan más en {meses_mas} de 12 meses."))

    filas = []
    for version, datos in [("Con duplicados (como el .R)", x), ("Sin duplicados", x_sin_dup)]:
        lis = datos[(datos.hotel == ep.LISBOA) & (datos.origen != "Desconocido")]
        for grupo, sub in lis.groupby(lis.origen.eq("Portugal").map({True: "Portugal", False: "Extranjeros"})):
            filas.append({"version": version, "grupo": grupo, "tasa": 100 * sub.is_canceled.mean()})
    canc = pd.DataFrame(filas)
    prt = canc[canc.grupo == "Portugal"].set_index("version").tasa
    base = alt.Chart(canc).encode(
        y=alt.Y("grupo:N", title=None),
        x=alt.X("tasa:Q", title="% de reservas canceladas", scale=alt.Scale(domain=[0, 75])))
    a3 = (base.mark_line(color="#bbb").encode(detail="grupo:N")
          + base.mark_point(filled=True, size=120).encode(
              shape=alt.Shape("version:N", title=None),
              color=alt.Color("grupo:N", scale=COLOR_PRT_EXT, legend=None),
              tooltip=["version:N", "grupo:N", alt.Tooltip("tasa:Q", format=".1f")])
          ).properties(width=ANCHO, height=120, title=titulo(
              "¿Cancelan tanto los portugueses o es un efecto de los datos?",
              f"Lisboa. Portugal pasa del {prt.iloc[0]:.0f} % al {prt.iloc[1]:.0f} % al quitar filas "
              "idénticas; el hotel no suele conocer la nacionalidad hasta el check-in (paper)."))
    return {"a1_peso_portugueses": a1, "a2_precio_parejas": a2, "a3_cancelacion_duplicados": a3}


# ---------- B · Estacionalidad ----------
def graficos_b(noches):
    noches = noches[noches.noche.between(*ep.VENTANA)].copy()
    noches["hotel_es"] = noches.hotel.map(HOTELES)
    por_dia = noches.groupby(["hotel_es", "noche"]).agg(ocupadas=("adr", "size"), adr=("adr", "mean")).reset_index()
    por_dia["mes_es"] = por_dia.noche.dt.month.map(lambda m: MESES_ES[m - 1])

    # Media por noche dentro de cada mes: neutraliza que jul/ago salgan en 3 años
    mensual = por_dia.groupby(["hotel_es", "mes_es"]).agg(ocupadas=("ocupadas", "mean"), adr=("adr", "mean")).reset_index()
    mensual["indice"] = 100 * mensual.ocupadas / mensual.groupby("hotel_es").ocupadas.transform("mean")
    ratio = mensual.groupby("hotel_es").ocupadas.agg(lambda s: s.max() / s.min())
    b1 = alt.Chart(mensual).mark_line(point=True).encode(
        x=alt.X("mes_es:N", sort=MESES_ES, title=None),
        y=alt.Y("indice:Q", title="Noches ocupadas (media anual = 100)"),
        color=alt.Color("hotel_es:N", scale=COLOR_HOTEL, title=None),
        tooltip=["hotel_es:N", "mes_es:N", alt.Tooltip("ocupadas:Q", format=".0f", title="habitaciones/noche"),
                 alt.Tooltip("indice:Q", format=".0f")],
    ).properties(width=ANCHO, title=titulo(
        "¿Es el Algarve más estacional que Lisboa?",
        f"Mes más lleno / más vacío: Algarve ×{ratio['Algarve']:.1f}, Lisboa ×{ratio['Lisboa']:.1f}. "
        "Sep 2015-ago 2017. Ojo: la ocupación tiene techo (habitaciones del hotel)."))

    caro = mensual.loc[mensual.groupby("hotel_es").adr.idxmax()].set_index("hotel_es")
    barato = mensual.loc[mensual.groupby("hotel_es").adr.idxmin()].set_index("hotel_es")
    b2 = alt.Chart(mensual).mark_line(point=True).encode(
        x=alt.X("mes_es:N", sort=MESES_ES, title=None),
        y=alt.Y("adr:Q", title="Tarifa media por noche ocupada (€)"),
        color=alt.Color("hotel_es:N", scale=COLOR_HOTEL, title=None),
        tooltip=["hotel_es:N", "mes_es:N", alt.Tooltip("adr:Q", format=".1f", title="€")],
    ).properties(width=ANCHO, title=titulo(
        "¿Se ve mejor la temporada en el precio que en la ocupación?",
        f"Algarve: de {barato.adr['Algarve']:.0f} € ({barato.mes_es['Algarve']}) a {caro.adr['Algarve']:.0f} € "
        f"({caro.mes_es['Algarve']}); Lisboa: de {barato.adr['Lisboa']:.0f} € a {caro.adr['Lisboa']:.0f} €. Sep 2015-ago 2017."))

    junio = por_dia[(por_dia.hotel_es == "Lisboa") & (por_dia.noche.dt.month == 6)].copy()
    junio["anio"] = junio.noche.dt.year.astype(str)
    junio["dia"] = junio.noche.dt.day
    junio = junio[junio.anio.isin(["2016", "2017"])]
    fiesta = junio[junio.dia.isin([12, 13])].groupby("anio").ocupadas.mean()
    media_junio = junio.groupby("anio").ocupadas.mean()
    dias = {a: "-".join(junio[(junio.anio == a) & junio.dia.isin([12, 13])].noche.dt.day_of_week
                        .map(lambda d: ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"][d]))
            for a in ["2016", "2017"]}
    franja = alt.Chart(pd.DataFrame({"d0": [11.5], "d1": [13.5]})).mark_rect(color="#E69F00", opacity=0.2).encode(
        x="d0:Q", x2="d1:Q")
    lineas = alt.Chart(junio).mark_line(point=True).encode(
        x=alt.X("dia:Q", title="Día de junio", scale=alt.Scale(domain=[1, 30])),
        y=alt.Y("ocupadas:Q", title="Habitaciones ocupadas"),
        strokeDash=alt.StrokeDash("anio:N", title=None),
        color=alt.value("#0072B2"),
        tooltip=["anio:N", "dia:Q", "ocupadas:Q", alt.Tooltip("adr:Q", format=".1f", title="€ medio")])
    b3 = (franja + lineas).properties(width=ANCHO, title=titulo(
        "¿Se llena el hotel de Lisboa en Santo António (12-13 de junio)?",
        f"Noches de fiesta frente a la media de junio: 2016 ({dias['2016']}) {fiesta['2016']:.0f} vs "
        f"{media_junio['2016']:.0f}; 2017 ({dias['2017']}) {fiesta['2017']:.0f} vs {media_junio['2017']:.0f} habitaciones."))
    return {"b1_estacionalidad_ocupacion": b1, "b2_estacionalidad_precio": b2, "b3_santo_antonio": b3}


# ---------- C · Españoles ----------
def graficos_c(x):
    ok = x[(x.is_canceled == 0) & (x.origen != "Desconocido")].copy()
    ok["llega_vie_sab"] = ok.llegada.dt.day_of_week.isin([4, 5])
    metricas = {
        "€ por persona y noche (mediana)": ok.groupby(["hotel_es", "origen"]).adr_persona.median(),
        "Noches por estancia (media)": ok.groupby(["hotel_es", "origen"]).noches.mean(),
        "€ por estancia (mediana)": ok.groupby(["hotel_es", "origen"]).gasto_estancia.median(),
        "% que llega viernes o sábado": 100 * ok.groupby(["hotel_es", "origen"]).llega_vie_sab.mean(),
    }
    largo = pd.concat({k: v for k, v in metricas.items()}, names=["metrica"]).rename("valor").reset_index()
    orden = ["España", "Portugal", "Resto de extranjeros"]
    alg = largo[largo.hotel_es == "Algarve"].pivot(index="metrica", columns="origen", values="valor")
    c1 = alt.Chart(largo).mark_bar().encode(
        x=alt.X("valor:Q", title=None),
        y=alt.Y("origen:N", sort=orden, title=None),
        color=alt.Color("origen:N", scale=COLOR_ORIGEN, legend=None),
        tooltip=["hotel_es:N", "origen:N", "metrica:N", alt.Tooltip("valor:Q", format=".1f")],
    ).properties(width=230, height=80).facet(
        row=alt.Row("metrica:N", title=None, header=alt.Header(labelAngle=0, labelAlign="left", labelFontSize=12),
                    sort=list(metricas)),
        column=alt.Column("hotel_es:N", title=None, header=alt.Header(labelFontSize=13)),
    ).resolve_scale(x="independent").properties(title=titulo(
        "¿Gastamos menos los españoles?",
        f"Algarve: por noche y persona, España {alg.loc['€ por persona y noche (mediana)', 'España']:.0f} € vs "
        f"{alg.loc['€ por persona y noche (mediana)', 'Resto de extranjeros']:.0f} € del resto; por estancia, "
        f"{alg.loc['€ por estancia (mediana)', 'España']:.0f} € vs {alg.loc['€ por estancia (mediana)', 'Resto de extranjeros']:.0f} €. "
        "Depende de la medida."))

    alg_ok = ok[ok.hotel_es == "Algarve"].copy()
    alg_ok["noches_tramo"] = alg_ok.noches.clip(upper=11).map(lambda n: "11+" if n == 11 else str(n))
    dist = alg_ok.groupby("origen").noches_tramo.value_counts(normalize=True).mul(100).rename("pct").reset_index()
    tramos = [str(n) for n in range(1, 11)] + ["11+"]
    corta = alg_ok.groupby("origen").noches.apply(lambda s: 100 * (s <= 3).mean())
    c2 = alt.Chart(dist).mark_line(point=True).encode(
        x=alt.X("noches_tramo:N", sort=tramos, title="Noches de la estancia"),
        y=alt.Y("pct:Q", title="% de estancias"),
        color=alt.Color("origen:N", scale=COLOR_ORIGEN, title=None),
        tooltip=["origen:N", "noches_tramo:N", alt.Tooltip("pct:Q", format=".1f")],
    ).properties(width=ANCHO, title=titulo(
        "¿Cuánto se queda cada uno en el Algarve?",
        f"Estancias de 3 noches o menos: España {corta['España']:.0f} %, Portugal {corta['Portugal']:.0f} %, "
        f"resto de extranjeros {corta['Resto de extranjeros']:.0f} %."))
    return {"c1_espanoles_comparativa": c1, "c2_noches_algarve": c2}


def guardar(graficos):
    CARPETA.mkdir(parents=True, exist_ok=True)
    bloques = []
    for nombre, g in graficos.items():
        g = g.configure_view(stroke=None).configure_axis(labelFontSize=11, titleFontSize=12) \
            .configure_axisX(labelAngle=0)
        spec = g.to_dict()
        (CARPETA / f"{nombre}.png").write_bytes(vlc.vegalite_to_png(spec, scale=2))
        bloques.append(f'<h2 id="{nombre}">{nombre}</h2><div id="v_{nombre}"></div>'
                       f'<script>vegaEmbed("#v_{nombre}", {json.dumps(spec)}, {{actions:false}});</script>')
        print("Guardado", nombre)
    html = ("<!doctype html><meta charset='utf-8'><title>PEC3 · gráficos de exploración</title>"
            "<script src='https://cdn.jsdelivr.net/npm/vega@5'></script>"
            "<script src='https://cdn.jsdelivr.net/npm/vega-lite@5'></script>"
            "<script src='https://cdn.jsdelivr.net/npm/vega-embed@6'></script>"
            "<style>body{font-family:system-ui;max-width:900px;margin:2rem auto;padding:0 1rem}"
            "h2{font-size:12px;color:#999;font-weight:normal;margin-top:3rem}</style>"
            "<h1>PEC3 · gráficos de exploración</h1><p>Observaciones, no conclusiones. "
            "Datos: hotel_bookings.csv con la limpieza del .R; reservas no canceladas salvo en A3.</p>"
            + "".join(bloques))
    (CARPETA / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    alt.data_transformers.disable_max_rows()
    reservas = preparar(ep.cargar_limpio())
    ep.QUITAR_DUPLICADOS = True
    sin_dup = preparar(ep.cargar_limpio())
    ep.QUITAR_DUPLICADOS = False
    graficos = {}
    graficos.update(graficos_a(reservas, sin_dup))
    graficos.update(graficos_b(ep.noches_ocupadas(reservas)))
    graficos.update(graficos_c(reservas))
    guardar(graficos)
