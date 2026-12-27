# markitdown en Android con Termux

Convierte PDF, Word, PowerPoint, Excel, correos de Outlook, HTML, CSV y otros
archivos a Markdown desde el teléfono.

> **Probado en un Termux ARM64 emulado, no en un teléfono.** Consulta
> [Qué se ha comprobado](#qué-se-ha-comprobado).

## Requisitos

- Android 7 o posterior y Termux de **64 bits**. Compruébalo en Termux con
  `dpkg --print-architecture`: debe responder `aarch64`.
- Termux instalado desde [F-Droid](https://f-droid.org/packages/com.termux/) o
  [GitHub](https://github.com/termux/termux-app/releases). Sus autores
  desaconsejan la versión de Google Play a la mayoría de usuarios.
- Unos 1,5 GB libres y conexión a internet, mejor por wifi.

## Instalación

En Termux:

```bash
curl -fLO https://raw.githubusercontent.com/FabianRecalde/markitdown/main/termux/instalar.sh
bash instalar.sh
```

El script actualiza **todos** los paquetes de Termux, instala Python y las
bibliotecas nativas, y después markitdown desde PyPI. Al final convierte un texto
de ejemplo. Puedes volver a ejecutarlo si se interrumpe o para actualizar.

<details>
<summary>Instalación manual</summary>

```bash
pkg upgrade
pkg install python python-pip python-numpy python-onnxruntime python-pandas \
  python-lxml python-pillow python-cryptography clang libffi pkg-config
pip install "markitdown[pdf,docx,pptx,xlsx,xls,outlook]"
```

No uses `markitdown[all]`: añade transcripción de audio, YouTube y servicios de
Azure, que esta guía no cubre.

</details>

## Prueba corta

Crea un archivo HTML, Word, Excel, PowerPoint y PDF, y comprueba que se
convierten:

```bash
curl -fLO https://raw.githubusercontent.com/FabianRecalde/markitdown/main/termux/probar.py
python probar.py
```

Debe terminar con `Todo funciona.`

## Uso básico

La primera vez, da a Termux acceso a tus archivos y acepta el permiso de Android:

```bash
termux-setup-storage
```

Después, por ejemplo con un PDF de Descargas:

```bash
cd ~/storage/downloads
markitdown informe.pdf -o informe.md    # guarda el resultado
markitdown informe.pdf | less           # lo muestra en pantalla
```

- `-o` **sobrescribe** el archivo de salida si ya existe.
- Pon entre comillas los nombres con espacios: `markitdown "mi informe.pdf"`.
- `markitdown --help` muestra todas las opciones.

Para convertir todos los PDF de una carpeta:

```bash
for f in *.pdf; do markitdown "$f" -o "${f%.pdf}.md"; done
```

## Errores probables

| Mensaje o síntoma | Qué hacer |
| --- | --- |
| `Unsupported platform (android)` o `Unknown CPU vendor` | Son avisos de onnxruntime, no errores. Se ocultan añadiendo `2>/dev/null`, pero eso también oculta los errores reales. |
| `No matching distribution found for onnxruntime` | Falta el paquete de Termux: `pkg install python-onnxruntime`, y repite la instalación. |
| Falla `Building wheel for cffi` | Ejecuta `pkg install clang libffi pkg-config` y vuelve a lanzar `instalar.sh`. |
| `CANNOT LINK EXECUTABLE` o `library ... not found` | Hay paquetes a medio actualizar: `pkg upgrade`. |
| `ModuleNotFoundError` tras actualizar Termux | Puede haber cambiado la versión de Python: vuelve a ejecutar `instalar.sh`. |
| No se pueden descargar los paquetes | Elige otro servidor con `termux-change-repo`. |
| `Permission denied` en Descargas | Ejecuta `termux-setup-storage` y acepta el permiso. |
| `MissingDependencyException` | Falta el extra de ese formato: vuelve a ejecutar `instalar.sh`. |
| El resultado de un PDF sale vacío | Seguramente es un escaneo. markitdown no reconoce texto en imágenes (OCR). |
| La instalación se corta con la pantalla apagada | Ejecuta `termux-wake-lock` antes de instalar y `termux-wake-unlock` al acabar. |
| `pip check` dice `not supported on this platform` | Es por el nombre que Termux da a sus paquetes. Se puede ignorar. |

## Desinstalar

```bash
pip uninstall markitdown
```

Los paquetes instalados con `pkg` se conservan, porque otros programas pueden
usarlos.

## Qué se ha comprobado

El 27 de diciembre de 2026, con la imagen oficial `termux/termux-docker:aarch64`
emulada en un servidor, Python 3.14.11, onnxruntime 1.32.0 y markitdown 0.1.10:

- [x] `instalar.sh` termina bien desde un Termux limpio.
- [x] `probar.py` convierte los cinco formatos.
- [x] Se convierten los archivos de prueba del repositorio en `.docx`, `.xlsx`,
      `.xls`, `.pptx`, `.pdf` y `.msg`.

Sin comprobar:

- [ ] Un teléfono real: tiempo de instalación, memoria y batería.
- [ ] `termux-setup-storage` y el acceso a Descargas.
- [ ] Termux de Google Play, de 32 bits o en dispositivos x86.
- [ ] Las soluciones de la tabla de errores, salvo los avisos de onnxruntime y
      de `pip check`, que sí aparecieron en la prueba.
