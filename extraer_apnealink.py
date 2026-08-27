"""
Extractor de informes ApneaLink (ResMed) → base de datos.

Lee el PDF que genera el equipo de poligrafía y devuelve un diccionario
con todas las variables del estudio, listo para escribirse en la base.

Uso:  python extraer_apnealink.py archivo.pdf [archivo2.pdf ...]
"""

import re
import sys
import json
import pdfplumber


# ---------------------------------------------------------------------------
# PRIVACIDAD
# Los informes traen nombre y fecha de nacimiento del paciente. Por defecto
# NO se extraen: la base se vincula por ID de estudio contra el expediente
# del consultorio, que es donde esa información debe vivir.
# Cambiar a True solo si el sistema corre dentro de la infraestructura del
# consultorio y existe un convenio de tratamiento de datos firmado.
# ---------------------------------------------------------------------------

INCLUIR_IDENTIFICACION = False


# ---------------------------------------------------------------------------
# AYUDANTES
# Cada función busca un patrón dentro del texto del PDF y devuelve el valor.
# Si no lo encuentra devuelve None: nunca inventa un dato.
# ---------------------------------------------------------------------------

def buscar(texto, patron, grupo=1, tipo=str):
    """Busca 'patron' en el texto. Devuelve None si no aparece."""
    m = re.search(patron, texto)
    if not m:
        return None
    valor = m.group(grupo).strip()
    if tipo is float:
        try:
            return float(valor.replace(",", "."))
        except ValueError:
            return None
    if tipo is int:
        try:
            return int(valor)
        except ValueError:
            return None
    return valor


def horas(txt):
    """Convierte '5 h 47 min.' a 5.78 horas decimales."""
    if not txt:
        return None
    m = re.search(r"(\d+)\s*h\s*(\d+)\s*min", txt)
    if not m:
        return None
    return round(int(m.group(1)) + int(m.group(2)) / 60, 2)


# ---------------------------------------------------------------------------
# EXTRACCIÓN
# ---------------------------------------------------------------------------

def extraer(ruta_pdf):
    with pdfplumber.open(ruta_pdf) as pdf:
        texto = "\n".join((p.extract_text() or "") for p in pdf.pages)

    d = {"archivo_origen": ruta_pdf.split("/")[-1]}

    # --- Identificación del paciente -------------------------------------
    # Solo se extrae si INCLUIR_IDENTIFICACION está activado (ver arriba).
    if INCLUIR_IDENTIFICACION:
        # El nombre viene partido en dos renglones porque el PDF tiene dos columnas.
        nombres = re.findall(r"Nombre:\s*([A-ZÁÉÍÓÚÑ ]+?)(?:\s{2,}|\s*ID paciente|\s*Fecha de nac|$)",
                             texto)
        d["nombre_paciente"] = " ".join(n.strip() for n in nombres[:2]).strip() or None
        d["fecha_nacimiento"] = buscar(texto, r"Fecha de nac\.?:\s*([\d/]+)")

    # --- Datos antropométricos -------------------------------------------
    d["talla_cm"] = buscar(texto, r"Altura:\s*([\d.]+)\s*cm", tipo=float)
    d["peso_kg"] = buscar(texto, r"Peso:\s*([\d.]+)\s*kg", tipo=float)
    d["imc"] = buscar(texto, r"IMC:\s*([\d.]+)", tipo=float)

    # --- Fechas y tiempos --------------------------------------------------
    d["fecha_informe"] = buscar(texto, r"Fecha del informe:\s*([\d/]+)")
    d["hora_informe"] = buscar(texto, r"Informe de [\d/]+\s+([\d:]+\s*[ap]\.?\s*m)")
    d["fecha_registro"] = buscar(texto, r"Fecha del registro:\s*([\d/]+)")

    # 'Duración' aparece dos veces en el mismo renglón: registro y evaluación.
    dur = re.search(r"Duración:\s*(\d+\s*h\s*\d+\s*min\.?)\s*Duración:\s*(\d+\s*h\s*\d+\s*min\.?)",
                    texto)
    if dur:
        d["duracion_registro_h"] = horas(dur.group(1))
        d["duracion_evaluacion_h"] = horas(dur.group(2))

    ini = re.search(r"Inicio:\s*([\d:]+\s*[ap]\.?\s*m)\.?\s*\.?\s*Inicio:\s*([\d:]+\s*[ap]\.?\s*m)", texto)
    if ini:
        d["inicio_registro"], d["inicio_evaluacion"] = ini.group(1), ini.group(2)
    fin = re.search(r"Fin:\s*([\d:]+\s*[ap]\.?\s*m)\.?\s*\.?\s*Fin:\s*([\d:]+\s*[ap]\.?\s*m)", texto)
    if fin:
        d["fin_registro"], d["fin_evaluacion"] = fin.group(1), fin.group(2)

    d["periodo_eval_flujo_h"] = horas(buscar(texto, r"evaluación de flujo:\s*([^/]+)"))
    d["periodo_eval_spo2_h"] = horas(buscar(texto, r"evaluación de SpO2:\s*([^)]+)"))

    # --- Índices respiratorios --------------------------------------------
    d["iah"] = buscar(texto, r"IAH\*?:\s*([\d.]+)", tipo=float)
    d["ir"] = buscar(texto, r"IR\*?:\s*([\d.]+)", tipo=float)
    d["indice_apneas"] = buscar(texto, r"Índice de apneas:\s*([\d.]+)", tipo=float)
    d["iai"] = buscar(texto, r"ÍAI:\s*([\d.]+)", tipo=float)
    d["iao"] = buscar(texto, r"ÍAO:\s*([\d.]+)", tipo=float)
    d["iac"] = buscar(texto, r"ÍAC:\s*([\d.]+)", tipo=float)
    d["iam"] = buscar(texto, r"ÍAM:\s*([\d.]+)", tipo=float)
    d["indice_hipopnea"] = buscar(texto, r"Índice de hipopnea:\s*([\d.]+)", tipo=float)
    d["ido"] = buscar(texto, r"Oxígeno\*?:\s*\n?\s*([\d.]+)", tipo=float) \
        or buscar(texto, r"Desaturación de\s*([\d.]+)", tipo=float)

    # --- Conteo de eventos --------------------------------------------------
    d["apneas_total"] = buscar(texto, r"Apneas:\s*(\d+)", tipo=int)
    d["apneas_indeterminadas"] = buscar(texto, r"Apneas indeterminadas:\s*(\d+)", tipo=int)
    d["apneas_obstructivas"] = buscar(texto, r"Apneas obstructivas:\s*(\d+)", tipo=int)
    d["apneas_centrales"] = buscar(texto, r"Apneas centrales:\s*(\d+)", tipo=int)
    d["apneas_mixtas"] = buscar(texto, r"Apneas mixtas:\s*(\d+)", tipo=int)
    d["hipopneas"] = buscar(texto, r"Hipopneas:\s*(\d+)", tipo=int)
    d["eventos_ronquido"] = buscar(texto, r"Eventos de ronquidos:\s*(\d+)", tipo=int)
    d["num_desaturaciones"] = buscar(texto, r"desaturaciones:\s*(\d+)", tipo=int)

    # --- Limitación de flujo -------------------------------------------------
    d["pct_lim_flujo_sin_ronquido"] = buscar(texto, r"%\s*lim\.\s*Flujo Res sin Ron \(Lf\):\s*([\d.]+)", tipo=float)
    d["pct_lim_flujo_con_ronquido"] = buscar(texto, r"%\s*lim\.\s*Flujo Res con Ron \(LR\):\s*([\d.]+)", tipo=float)
    d["lim_flujo_sin_ronquido_n"] = buscar(texto, r"Lim\.\s*Flujo Res sin Ron \(Lf\):\s*(\d+)", tipo=int)
    d["lim_flujo_con_ronquido_n"] = buscar(texto, r"Lim\.\s*flujo Res con Ron \(LR\):\s*(\d+)", tipo=int)

    # --- Saturación ----------------------------------------------------------
    d["saturacion_promedio"] = buscar(texto, r"Saturación promedio:\s*(\d+)", tipo=int)
    d["desaturacion_menor"] = buscar(texto, r"Desaturación menor:\s*(\d+)", tipo=int)
    d["saturacion_mas_baja"] = buscar(texto, r"Saturación más baja:\s*(\d+)", tipo=int)
    d["saturacion_basal"] = buscar(texto, r"Saturación basal:\s*(\d+)", tipo=int)

    # Minutos y porcentaje por debajo de cada umbral.
    for umbral in (90, 88, 85, 80):
        m = re.search(rf"Saturación <=\s*{umbral}%\s*:\s*(\d+)\s*min\.\s*\((\d+)%\)", texto)
        if m:
            d[f"sat_menor_{umbral}_min"] = int(m.group(1))
            d[f"sat_menor_{umbral}_pct"] = int(m.group(2))

    # --- Pulso y respiración -------------------------------------------------
    d["respiraciones_por_min"] = buscar(texto, r"respiraciones por minuto \[rpm\]:\s*([\d.]+)", tipo=float)
    d["respiraciones_total"] = buscar(texto, r"Respiraciones:\s*(\d+)", tipo=int)
    d["fc_minima"] = buscar(texto, r"pulso mínima:\s*(\d+)", tipo=int)
    d["fc_maxima"] = buscar(texto, r"pulso máxima:\s*(\d+)", tipo=int)
    d["fc_promedio"] = buscar(texto, r"pulso promedio:\s*(\d+)", tipo=int)
    # El renglón viene partido: "Proporción de períodos CSR en el 0 0%" / "período de análisis:"
    d["proporcion_csr_pct"] = buscar(texto, r"períodos CSR en el\s*(\d+)\s+\d+%", tipo=int)

    # --- Metadatos del equipo ------------------------------------------------
    d["estado_analisis"] = buscar(texto, r"Estado del análisis:\s*(.+)")
    d["parametros_analisis"] = buscar(texto, r"Parámetros de análisis utilizados[^\n]*\n(.+)")
    d["version_firmware"] = buscar(texto, r"firmware:\s*(\S+)")
    d["version_software"] = buscar(texto, r"software:\s*([\d.]+)")

    # --- Cálculo derivado ----------------------------------------------------
    # La clasificación no viene en el PDF: la calcula el sistema según el IAH.
    if d["iah"] is not None:
        iah = d["iah"]
        d["clasificacion_iah"] = ("Normal" if iah < 5 else
                                  "Leve" if iah < 15 else
                                  "Moderada" if iah < 30 else "Severa")

    return d


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    rutas = sys.argv[1:]
    if not rutas:
        print(__doc__)
        sys.exit(1)

    for ruta in rutas:
        datos = extraer(ruta)
        llenos = sum(1 for v in datos.values() if v is not None)
        print(f"\n{'='*62}\n{datos['archivo_origen']}")
        print(f"{llenos} de {len(datos)} campos extraídos\n{'='*62}")
        for k, v in datos.items():
            print(f"  {k:32} {v}")
        with open(ruta.replace(".pdf", "_extraido.json"), "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
