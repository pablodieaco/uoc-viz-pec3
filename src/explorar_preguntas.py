"""Primera exploración de las preguntas A, B y C de la PEC3 (hotel bookings).

Aplica la misma limpieza que hotel_bookings.R y saca las cifras que sustentan
(o no) cada hipótesis. Solo imprime: los gráficos vendrán después.
Uso: python src/explorar_preguntas.py
"""
from pathlib import Path

import pandas as pd

RUTA_DATOS = Path(__file__).resolve().parent.parent / "data" / "raw" / "hotel_bookings.csv"
MESES = ["January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"]
LISBOA, ALGARVE = "City Hotel", "Resort Hotel"
SANTO_ANTONIO = ["06-12", "06-13"]  # noche grande: 12 al 13 de junio
# Hay ~32.000 filas idénticas (sin ID de reserva no se sabe si son grupos o
# repeticiones). Poner True para comprobar si las conclusiones aguantan sin ellas.
QUITAR_DUPLICADOS = False
# El hotel de Lisboa casi no tiene datos en jul-ago 2015 (32 hab./noche en julio
# frente a >200 en 2016-2017). Para estacionalidad: dos ciclos completos, cada mes dos veces.
VENTANA = ("2015-09-01", "2017-08-31")


def cargar_limpio():
    """Lee el CSV y aplica los filtros del notebook .R, en el mismo orden."""
    x = pd.read_csv(RUTA_DATOS)
    print("Filas originales:", len(x))
    if QUITAR_DUPLICADOS:
        x = x.drop_duplicates()
        print("Sin duplicados:", len(x))
    x = x[x.adults < 5]
    x["children"] = x.children.fillna(0)
    x = x[(x.children < 5) & (x.babies < 5)]
    x = x[(x.adr > 0) & (x.adr < 1000)]
    noches = x.stays_in_week_nights + x.stays_in_weekend_nights
    x = x[(noches > 0) & (x.adults + x.children + x.babies > 0)].copy()
    print("Filas tras la limpieza del .R:", len(x))

    x["country"] = x.country.replace({"CN": "CHN", "TMP": "TLS", "NULL": pd.NA})
    x["noches"] = x.stays_in_week_nights + x.stays_in_weekend_nights
    x["personas"] = x.adults + x.children  # los bebés no ocupan plaza
    x["adr_persona"] = x.adr / x.personas
    x["gasto_estancia"] = x.adr * x.noches
    x["llegada"] = pd.to_datetime(
        x.arrival_date_year.astype(str) + "-" + x.arrival_date_month + "-"
        + x.arrival_date_day_of_month.astype(str), format="%Y-%B-%d")
    x["mes"] = pd.Categorical(x.arrival_date_month, MESES, ordered=True)
    x["origen"] = "Resto de extranjeros"
    x.loc[x.country == "PRT", "origen"] = "Portugal"
    x.loc[x.country == "ESP", "origen"] = "España"
    x.loc[x.country.isna(), "origen"] = "Desconocido"
    return x


def noches_ocupadas(x):
    """Una fila por noche dormida (solo reservas no canceladas)."""
    ok = x[x.is_canceled == 0]
    filas = ok.loc[ok.index.repeat(ok.noches), ["hotel", "adr", "origen", "llegada"]]
    filas["noche"] = filas.llegada + pd.to_timedelta(filas.groupby(level=0).cumcount(), unit="D")
    return filas


def pregunta_a(x):
    print("\n=== A · Lisboa: portugueses frente a extranjeros ===")
    lis = x[(x.hotel == LISBOA) & (x.origen != "Desconocido")]
    lis_ext = lis.origen.ne("Portugal")
    tasa = lis.assign(extranjero=lis_ext).groupby("extranjero").is_canceled.mean()
    print("Tasa de cancelación (False = Portugal):\n", tasa.round(3))
    print("Peso de Portugal en TODAS las reservas: %.1f %%" % (100 * (~lis_ext).mean()))
    ok = lis[lis.is_canceled == 0]
    print("Peso de Portugal en reservas NO canceladas: %.1f %%" % (100 * (ok.origen == "Portugal").mean()))

    peso = ok.groupby("mes", observed=True).origen.apply(lambda s: (s == "Portugal").mean() * 100)
    print("% de huéspedes portugueses por mes (no canceladas):\n", peso.round(1).to_string())

    # Mismo mes y mismo tamaño de grupo (2 adultos, sin niños): comparación limpia
    pareja = ok[(ok.adults == 2) & (ok.children == 0)]
    tabla = pareja.assign(grupo=pareja.origen.where(pareja.origen == "Portugal", "Extranjeros")) \
        .pivot_table(index="mes", columns="grupo", values="adr", aggfunc="median", observed=True)
    tabla["dif_%"] = 100 * (tabla["Extranjeros"] / tabla["Portugal"] - 1)
    print("ADR mediano de parejas por mes (€/noche):\n", tabla.round(1).to_string())


def pregunta_b(x, noches):
    print("\n=== B · Estacionalidad y Santo António ===")
    # Media de habitaciones ocupadas por noche en cada mes: neutraliza que
    # julio y agosto aparezcan en tres años y el resto en dos.
    noches = noches[noches.noche.between(*VENTANA)]
    por_dia = noches.groupby(["hotel", "noche"]).size().rename("ocupadas").reset_index()
    por_dia["mes"] = por_dia.noche.dt.month
    media_mes = por_dia.groupby(["hotel", "mes"]).ocupadas.mean().unstack(0)
    print("Habitaciones ocupadas por noche, media por mes (sep 2015-ago 2017):\n", media_mes.round(0).to_string())
    for hotel in [ALGARVE, LISBOA]:
        serie = media_mes[hotel]
        print(f"{hotel}: pico/valle = {serie.max() / serie.min():.2f}; "
              f"jul+ago = {100 * serie[[7, 8]].sum() / serie.sum():.1f} % de la media anual acumulada")

    print("\nReservas por mes contadas a lo bruto (sesgo de los 3 julios/agostos):")
    print(x[x.is_canceled == 0].groupby(["mes", "hotel"], observed=True).size().unstack().to_string())

    lis = por_dia[por_dia.hotel == LISBOA].copy()
    lis_adr = noches[noches.hotel == LISBOA].groupby("noche").adr.mean()
    lis["adr_medio"] = lis.noche.map(lis_adr)
    for anio in [2016, 2017]:
        junio = lis[(lis.noche.dt.year == anio) & (lis.noche.dt.month == 6)].set_index("noche")
        fiesta = junio[junio.index.strftime("%m-%d").isin(SANTO_ANTONIO)]
        print(f"\nLisboa junio {anio}: ocupación media {junio.ocupadas.mean():.0f}, "
              f"ADR medio {junio.adr_medio.mean():.1f} €")
        print("  Noches 12 y 13 de junio:", fiesta[["ocupadas", "adr_medio"]].round(1).to_dict("index"))
        print("  Top 5 noches de junio por ocupación:",
              junio.ocupadas.nlargest(5).index.strftime("%d/%m (%a)").tolist())


def pregunta_c(x):
    print("\n=== C · Los españoles ===")
    ok = x[(x.is_canceled == 0) & (x.origen != "Desconocido")].copy()
    ok["solo_finde"] = ok.stays_in_week_nights == 0
    ok["llega_vie_sab"] = ok.llegada.dt.day_of_week.isin([4, 5])
    print("Reservas no canceladas por origen y hotel:\n",
          ok.groupby(["hotel", "origen"]).size().unstack().to_string())
    resumen = ok.groupby(["hotel", "origen"]).agg(
        adr_mediano=("adr", "median"),
        adr_persona_mediano=("adr_persona", "median"),
        noches_medianas=("noches", "median"),
        gasto_estancia_mediano=("gasto_estancia", "median"),
        pct_solo_finde=("solo_finde", "mean"),
        pct_llega_vie_sab=("llega_vie_sab", "mean"),
        pct_con_ninos=("children", lambda s: (s > 0).mean()),
    )
    resumen[["pct_solo_finde", "pct_llega_vie_sab", "pct_con_ninos"]] *= 100
    print(resumen.round(1).to_string())

    # Control por temporada: diferencia de ADR por persona frente al resto de
    # extranjeros dentro de cada mes, y luego la mediana de esas diferencias.
    for hotel in [LISBOA, ALGARVE]:
        h = ok[ok.hotel == hotel].pivot_table(index="mes", columns="origen", values="adr_persona",
                                              aggfunc="median", observed=True)
        dif = 100 * (h["España"] / h["Resto de extranjeros"] - 1)
        print(f"{hotel}: España frente al resto de extranjeros, ADR/persona en el mismo mes: "
              f"mediana {dif.median():+.1f} % (rango {dif.min():+.1f} a {dif.max():+.1f})")


if __name__ == "__main__":
    reservas = cargar_limpio()
    print("Filas duplicadas exactas tras limpiar:", reservas.duplicated().sum())
    pregunta_a(reservas)
    pregunta_b(reservas, noches_ocupadas(reservas))
    pregunta_c(reservas)
