"""
Genera un informe de poligrafía FICTICIO con la misma estructura que un
informe real, para poder probar y demostrar el extractor sin usar datos
de pacientes reales.

Todos los valores son inventados.
"""

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

ANCHO, ALTO = letter
IZQ = 20 * mm
COL2 = 105 * mm


def generar(ruta, datos):
    c = canvas.Canvas(ruta, pagesize=letter)
    y = ALTO - 22 * mm

    def linea(texto, x=IZQ, dy=5.2 * mm, size=8, bold=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, y, texto)
        y -= dy

    def par(izq, der, dy=4.4 * mm, size=8):
        """Dos columnas en la misma línea, como el informe original."""
        nonlocal y
        c.setFont("Helvetica", size)
        c.drawString(IZQ, y, izq)
        if der:
            c.drawString(COL2, y, der)
        y -= dy

    # ---------- Encabezado ----------
    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(ANCHO - 20 * mm, y, "EJEMPLO")
    y -= 10 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(ANCHO / 2, y, f"Informe de {datos['fecha_informe']} 09:15 a. m.")
    y -= 4 * mm
    c.setFont("Helvetica-Oblique", 8)
    c.drawCentredString(ANCHO / 2, y, "DOCUMENTO DE PRUEBA - DATOS FICTICIOS")
    y -= 9 * mm

    # ---------- Datos del paciente (sin nombre real) ----------
    linea("Datos del paciente", bold=True, dy=5 * mm)
    par("Nombre: PACIENTE DE PRUEBA", "ID paciente: DEMO-001")
    par("Calle:", f"Fecha de nac.: {datos['nacimiento']}")
    par("Código postal, ciudad:", f"Altura: {datos['altura']} cm")
    par("Teléfono:", f"Peso: {datos['peso']} kg.")
    par("", f"IMC: {datos['imc']} kg./m²")
    y -= 4 * mm

    # ---------- Registro y evaluación ----------
    par("Registrando", "Evaluación")
    par(f"Fecha: {datos['fecha_registro']}", "")
    par(f"Inicio: {datos['inicio_reg']}", f"Inicio: {datos['inicio_eval']}")
    par(f"Fin: {datos['fin_reg']}", f"Fin: {datos['fin_eval']}")
    par(f"Duración: {datos['dur_reg']}", f"Duración: {datos['dur_eval']}")
    y -= 6 * mm

    # ---------- Análisis ----------
    linea("Análisis", bold=True, dy=5 * mm)
    par("Índices                    Normal        Resultado", "")
    y -= 1 * mm

    par(f"IAH*: {datos['iah']}   < 5 / h",
        f"Promedio de respiraciones por minuto [rpm]: {datos['rpm']}")
    par(f"IR*: {datos['ir']}   < 5", f"Respiraciones: {datos['respiraciones']}")
    par(f"Índice de apneas: {datos['ind_apneas']}   < 5 / h",
        f"Apneas: {datos['apneas']}")
    par(f"  ÍAI: {datos['iai']}", f"  Apneas indeterminadas: 0 (0%)")
    par(f"  ÍAO: {datos['iao']}", f"  Apneas obstructivas: {datos['obstr']}")
    par(f"  ÍAC: {datos['iac']}", f"  Apneas centrales: {datos['centr']}")
    par(f"  ÍAM: {datos['iam']}", f"  Apneas mixtas: {datos['mixtas']}")
    par(f"Índice de hipopnea: {datos['ind_hipo']}   < 5 / h",
        f"Hipopneas: {datos['hipopneas']}")
    par(f"% lim. Flujo Res sin Ron (Lf): {datos['lf']}   < Aprox. 60",
        f"Lim. Flujo Res sin Ron (Lf): {datos['lf_n']}")
    par(f"% lim. Flujo Res con Ron (LR): {datos['lr']}   < Aprox. 40",
        f"Lim. flujo Res con Ron (LR): {datos['lr_n']}")
    par("", f"Eventos de ronquidos: {datos['ronquidos']}")
    y -= 3 * mm

    par(f"IDO Índice de Desaturación de {datos['ido']}   < 5 / h",
        f"N.º de desaturaciones: {datos['desat']}")
    par("Oxígeno*:", "")
    par(f"Saturación promedio: {datos['sat_prom']}   94% - 98%",
        f"Saturación <= 90% : {datos['min90']} min. (62%)")
    par(f"Desaturación menor: {datos['desat_menor']}   -",
        f"Saturación <= 85% : {datos['min85']} min. (9%)")
    par(f"Saturación más baja: {datos['sat_baja']}   90% - 98%",
        f"Saturación <= 80% : {datos['min80']} min. (1%)")
    par(f"Saturación basal: {datos['sat_basal']}   %", "")
    y -= 3 * mm

    par(f"Frecuencia de pulso mínima: {datos['pulso_min']}   > 40 bpm", "")
    par(f"Frecuencia de pulso máxima: {datos['pulso_max']}   < 90 bpm", "")
    par(f"Frecuencia de pulso promedio: {datos['pulso_prom']}   bpm", "")
    y -= 4 * mm

    par("Proporción de períodos CSR en el período de análisis: 0   0%", "")
    y -= 5 * mm

    linea(f"Estado del análisis: {datos['estado']}", dy=7 * mm)

    linea("Parámetros de análisis utilizados (Predeterminado)", bold=True, size=7.5, dy=4 * mm)
    linea("Apnea [20%; 10s; 80s; 1.0s; 20%; 60%; 8%]; Hipopnea [70%; 10s; 100s; 1.0s]",
          size=7, dy=7 * mm)

    linea("Comentarios", bold=True, dy=6 * mm)

    # ---------- Pie ----------
    c.setFont("Helvetica", 7)
    c.setFillGray(0.45)
    c.drawString(IZQ, 22 * mm, "Paciente: PACIENTE DE PRUEBA")
    c.drawString(IZQ, 19 * mm, f"Fecha del registro: {datos['fecha_registro']}")
    c.drawString(IZQ, 16 * mm, f"Fecha del informe: {datos['fecha_informe']}")
    c.drawRightString(ANCHO - 20 * mm, 19 * mm, "Versión del software: 10.20")
    c.drawRightString(ANCHO - 20 * mm, 16 * mm, "Página: 1/1")
    c.drawCentredString(ANCHO / 2, 10 * mm,
                        "DOCUMENTO GENERADO PARA PRUEBAS - NO CORRESPONDE A NINGUNA PERSONA REAL")

    c.save()
    print(f"Generado: {ruta}")


# =========================================================================
# DOS EJEMPLOS: uno analizado automáticamente y otro editado manualmente,
# igual que ocurre en la operación real.
# =========================================================================

ejemplo_1 = dict(
    fecha_registro="12/03/2026", fecha_informe="12/03/2026",
    nacimiento="04/09/1968", altura=168, peso=88, imc=31.2,
    inicio_reg="11:48 p. m.", fin_reg="06:12 a. m.", dur_reg="6 h 24 min.",
    inicio_eval="12:05 a. m.", fin_eval="05:58 a. m.", dur_eval="3 h 12 min.",
    iah=18.4, ir=21.7, ind_apneas=11.2, iai=0.3, iao=9.6, iac=1.3, iam=0,
    ind_hipo=7.2, apneas=118, obstr="101 (86%)", centr="14 (12%)", mixtas="3 (2%)",
    hipopneas=76, rpm=16.4, respiraciones=3148, ronquidos=412,
    lf=34, lf_n=812, lr=12, lr_n=96,
    ido=15.8, desat=166, sat_prom=91, desat_menor=84, sat_baja=79, sat_basal=94,
    min90=148, min85=22, min80=3,
    pulso_min=52, pulso_max=118, pulso_prom=74,
    estado="Analizado automáticamente",
)

ejemplo_2 = dict(ejemplo_1)
ejemplo_2.update(
    fecha_informe="14/03/2026",
    dur_eval="5 h 51 min.",
    iah=14.9, ir=18.2, ind_apneas=9.1, iao=7.8, iac=1.1,
    estado="Editado manualmente",
)

generar("./pdfs_ejemplo/informe_ejemplo_01.pdf", ejemplo_1)
generar("./pdfs_ejemplo/informe_ejemplo_02.pdf", ejemplo_2)
