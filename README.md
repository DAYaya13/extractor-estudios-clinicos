# Extractor de estudios clínicos → base de datos

Sistema que convierte informes de poligrafía en PDF y cuestionarios en papel en una base de datos lista para analizar.

---

## El problema

Un consultorio de neumología recibe alrededor de **300 estudios de sueño al mes** por correo electrónico. Cada estudio llega en dos partes: el informe del equipo en PDF y los cuestionarios clínicos llenados a mano.

Capturar un estudio a mano toma entre 10 y 15 minutos. A ese ritmo la mayoría nunca llegaba a registrarse: solo se capturaban los casos urgentes y el resto se archivaba sin análisis.

El costo real no era el tiempo de captura. Era **la información que nunca se miraba**: comorbilidades cruzadas con severidad, tendencias por sucursal, pacientes que quedaron sin seguimiento.

---

## Las tres piezas

| Archivo | Qué hace |
|---|---|
| `extraer_apnealink.py` | Lee el informe del equipo en PDF y devuelve 57 variables |
| `leer_cuestionario.py` | Lee los cuestionarios escaneados con un modelo de visión |
| `cargar_a_base.py` | Escribe los resultados en la base de datos |

Son dos problemas técnicos distintos y por eso hay dos lectores.

### El informe del equipo: texto, no imagen

El PDF que genera el equipo es un documento digital: el texto ya está adentro del archivo. No requiere OCR. La dificultad es que cada renglón mezcla dos columnas de información, así que no sirve leer por posición — hay que buscar cada dato por su etiqueta.

```python
# Encuentra el valor sin importar qué más haya en la misma línea
d["iah"] = buscar(texto, r"IAH\*?:\s*([\d.]+)", tipo=float)
```

Precisión: **53 de 57 campos** en los informes de prueba, sin intervención humana.

### Los cuestionarios: imagen, no texto

Los cuestionarios son fotografías de papel con marcas hechas a mano. Aquí no hay texto que buscar: hay que **mirar** la hoja. Eso lo hace un modelo de visión.

Y aquí está la decisión de diseño que importa: el modelo está obligado a declarar cuándo no está seguro.

```
- Usa "baja" siempre que haya dos marcas, una marca corrida entre dos
  opciones, un tachón, o el renglón esté en blanco.
- NUNCA adivines. Si dudas, es preferible null con confianza "baja".
```

Un lector que nunca duda es peligroso: siempre entrega una respuesta, aunque esté mal. Este marca los reactivos ambiguos y el total no se calcula hasta que una persona los valide.

---

## Privacidad por diseño

Los informes traen nombre, fecha de nacimiento y datos de identificación del paciente.

**Por defecto el sistema no los extrae.** La base se vincula por identificador de estudio contra el expediente del consultorio, que es donde esa información debe vivir.

```python
INCLUIR_IDENTIFICACION = False
```

Se activa únicamente cuando el sistema corre dentro de la infraestructura del consultorio y existe un convenio de tratamiento de datos firmado.

---

## La base de datos

`base_estudios_plantilla.xlsx` — once hojas vinculadas por identificador:

- **01_Pacientes** — registro maestro
- **02_Poligrafia** — 84 columnas con las variables del informe
- **03 a 07** — STOP-BANG, SACS, Epworth, ISI y Berlín, cada instrumento con sus reactivos y su puntaje calculado
- **08_Resumen** — vista consolidada por estudio
- **09_Control_Captura** — qué se capturó, qué falta, qué requiere revisión

La plantilla viene vacía, con una fila de ejemplo.

---

## Uso

```bash
pip install -r requirements.txt
```

Extraer un informe:

```bash
python extraer_apnealink.py informe.pdf
```

Leer un cuestionario escaneado (requiere `ANTHROPIC_API_KEY`):

```bash
python leer_cuestionario.py escaneo.pdf 5
```

Cargar a la base:

```bash
python cargar_a_base.py base_estudios_plantilla.xlsx informe1.pdf informe2.pdf
```

---

## Lo que el sistema encontró y la captura manual no

Entre los archivos de prueba aparecieron **dos informes del mismo registro con resultados distintos**: uno analizado automáticamente por el equipo y otro editado manualmente por el especialista. Los índices no coinciden entre ambos.

Capturados a mano sin distinguir cuál es cuál, la base habría mezclado las dos versiones. El campo `estado_analisis` los separa.

Ese tipo de hallazgo es la razón por la que conviene revisar los documentos antes de escribir el código.

---

## Archivos de prueba

`pdfs_ejemplo/` contiene dos informes generados con datos completamente ficticios, más el script que los genera. Este repositorio no contiene información de pacientes.

---

**Yaya Domínguez** — [LinkedIn](https://linkedin.com/in/yaya-dominguez-p) · [360-mentora.com](https://360-mentora.com) · info@360-mentora.com
