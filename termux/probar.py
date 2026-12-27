"""Prueba corta de markitdown en Termux.

Crea un archivo pequeño de cada formato, lo convierte y comprueba el texto.
Uso: python probar.py
"""

import io
import platform
import sys
import tempfile
import zipfile
from pathlib import Path

TEXTO = "Hola desde Termux"


def crear_html(ruta):
    ruta.write_text(f"<h1>{TEXTO}</h1>", encoding="utf-8")


def crear_docx(ruta):
    tipos = (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    relaciones = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    documento = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{TEXTO}</w:t></w:r></w:p></w:body></w:document>"
    )
    with zipfile.ZipFile(ruta, "w") as paquete:
        paquete.writestr("[Content_Types].xml", tipos)
        paquete.writestr("_rels/.rels", relaciones)
        paquete.writestr("word/document.xml", documento)


def crear_xlsx(ruta):
    import openpyxl

    libro = openpyxl.Workbook()
    libro.active.append(["Saludo", "Número"])
    libro.active.append([TEXTO, 1])
    libro.save(ruta)


def crear_pptx(ruta):
    import pptx

    presentacion = pptx.Presentation()
    diapositiva = presentacion.slides.add_slide(presentacion.slide_layouts[0])
    diapositiva.shapes.title.text = TEXTO
    presentacion.save(ruta)


def crear_pdf(ruta):
    contenido = f"BT /F1 24 Tf 72 700 Td ({TEXTO}) Tj ET".encode("ascii")
    objetos = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length %d>>stream\n%s\nendstream" % (len(contenido), contenido),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    salida = io.BytesIO()
    salida.write(b"%PDF-1.4\n")
    posiciones = []
    for numero, objeto in enumerate(objetos, 1):
        posiciones.append(salida.tell())
        salida.write(b"%d 0 obj%s endobj\n" % (numero, objeto))
    inicio = salida.tell()
    salida.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1))
    for posicion in posiciones:
        salida.write(b"%010d 00000 n \n" % posicion)
    salida.write(
        b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objetos) + 1, inicio)
    )
    ruta.write_bytes(salida.getvalue())


def main():
    print(f"Python {platform.python_version()} en {platform.machine()}")
    from markitdown import MarkItDown, __version__

    print(f"markitdown {__version__}")
    conversor = MarkItDown()
    fallos = 0
    with tempfile.TemporaryDirectory() as carpeta:
        for formato, crear in {
            "html": crear_html,
            "docx": crear_docx,
            "xlsx": crear_xlsx,
            "pptx": crear_pptx,
            "pdf": crear_pdf,
        }.items():
            ruta = Path(carpeta) / f"prueba.{formato}"
            try:
                crear(ruta)
                if TEXTO not in conversor.convert(str(ruta)).markdown:
                    raise ValueError("el resultado no contiene el texto esperado")
                print(f"  OK     {formato}")
            except Exception as error:
                fallos += 1
                print(f"  FALLO  {formato}: {type(error).__name__}: {error}")
    print("Todo funciona." if not fallos else f"Fallaron {fallos} formatos.")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
