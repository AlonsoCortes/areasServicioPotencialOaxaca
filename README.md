# Áreas de Servicio Potencial · ZM de Oaxaca

Visor web (MapLibre GL JS) de la capa **Áreas de Servicio Potencial (IASP)** del Plan Maestro de Movilidad de la Zona Metropolitana de Oaxaca: un índice multicriterio sobre malla hexagonal que identifica las zonas con mayor concentración de demanda potencial de transporte.

## Estructura

```
datos/areasServicioPotencial_AlonsoCortes_2026.gpkg   capa fuente (EPSG:4326)
scripts/gpkg_a_geojson.py                              GPKG -> GeoJSON compacto para la web
docs/index.html                                        visor (GitHub Pages sirve /docs)
docs/data/asp.geojson                                  datos generados
```

## Actualizar los datos

Tras modificar la capa en QGIS, regenera el GeoJSON (solo requiere Python 3, sin GDAL):

```
python scripts/gpkg_a_geojson.py
```

El script renombra los campos, redondea las coordenadas a 5 decimales (~1 m), calcula el umbral del decil superior de `ind_asp` sobre las celdas válidas (percentil 90, nearest-rank) y marca esas celdas con `prioritaria = 1`.

| Campo GPKG | Campo web | Descripción |
|---|---|---|
| `PobTotal20` | `pob` | Población total 2020 |
| `desn_pob` | `dens_pob` | Densidad de población (hab/ha) |
| `conteo_UeE` / `dens_ueEsp` | `uee` / `dens_uee` | UE especializadas y su densidad (ue/ha) |
| `ue_conteo` / `ue_perOcu` | `ue` / `ue_perocu` | UE totales y su población ocupada |
| `UeEspec_po` | `uee_perocu` | Población ocupada en UE especializadas |
| `n_desn_pob`, `n_dens_ueE`, `n_ue_perOc`, `n_UeEspec_` | `q_*` | Quintiles (1–5) de cada variable |
| `ind_asp` | `ind_asp` | Índice ASP (0–5) |

## Ver localmente

```
cd docs
python -m http.server 8000
```

y abre <http://localhost:8000>.

## Publicar en GitHub Pages

En el repositorio: **Settings → Pages → Build and deployment → Source: Deploy from a branch**, rama `main`, carpeta `/docs`.

## Método

Suma lineal ponderada de cuatro variables normalizadas por quintiles (calculados solo sobre celdas válidas): densidad de población (0.40), densidad de UE especializadas (0.25), población ocupada en UE (0.20) y población ocupada en UE especializadas (0.15). Las UE especializadas son atractores de viaje metropolitanos del DENUE por subsector SCIAN (611; 621, 622, 624; 711–713; 521, 522; 481, 482, 485; 812, 813; 931, 932), excluyendo comercio al por menor (46) y restaurantes y bares (722).

Fuentes: INEGI, Censo de Población y Vivienda 2020; INEGI, DENUE. Mapa base © OpenStreetMap, © CARTO.
