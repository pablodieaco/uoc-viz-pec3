"""¿Es junio (Santos Populares) un mes especial en el hotel de Lisboa?

Compara junio con los meses de alrededor en ocupación y precio, cada año por
separado y frente al Algarve, que sirve de control (sin Santos Populares).
Salida: imprime las cifras y guarda salidas/graficos/b4_junio_lisboa.png
Uso: python src/junio_lisboa.py
"""
from pathlib import Path

import altair as alt
import pandas as pd
import vl_convert as vlc

import explorar_preguntas as ep

CARPETA = Path(__file__).resolve().parent.parent / "salidas" / "graficos"
MESES_VER = [4, 5, 6, 7, 8]
NOMBRE_MES = {4: "abr", 5: "may", 6: "jun", 7: "jul", 8: "ago"}
HOTELES = {ep.LISBOA: "Lisboa", ep.ALGARVE: "Algarve"}


def por_noche(reservas):
    """Ocupación y precio medio de cada noche, con día de la semana."""
    noches = ep.noches_ocupadas(reservas)
    dia = noches.groupby(["hotel", "noche"]).agg(ocupadas=("adr", "size"), adr=("adr", "mean")).reset_index()
    dia["hotel"] = dia.hotel.map(HOTELES)
    dia["anio"] = dia.noche.dt.year
    dia["mes"] = dia.noche.dt.month
    dia["finde"] = dia.noche.dt.day_of_week.isin([4, 5])  # noches de viernes y sábado
    return dia


def tabla_meses(dia):
    # Mismos años con abril-agosto completos: 2016 y 2017
    sub = dia[dia.anio.isin([2016, 2017]) & dia.mes.isin(MESES_VER)]
    tabla = sub.groupby(["hotel", "anio", "mes"]).agg(ocupadas=("ocupadas", "mean"), adr=("adr", "mean")).round(1)
    print(tabla.unstack("mes").to_string())

    # Junio frente a la media de mayo y julio, por hotel y año
    print("\nJunio frente a la media de mayo y julio:")
    for (hotel, anio), g in sub.groupby(["hotel", "anio"]):
        m = g.groupby("mes")[["ocupadas", "adr"]].mean()
        vecinos = m.loc[[5, 7]].mean()
        print(f"  {hotel} {anio}: ocupación {100 * (m.loc[6, 'ocupadas'] / vecinos.ocupadas - 1):+.1f} %, "
              f"precio {100 * (m.loc[6, 'adr'] / vecinos.adr - 1):+.1f} %")

    # Mismo día de la semana: ¿la prima de junio se mantiene en laborables y en fines de semana?
    print("\nLisboa, precio medio por tipo de noche (2016-2017):")
    lis = sub[sub.hotel == "Lisboa"]
    print(lis.groupby(["finde", "mes"]).adr.mean().unstack().round(1).rename(index={False: "dom-jue", True: "vie-sáb"}).to_string())
    return sub


def grafico(sub):
    semanal = sub.assign(semana=sub.noche.dt.to_period("W").dt.start_time) \
        .groupby(["hotel", "anio", "semana"]).agg(adr=("adr", "mean"), ocupadas=("ocupadas", "mean")).reset_index()
    semanal["dia_anio"] = semanal.semana.dt.strftime("2000-%m-%d")  # mismo eje para los dos años
    semanal["anio"] = semanal.anio.astype(str)
    lis = semanal[semanal.hotel == "Lisboa"]
    junio = alt.Chart(pd.DataFrame({"a": ["2000-06-01"], "b": ["2000-06-30"]})).mark_rect(
        color="#E69F00", opacity=0.15).encode(x="a:T", x2="b:T")
    eje_x = alt.X("dia_anio:T", title=None, axis=alt.Axis(format="%b", tickCount="month"))
    precio = alt.Chart(lis).mark_line(point=True, color="#0072B2").encode(
        x=eje_x, y=alt.Y("adr:Q", title="€ por noche (media semanal)", scale=alt.Scale(zero=False)),
        strokeDash=alt.StrokeDash("anio:N", title=None),
        tooltip=["anio:N", alt.Tooltip("semana:T", title="semana del"), alt.Tooltip("adr:Q", format=".1f")])
    ocupacion = alt.Chart(lis).mark_line(point=True, color="#0072B2").encode(
        x=eje_x, y=alt.Y("ocupadas:Q", title="Habitaciones ocupadas (media)", scale=alt.Scale(zero=False)),
        strokeDash=alt.StrokeDash("anio:N", title=None),
        tooltip=["anio:N", alt.Tooltip("semana:T", title="semana del"), alt.Tooltip("ocupadas:Q", format=".0f")])

    m = sub[sub.hotel == "Lisboa"].groupby("mes")[["adr", "ocupadas"]].mean()
    pico_precio = NOMBRE_MES[int(m.adr.idxmax())]
    pico_ocup = NOMBRE_MES[int(m.ocupadas.idxmax())]
    g = alt.vconcat(
        (junio + precio).properties(width=560, height=200),
        (junio + ocupacion).properties(width=560, height=200),
    ).properties(title=alt.TitleParams(
        "¿Es junio un mes especial en el hotel de Lisboa?",
        subtitle=[f"Abril-agosto 2016 y 2017, por semanas (junio sombreado). Mes más caro: {pico_precio} "
                  f"({m.adr.max():.0f} €); junio {m.adr[6]:.0f} €.",
                  f"Mes con más ocupación: {pico_ocup}; junio {m.ocupadas[6]:.0f} frente a {m.ocupadas.max():.0f} habitaciones."],
        anchor="start", fontSize=16, subtitleFontSize=12, subtitleColor="#555"))
    g = g.configure_view(stroke=None).configure_axisX(labelAngle=0)
    CARPETA.mkdir(parents=True, exist_ok=True)
    (CARPETA / "b4_junio_lisboa.png").write_bytes(vlc.vegalite_to_png(g.to_dict(), scale=2))
    print("\nGuardado b4_junio_lisboa.png")


if __name__ == "__main__":
    dias = por_noche(ep.cargar_limpio())
    grafico(tabla_meses(dias))
