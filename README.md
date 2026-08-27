# Extractor de estudios clínicos → Excel

Extrae automáticamente las variables de informes de poligrafía respiratoria en PDF y las consolida en una hoja de cálculo lista para analizar.

---

## El problema

Un consultorio de neumología recibe alrededor de **300 estudios de sueño al mes** por correo electrónico, provenientes de tres fuentes distintas. Cada estudio llega en dos partes: el informe del equipo en PDF y los cuestionarios clínicos llenados a mano.

Capturar cada estudio a mano tomaba entre 10 y 15 minutos. A ese ritmo, la mayoría de los estudios nunca llegaba a registrarse: solo se capturaban los casos urgentes, y el resto se archivaba sin análisis.

El costo real no era el tiempo de captura. Era **la información que nunca se miraba**.

---

## La solución

El informe del equipo es un PDF digital: el texto ya está dentro del archivo. No requiere OCR, sino localizar cada dato por su etiqueta, porque las líneas del reporte mezclan dos columnas de información.

```python
# Busca la etiqueta y toma el número que le sigue,
# sin importar qué más haya en la misma línea
fila["IAH"] = buscar_numero(texto, r"IAH\*?:\s*([\d.]+)")
```

El script recorre una carpeta de PDF, extrae **41 variables por informe** y genera un Excel con una fila por estudio.

---

## Lo que lo hace confiable

Un sistema que procesa datos clínicos no puede inventar valores. Este marca cada fila con dos campos de control:

| Campo | Significado |
|---|---|
| `CAMPOS_VACIOS` | Cuántas variables no se encontraron |
| `REVISAR` | Marca el informe cuando faltan más de 3 |

Si un PDF no corresponde al formato esperado, se registra y el proceso continúa con los demás en lugar de detenerse o contaminar la base con datos incorrectos.

**Y no extrae nombre, domicilio ni datos de identificación del paciente.** La vinculación se hace por identificador de estudio contra el expediente del consultorio, que es donde esa información debe vivir.

---

## Variables extraídas

- **Índices respiratorios:** IAH, IR, índice de apneas, IAO, IAC, IAM, índice de hipopnea, IDO
- **Conteos:** apneas totales, obstructivas, centrales, mixtas, hipopneas, ronquidos, desaturaciones
- **Saturación:** promedio, más baja, basal, minutos bajo 90 %, 85 % y 80 %
- **Pulso:** mínimo, máximo, promedio
- **Registro:** fechas, duraciones, estado del análisis, datos antropométricos

---

## Uso

```bash
pip install pdfplumber openpyxl
```

Colocar los PDF en una carpeta, ajustar la configuración al inicio del script y ejecutar:

```bash
python extraer_apnealink.py
```

```
Se encontraron 2 archivo(s).

  [ok] informe_01.pdf  ->  IAH = 1.4
  [ok] informe_02.pdf  ->  IAH = 0.7

Listo: ./apnealink_extraido.xlsx
   Informes procesados: 2
   Marcados para revisar: 0
```

---

## Resultado

En pruebas con informes reales: **41 variables extraídas, cero campos vacíos, cero errores.**

El sistema también detectó algo que la captura manual no distinguía: dos informes del mismo registro con resultados distintos, uno analizado automáticamente y otro editado por el especialista. Sin esa distinción, la base de datos habría mezclado ambas versiones.

---

## Sobre los datos

Este repositorio no contiene información de pacientes. Los ejemplos mostrados son valores de prueba.

---

**Yaya Domínguez** — [LinkedIn](https://linkedin.com/in/yaya-dominguez-p) · info@360-mentora.com
