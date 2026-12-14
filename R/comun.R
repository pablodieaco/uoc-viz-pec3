# Funciones comunes de la PEC3 (hotel bookings). Se carga desde los notebooks con
#   source("../R/comun.R")
# Reproduce la limpieza de hotel_bookings.R (Minguillón) y añade columnas derivadas.

suppressPackageStartupMessages({
  library(tidyverse)
  library(lubridate)
})

RUTA_DATOS <- "../data/raw/hotel_bookings.csv"
MESES_ES <- c("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
HOTELES <- c("City Hotel" = "Lisboa", "Resort Hotel" = "Algarve")
# El hotel de Lisboa casi no tiene datos en jul-ago 2015 (32 hab./noche en julio
# frente a más de 200 en 2016-2017). Para estacionalidad se usan dos ciclos
# completos: cada mes aparece exactamente dos veces.
VENTANA <- as.Date(c("2015-09-01", "2017-08-31"))

# Okabe-Ito: distinguible con daltonismo, sin pareja rojo-verde
COLOR_HOTEL <- c(Lisboa = "#0072B2", Algarve = "#E69F00")
COLOR_ORIGEN <- c(Portugal = "#0072B2", "España" = "#E69F00", "Resto de extranjeros" = "#8C8C8C")

tema_pec <- function() {
  theme_minimal(base_size = 12) +
    theme(plot.title = element_text(face = "bold"),
          plot.subtitle = element_text(colour = "#555555"),
          plot.title.position = "plot",
          panel.grid.minor = element_blank(),
          legend.position = "top")
}

# Lee el CSV y aplica los filtros del notebook .R, en el mismo orden.
cargar_limpio <- function(ruta = RUTA_DATOS, quitar_duplicados = FALSE, informar = TRUE) {
  x <- read.csv(ruta, stringsAsFactors = FALSE)
  n <- c(original = nrow(x))
  if (quitar_duplicados) {
    x <- distinct(x)
    n["sin_duplicados"] <- nrow(x)
  }
  x <- x[x$adults < 5, ]
  x$children[is.na(x$children)] <- 0
  x <- x[x$children < 5 & x$babies < 5, ]
  x <- x[x$adr > 0 & x$adr < 1000, ]
  x <- x[(x$stays_in_week_nights + x$stays_in_weekend_nights) > 0 &
           (x$adults + x$children + x$babies) > 0, ]
  n["tras_limpieza"] <- nrow(x)

  x$country[x$country == "CN"] <- "CHN"
  x$country[x$country == "TMP"] <- "TLS"
  x$country[x$country == "NULL"] <- NA

  x <- x %>%
    mutate(
      hotel_es = unname(HOTELES[hotel]),
      noches = stays_in_week_nights + stays_in_weekend_nights,
      personas = adults + children,                      # los bebés no ocupan plaza
      adr_persona = if_else(personas > 0, adr / personas, NA_real_),
      gasto_estancia = adr * noches,
      llegada = make_date(arrival_date_year, match(arrival_date_month, month.name),
                          arrival_date_day_of_month),
      mes = factor(MESES_ES[month(llegada)], levels = MESES_ES),
      origen = case_when(is.na(country) ~ "Desconocido",
                         country == "PRT" ~ "Portugal",
                         country == "ESP" ~ "España",
                         TRUE ~ "Resto de extranjeros")
    )
  if (informar) print(n)
  x
}

# Una fila por noche dormida (solo reservas no canceladas), dentro de la ventana.
noches_ocupadas <- function(x, ventana = VENTANA) {
  x %>%
    filter(is_canceled == 0) %>%
    select(hotel_es, adr, adr_persona, origen, llegada, noches, personas, adults, children, babies, meal,
           reserved_room_type, market_segment, customer_type, lead_time) %>%
    uncount(noches, .remove = FALSE, .id = "k") %>%
    mutate(noche = llegada + k - 1,
           mes = factor(MESES_ES[month(noche)], levels = MESES_ES)) %>%
    filter(between(noche, ventana[1], ventana[2]))
}

# Mes más caro / mes más barato de una medida de precio, por hotel.
amplitud <- function(noches, columna = "adr", resumen = mean) {
  noches %>%
    group_by(hotel_es, mes) %>%
    summarise(v = resumen(.data[[columna]], na.rm = TRUE), .groups = "drop") %>%
    group_by(hotel_es) %>%
    summarise(ratio = max(v) / min(v),
              mes_barato = as.character(mes[which.min(v)]),
              mes_caro = as.character(mes[which.max(v)]),
              .groups = "drop")
}
