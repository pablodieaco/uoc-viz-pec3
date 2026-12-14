"""Validación del hallazgo elegido (B): la estacionalidad está en el precio, no en la ocupación.

Repite la comparación Algarve frente a Lisboa con distintos controles para ver si
se mantiene, y busca explicaciones alternativas (cambio en el tipo de cliente).
Uso: python src/validar_precio.py
"""
import pandas as pd

import explorar_preguntas as ep

HOTELES = {ep.LISBOA: "Lisboa", ep.ALGARVE: "Algarve"}
NOMBRE_MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
FAMILIA = ["hotel", "adr", "adr_persona", "reserved_room_type", "personas", "children",
           "origen", "market_segment", "customer_type", "noches", "lead_time", "llegada"]


def noches_detalle(x):
    """Una fila por noche ocupada, con los atributos de la reserva y dentro de VENTANA."""
    ok = x[x.is_canceled == 0]
    filas = ok.loc[ok.index.repeat(ok.noches), FAMILIA].copy()
    filas["noche"] = filas.llegada + pd.to_timedelta(filas.groupby(level=0).cumcount(), unit="D")
    filas = filas[filas.noche.between(*ep.VENTANA)]
    filas["hotel"] = filas.hotel.map(HOTELES)
    filas["mes"] = filas.noche.dt.month
    filas["ciclo"] = (filas.noche >= "2016-09-01").map({False: "sep15-ago16", True: "sep16-ago17"})
    return filas


def amplitud(noches, columna="adr"):
    """Mes más caro / más barato del precio medio por noche, por hotel."""
    m = noches.groupby(["hotel", "mes"])[columna].mean().unstack(0)
    return {h: (m[h].max() / m[h].min(), NOMBRE_MES[m[h].idxmax() - 1], NOMBRE_MES[m[h].idxmin() - 1])
            for h in m}


def comprobar(nombre, noches, columna="adr"):
    r = amplitud(noches, columna)
    print(f"{nombre:<48} Algarve ×{r['Algarve'][0]:.2f} ({r['Algarve'][2]}→{r['Algarve'][1]})   "
          f"Lisboa ×{r['Lisboa'][0]:.2f} ({r['Lisboa'][2]}→{r['Lisboa'][1]})")


def ocupacion(noches):
    dia = noches.groupby(["hotel", "noche"]).size().rename("ocupadas").reset_index()
    dia["mes"] = dia.noche.dt.month
    m = dia.groupby(["hotel", "mes"]).ocupadas.mean().unstack(0)
    return {h: m[h].max() / m[h].min() for h in m}


if __name__ == "__main__":
    reservas = ep.cargar_limpio()
    noches = noches_detalle(reservas)
    occ = ocupacion(noches)
    print(f"\nReferencia, ocupación mes lleno/vacío: Algarve ×{occ['Algarve']:.2f}  Lisboa ×{occ['Lisboa']:.2f}\n")
    print("Precio: mes más caro / mes más barato (media por noche ocupada)")
    comprobar("1. Todas las noches (base)", noches)
    comprobar("2. Precio por persona", noches, "adr_persona")
    comprobar("3. Solo habitación tipo A (la más común)", noches[noches.reserved_room_type == "A"])
    comprobar("4. Solo parejas sin niños", noches[(noches.personas == 2) & (noches.children == 0)])
    comprobar("5. Solo clientes Transient (individuales)", noches[noches.customer_type == "Transient"])
    comprobar("6. Solo Online TA (agencias online)", noches[noches.market_segment == "Online TA"])
    for ciclo, g in noches.groupby("ciclo"):
        comprobar(f"7. Ciclo {ciclo}", g)
    ep.QUITAR_DUPLICADOS = True
    comprobar("8. Sin filas duplicadas", noches_detalle(ep.cargar_limpio()))
    ep.QUITAR_DUPLICADOS = False
    med = noches.groupby(["hotel", "mes"]).adr.median().unstack(0)
    print(f"{'9. Mediana en vez de media':<48} Algarve ×{med.Algarve.max() / med.Algarve.min():.2f}   "
          f"Lisboa ×{med.Lisboa.max() / med.Lisboa.min():.2f}")

    print("\nExplicaciones alternativas: ¿cambia el tipo de cliente en agosto frente a noviembre?")
    for hotel in ["Algarve", "Lisboa"]:
        h = noches[(noches.hotel == hotel) & noches.mes.isin([8, 11])]
        perfil = h.groupby("mes").agg(
            pct_con_ninos=("children", lambda s: 100 * (s > 0).mean()),
            personas_media=("personas", "mean"),
            pct_hab_A=("reserved_room_type", lambda s: 100 * (s == "A").mean()),
            pct_online_TA=("market_segment", lambda s: 100 * (s == "Online TA").mean()),
            pct_grupos=("market_segment", lambda s: 100 * (s == "Groups").mean()),
            pct_portugal=("origen", lambda s: 100 * (s == "Portugal").mean()),
            antelacion_mediana=("lead_time", "median"),
            noches_media=("noches", "mean"),
        ).rename(index={8: "ago", 11: "nov"})
        print(f"\n{hotel}:\n{perfil.round(1).to_string()}")

    print("\nAlgarve: ¿la ocupación toca techo en verano? Noches con ≥ 95 % del máximo observado")
    dia = noches.groupby(["hotel", "noche"]).size().rename("ocupadas").reset_index()
    for hotel, g in dia.groupby("hotel"):
        techo = g.ocupadas.max()
        cerca = g[g.ocupadas >= 0.95 * techo].noche.dt.month.value_counts().sort_index()
        print(f"  {hotel}: máximo {techo} habitaciones; noches cerca del techo por mes:",
              {NOMBRE_MES[m - 1]: int(n) for m, n in cerca.items()})
