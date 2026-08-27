"""
Carga los estudios extraídos del PDF a la base de datos.

Simula lo que hará el sistema completo: toma cada informe, lo empareja
con un estudio pendiente y escribe el renglón en la hoja 02_Poligrafia.

Uso:  python cargar_a_base.py base.xlsx informe1.pdf informe2.pdf
"""

import sys
from openpyxl import load_workbook
from extraer_apnealink import extraer

# Qué campo del PDF va en qué encabezado de la base.
MAPA = {
    "Fecha del registro": "fecha_registro",
    "Hora inicio registro": "inicio_registro",
    "Hora fin registro": "fin_registro",
    "Duración registro (h)": "duracion_registro_h",
    "Hora inicio evaluación": "inicio_evaluacion",
    "Hora fin evaluación": "fin_evaluacion",
    "Duración evaluación (h)": "duracion_evaluacion_h",
    "Periodo eval. flujo (h)": "periodo_eval_flujo_h",
    "Periodo eval. SpO2 (h)": "periodo_eval_spo2_h",
    "Fecha del informe": "fecha_informe",
    "Estado del análisis": "estado_analisis",
    "Versión firmware": "version_firmware",
    "Versión software": "version_software",
    "Talla (cm)": "talla_cm",
    "Peso (kg)": "peso_kg",
    "IAH (/h)": "iah",
    "IR": "ir",
    "Índice de apneas (/h)": "indice_apneas",
    "IAI": "iai", "IAO": "iao", "IAC": "iac", "IAM": "iam",
    "Índice de hipopnea (/h)": "indice_hipopnea",
    "% lim. flujo sin ronquido (Lf)": "pct_lim_flujo_sin_ronquido",
    "% lim. flujo con ronquido (LR)": "pct_lim_flujo_con_ronquido",
    "Lim. flujo sin ronquido (n)": "lim_flujo_sin_ronquido_n",
    "Lim. flujo con ronquido (n)": "lim_flujo_con_ronquido_n",
    "Apneas (n)": "apneas_total",
    "Apneas indeterminadas (n)": "apneas_indeterminadas",
    "Apneas obstructivas (n)": "apneas_obstructivas",
    "Apneas centrales (n)": "apneas_centrales",
    "Apneas mixtas (n)": "apneas_mixtas",
    "Hipopneas (n)": "hipopneas",
    "Eventos de ronquido (n)": "eventos_ronquido",
    "IDO (/h)": "ido",
    "N.º de desaturaciones": "num_desaturaciones",
    "Saturación promedio (%)": "saturacion_promedio",
    "Desaturación menor (%)": "desaturacion_menor",
    "Saturación más baja (%)": "saturacion_mas_baja",
    "Saturación basal (%)": "saturacion_basal",
    "Sat ≤90% (min)": "sat_menor_90_min", "Sat ≤90% (%)": "sat_menor_90_pct",
    "Sat ≤88% (min)": "sat_menor_88_min", "Sat ≤88% (%)": "sat_menor_88_pct",
    "Sat ≤85% (min)": "sat_menor_85_min", "Sat ≤85% (%)": "sat_menor_85_pct",
    "Sat ≤80% (min)": "sat_menor_80_min", "Sat ≤80% (%)": "sat_menor_80_pct",
    "Respiraciones por minuto (prom.)": "respiraciones_por_min",
    "Respiraciones (n)": "respiraciones_total",
    "FC mínima (bpm)": "fc_minima",
    "FC máxima (bpm)": "fc_maxima",
    "FC promedio (bpm)": "fc_promedio",
    "Proporción CSR (%)": "proporcion_csr_pct",
    "Parámetros de análisis utilizados": "parametros_analisis",
    "Archivo PDF (ruta/enlace)": "archivo_origen",
}


def cargar(ruta_base, rutas_pdf):
    wb = load_workbook(ruta_base)
    hoja = wb["02_Poligrafia"]

    # Ubicar cada encabezado por su nombre, no por su posición.
    cols = {hoja.cell(row=1, column=c).value: c
            for c in range(1, hoja.max_column + 1)}

    # Primer renglón libre (la fila 2 trae el ejemplo, se sobrescribe).
    fila = 2

    for ruta in rutas_pdf:
        d = extraer(ruta)

        # Identificación: el sistema real busca entre estudios pendientes.
        hoja.cell(row=fila, column=cols["ID_Estudio"], value=f"EST-{fila-1:04d}")
        hoja.cell(row=fila, column=cols["ID_Paciente"], value="PAC-0001")
        hoja.cell(row=fila, column=cols["Estatus del estudio"], value="Recibido")
        hoja.cell(row=fila, column=cols["Tipo de estudio"],
                  value="Poligrafía respiratoria tipo 3")

        escritos = 0
        for encabezado, campo in MAPA.items():
            if encabezado in cols and d.get(campo) is not None:
                hoja.cell(row=fila, column=cols[encabezado], value=d[campo])
                escritos += 1

        print(f"  {ruta.split('/')[-1]:52} → fila {fila}, {escritos} campos")
        fila += 1

    salida = ruta_base.replace(".xlsx", "_DEMO.xlsx")
    wb.save(salida)
    print(f"\nBase generada: {salida}")
    return salida


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    print("Cargando estudios a la base...\n")
    cargar(sys.argv[1], sys.argv[2:])
