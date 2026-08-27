"""
==============================================================================
EXTRACTOR DE INFORMES APNEALINK  ->  EXCEL
Mentora 360(R)
==============================================================================

QUE HACE
    Lee uno o varios PDF de informes ApneaLink (ResMed) y vuelca todas las
    variables numericas a un archivo Excel, una fila por informe.

POR QUE FUNCIONA SIN OCR
    El PDF de ApneaLink es un PDF *digital*: el texto ya esta adentro del
    archivo. No es una imagen escaneada. Por eso se lee directo y la
    precision es practicamente total.

COMO SE USA
    1) Poner los PDF en una carpeta.
    2) Ajustar CARPETA_PDF y ARCHIVO_SALIDA abajo.
    3) Ejecutar:   python extraer_apnealink.py

REQUISITOS (instalar una sola vez)
    pip install pdfplumber openpyxl
==============================================================================
"""

import os
import re
import glob
import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


# =============================================================================
# CONFIGURACION  -- lo unico que normalmente hay que tocar
# =============================================================================

CARPETA_PDF     = "./pdfs"                    # carpeta donde estan los PDF
ARCHIVO_SALIDA  = "./apnealink_extraido.xlsx" # Excel que se va a generar
INCLUIR_NOMBRE  = False   # False = no extrae nombre del paciente (recomendado)


# =============================================================================
# PASO 1 - FUNCION AUXILIAR: buscar un numero dentro del texto
# =============================================================================

def buscar_numero(texto, patron):
    """
    Busca un patron en el texto y devuelve el primer numero que encuentre.

    'patron' es una expresion regular. El parentesis ( ) marca la parte
    que queremos capturar.

    Ejemplo:
        texto  = "IAH*: 1.4 < 5 / h"
        patron = r"IAH\\*:\\s*([\\d.]+)"
        resultado -> 1.4

    Devuelve None si no lo encuentra, para que la celda quede vacia
    en lugar de inventar un valor.
    """
    resultado = re.search(patron, texto)
    if not resultado:
        return None
    valor = resultado.group(1).replace(",", ".")
    try:
        return float(valor)
    except ValueError:
        return None


def buscar_texto(texto, patron):
    """Igual que la anterior, pero devuelve texto en lugar de numero."""
    resultado = re.search(patron, texto)
    return resultado.group(1).strip() if resultado else None


def duracion_a_minutos(cadena):
    """
    Convierte '5 h 47 min.' a 347 (minutos).
    Sirve para poder ordenar y promediar despues en Excel.
    """
    if not cadena:
        return None
    horas = re.search(r"(\d+)\s*h", cadena)
    mins  = re.search(r"(\d+)\s*min", cadena)
    total = 0
    if horas:
        total += int(horas.group(1)) * 60
    if mins:
        total += int(mins.group(1))
    return total if total > 0 else None


# =============================================================================
# PASO 2 - LEER UN PDF Y SACAR TODAS LAS VARIABLES
# =============================================================================

def extraer_informe(ruta_pdf):
    """
    Abre un PDF, lee su texto y devuelve un diccionario con las variables.
    Un diccionario es como una fila: {'IAH': 1.4, 'IR': 3.1, ...}
    """

    # --- 2.1 Abrir el PDF y juntar el texto de todas sus paginas ---
    with pdfplumber.open(ruta_pdf) as pdf:
        texto = ""
        for pagina in pdf.pages:
            contenido = pagina.extract_text()
            if contenido:
                texto += contenido + "\n"

    # --- 2.2 Empezar la fila con el nombre del archivo (para rastrear) ---
    fila = {"ARCHIVO": os.path.basename(ruta_pdf)}

    # --- 2.3 Fechas y estado del analisis ---
    fila["FECHA_REGISTRO"] = buscar_texto(texto, r"Fecha del registro:\s*([\d/]+)")
    fila["FECHA_INFORME"]  = buscar_texto(texto, r"Fecha del informe:\s*([\d/]+)")
    fila["ESTADO_ANALISIS"] = buscar_texto(texto, r"Estado del an[aá]lisis:\s*(.+)")

    # --- 2.4 Duraciones (la linea trae dos: registro y evaluacion) ---
    # El PDF pone ambas en la misma linea:
    #   "Duración: 5 h 47 min. Duración: 2 h 51 min."
    # findall devuelve las dos: la 1a es el registro, la 2a la evaluacion.
    duraciones = re.findall(r"Duraci[oó]n:\s*(\d+\s*h\s*\d+\s*min)", texto)
    if len(duraciones) >= 1:
        fila["DURACION_REG_MIN"] = duracion_a_minutos(duraciones[0])
    if len(duraciones) >= 2:
        fila["DURACION_EVAL_MIN"] = duracion_a_minutos(duraciones[1])

    # --- 2.5 Datos antropometricos ---
    fila["ALTURA_CM"] = buscar_numero(texto, r"Altura:\s*([\d.]+)\s*cm")
    fila["PESO_KG"]   = buscar_numero(texto, r"Peso:\s*([\d.]+)\s*kg")
    fila["IMC"]       = buscar_numero(texto, r"IMC:\s*([\d.]+)")

    # --- 2.6 INDICES PRINCIPALES ---
    # Nota: en el PDF la linea es "IAH*: 1.4 < 5 / h ..."
    # El \* escapa el asterisco porque en regex * significa otra cosa.
    fila["IAH"]           = buscar_numero(texto, r"IAH\*?:\s*([\d.]+)")
    fila["IR"]            = buscar_numero(texto, r"IR\*?:\s*([\d.]+)")
    fila["IND_APNEAS"]    = buscar_numero(texto, r"[ÍI]ndice de apneas:\s*([\d.]+)")
    fila["IAI"]           = buscar_numero(texto, r"[ÍI]AI:\s*([\d.]+)")
    fila["IAO"]           = buscar_numero(texto, r"[ÍI]AO:\s*([\d.]+)")
    fila["IAC"]           = buscar_numero(texto, r"[ÍI]AC:\s*([\d.]+)")
    fila["IAM"]           = buscar_numero(texto, r"[ÍI]AM:\s*([\d.]+)")
    fila["IND_HIPOPNEA"]  = buscar_numero(texto, r"[ÍI]ndice de hipopnea:\s*([\d.]+)")
    fila["IDO"]           = buscar_numero(texto, r"IDO [ÍI]ndice de Desaturaci[oó]n de\s+([\d.]+)")

    # --- 2.7 CONTEOS DE EVENTOS ---
    fila["APNEAS_TOT"]    = buscar_numero(texto, r"Apneas:\s*(\d+)")
    fila["APNEAS_OBSTR"]  = buscar_numero(texto, r"Apneas obstructivas:\s*(\d+)")
    fila["APNEAS_CENTR"]  = buscar_numero(texto, r"Apneas centrales:\s*(\d+)")
    fila["APNEAS_MIXTAS"] = buscar_numero(texto, r"Apneas mixtas:\s*(\d+)")
    fila["HIPOPNEAS"]     = buscar_numero(texto, r"Hipopneas:\s*(\d+)")
    fila["RONQUIDOS"]     = buscar_numero(texto, r"Eventos de ronquidos:\s*(\d+)")
    fila["DESATURACIONES"] = buscar_numero(texto, r"desaturaciones:\s*(\d+)")
    fila["RESPIRACIONES"] = buscar_numero(texto, r"Respiraciones:\s*(\d+)")
    fila["RPM"]           = buscar_numero(texto, r"\[rpm\]:\s*([\d.]+)")

    # --- 2.8 SATURACION DE OXIGENO ---
    fila["SAT_PROMEDIO"]  = buscar_numero(texto, r"Saturaci[oó]n promedio:\s*(\d+)")
    fila["SAT_MAS_BAJA"]  = buscar_numero(texto, r"Saturaci[oó]n m[aá]s baja:\s*(\d+)")
    fila["SAT_BASAL"]     = buscar_numero(texto, r"Saturaci[oó]n basal:\s*(\d+)")
    fila["DESAT_MENOR"]   = buscar_numero(texto, r"Desaturaci[oó]n menor:\s*(\d+)")
    fila["MIN_SAT_90"]    = buscar_numero(texto, r"Saturaci[oó]n <= 90% :\s*(\d+)\s*min")
    fila["MIN_SAT_85"]    = buscar_numero(texto, r"Saturaci[oó]n <= 85% :\s*(\d+)\s*min")
    fila["MIN_SAT_80"]    = buscar_numero(texto, r"Saturaci[oó]n <= 80% :\s*(\d+)\s*min")

    # --- 2.9 PULSO ---
    fila["PULSO_MIN"]  = buscar_numero(texto, r"pulso m[ií]nima:\s*(\d+)")
    fila["PULSO_MAX"]  = buscar_numero(texto, r"pulso m[aá]xima:\s*(\d+)")
    fila["PULSO_PROM"] = buscar_numero(texto, r"pulso promedio:\s*(\d+)")

    # --- 2.10 LIMITACION DE FLUJO ---
    fila["LF_PCT"] = buscar_numero(texto, r"sin Ron \(Lf\):\s*(\d+)")
    fila["LR_PCT"] = buscar_numero(texto, r"con Ron \(LR\):\s*(\d+)")

    # --- 2.11 Nombre del paciente: solo si se activa expresamente ---
    if INCLUIR_NOMBRE:
        fila["PACIENTE"] = buscar_texto(texto, r"Paciente:\s*(.+)")

    # --- 2.12 Control de calidad: cuantos campos quedaron vacios ---
    vacios = sum(1 for k, v in fila.items() if v is None and k != "ARCHIVO")
    fila["CAMPOS_VACIOS"] = vacios
    fila["REVISAR"] = "SI" if vacios > 3 else "No"

    return fila


# =============================================================================
# PASO 3 - RECORRER TODOS LOS PDF Y ESCRIBIR EL EXCEL
# =============================================================================

def main():
    # --- 3.1 Buscar todos los PDF de la carpeta ---
    patron_busqueda = os.path.join(CARPETA_PDF, "*.pdf")
    archivos = sorted(glob.glob(patron_busqueda))

    if not archivos:
        print(f"No se encontraron PDF en: {CARPETA_PDF}")
        print("Revisa que la ruta sea correcta y que los archivos terminen en .pdf")
        return

    print(f"Se encontraron {len(archivos)} archivo(s).\n")

    # --- 3.2 Procesar uno por uno ---
    filas = []
    for ruta in archivos:
        try:
            fila = extraer_informe(ruta)
            filas.append(fila)
            estado = "revisar" if fila["REVISAR"] == "SI" else "ok"
            print(f"  [{estado}] {os.path.basename(ruta)}  ->  IAH = {fila.get('IAH')}")
        except Exception as error:
            # Si un PDF falla, se registra y el proceso continua con los demas
            print(f"  [ERROR] {os.path.basename(ruta)}: {error}")
            filas.append({"ARCHIVO": os.path.basename(ruta),
                          "REVISAR": "SI",
                          "ERROR": str(error)})

    # --- 3.3 Armar la lista de columnas (unimos las llaves de todas las filas) ---
    columnas = []
    for fila in filas:
        for llave in fila:
            if llave not in columnas:
                columnas.append(llave)

    # --- 3.4 Crear el Excel ---
    wb = Workbook()
    ws = wb.active
    ws.title = "ApneaLink"

    # Encabezados con formato
    for i, nombre_col in enumerate(columnas, start=1):
        celda = ws.cell(row=1, column=i, value=nombre_col)
        celda.font = Font(bold=True, color="FFFFFF", size=9)
        celda.fill = PatternFill("solid", fgColor="15243F")
        celda.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[celda.column_letter].width = max(11, len(nombre_col) + 2)

    # Datos
    for f, fila in enumerate(filas, start=2):
        for c, nombre_col in enumerate(columnas, start=1):
            ws.cell(row=f, column=c, value=fila.get(nombre_col))

    ws.freeze_panes = "B2"   # deja fija la primera fila y la primera columna
    wb.save(ARCHIVO_SALIDA)

    # --- 3.5 Resumen final ---
    por_revisar = sum(1 for f in filas if f.get("REVISAR") == "SI")
    print(f"\nListo: {ARCHIVO_SALIDA}")
    print(f"   Informes procesados: {len(filas)}")
    print(f"   Marcados para revisar: {por_revisar}")


# Esta linea hace que main() se ejecute solo si corres el archivo directamente
if __name__ == "__main__":
    main()
