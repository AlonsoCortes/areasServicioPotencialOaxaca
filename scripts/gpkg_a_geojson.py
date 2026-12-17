"""Convierte la capa ASP (GeoPackage) a un GeoJSON compacto para el visor web.

Uso:  python scripts/gpkg_a_geojson.py
Solo usa la biblioteca estándar de Python (lee el GPKG como SQLite y decodifica WKB).
"""
import json
import math
import sqlite3
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
GPKG = RAIZ / "datos" / "areasServicioPotencial_AlonsoCortes_2026.gpkg"
SALIDA = RAIZ / "docs" / "data" / "asp.geojson"
TABLA = "areasserviciopotencial_alonsocortes_2026"
DEC = 5  # ~1 m de precisión

# campo original -> nombre en el GeoJSON, decimales
CAMPOS = {
    "id": ("id", 0),
    "conteo_man": ("manzanas", 0),
    "PobTotal20": ("pob", 0),
    "desn_pob": ("dens_pob", 2),
    "ue_conteo": ("ue", 0),
    "ue_perOcu": ("ue_perocu", 0),
    "conteo_UeE": ("uee", 0),
    "UeEspec_po": ("uee_perocu", 0),
    "dens_ueEsp": ("dens_uee", 3),
    "n_desn_pob": ("q_dens_pob", 0),
    "n_dens_ueE": ("q_dens_uee", 0),
    "n_ue_perOc": ("q_ue_perocu", 0),
    "n_UeEspec_": ("q_uee_perocu", 0),
    "ind_asp": ("ind_asp", 2),
}


def leer_wkb(buf, off=0):
    """Devuelve (tipo, coords, nuevo_offset) para Polygon / MultiPolygon WKB."""
    le = buf[off] == 1
    e = "<" if le else ">"
    tipo = struct.unpack_from(e + "I", buf, off + 1)[0] % 1000
    off += 5
    if tipo == 3:
        (nr,) = struct.unpack_from(e + "I", buf, off); off += 4
        anillos = []
        for _ in range(nr):
            (n,) = struct.unpack_from(e + "I", buf, off); off += 4
            pts = struct.unpack_from(e + "d" * (2 * n), buf, off); off += 16 * n
            anillos.append([[round(pts[i], DEC), round(pts[i + 1], DEC)] for i in range(0, 2 * n, 2)])
        return "Polygon", anillos, off
    if tipo == 6:
        (np_,) = struct.unpack_from(e + "I", buf, off); off += 4
        polis = []
        for _ in range(np_):
            _, c, off = leer_wkb(buf, off)
            polis.append(c)
        return "MultiPolygon", polis, off
    raise ValueError(f"Tipo WKB no soportado: {tipo}")


def gpkg_geom(blob):
    flags = blob[3]
    env = (flags >> 1) & 0b111
    tam_env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
    tipo, coords, _ = leer_wkb(blob, 8 + tam_env)
    if tipo == "MultiPolygon" and len(coords) == 1:
        return {"type": "Polygon", "coordinates": coords[0]}
    return {"type": tipo, "coordinates": coords}


def main():
    con = sqlite3.connect(GPKG)
    cols = ", ".join(f'"{c}"' for c in CAMPOS)
    filas = con.execute(f'SELECT geom, {cols} FROM "{TABLA}"').fetchall()

    validos = sorted(r[-1] for r in filas if r[-1] is not None)
    # Umbral del decil superior (percentil 90, método nearest-rank)
    umbral = validos[math.ceil(0.9 * len(validos)) - 1]

    feats = []
    for geom, *vals in filas:
        props = {}
        for (_, (nuevo, dec)), v in zip(CAMPOS.items(), vals):
            if v is None:
                continue
            props[nuevo] = int(round(v)) if dec == 0 else round(v, dec)
        if "ind_asp" in props:
            props["prioritaria"] = 1 if props["ind_asp"] >= umbral else 0
        feats.append({"type": "Feature", "properties": props, "geometry": gpkg_geom(geom)})

    xs = [p[0] for f in feats for p in f["geometry"]["coordinates"][0]]
    ys = [p[1] for f in feats for p in f["geometry"]["coordinates"][0]]
    salida = {
        "type": "FeatureCollection",
        "metadata": {
            "celdas": len(feats),
            "celdas_validas": len(validos),
            "umbral_decil_superior": round(umbral, 2),
            "celdas_prioritarias": sum(1 for v in validos if v >= umbral),
            "pob_total": int(sum(f["properties"].get("pob", 0) for f in feats)),
            "bbox": [min(xs), min(ys), max(xs), max(ys)],
        },
        "features": feats,
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(salida, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(json.dumps(salida["metadata"], indent=2), f"\n{SALIDA} ({SALIDA.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
