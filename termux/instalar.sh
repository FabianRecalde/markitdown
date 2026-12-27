#!/data/data/com.termux/files/usr/bin/bash
# Instala markitdown en Termux (Android de 64 bits).
# Uso: bash instalar.sh
set -euo pipefail

EXTRAS="pdf,docx,pptx,xlsx,xls,outlook"

# Paquetes con código nativo que PyPI no ofrece compilados para Android.
# Termux los publica ya listos.
PAQUETES=(
  python
  python-pip
  python-numpy
  python-onnxruntime
  python-pandas
  python-lxml
  python-pillow
  python-cryptography
)

# cffi (dependencia de cryptography) no tiene versión para Android en PyPI ni en
# Termux: pip la compila en el teléfono y necesita estas herramientas.
COMPILACION=(clang libffi pkg-config)

# Si alguno de estos no viene de Termux, es mejor fallar enseguida que intentar
# compilarlo durante horas en el teléfono.
SOLO_BINARIOS="numpy,onnxruntime,pandas,lxml,pillow,cryptography,pypdfium2"

aviso() { printf '\n==> %s\n' "$*"; }
error() { printf '\nError: %s\n' "$*" >&2; exit 1; }

case "${PREFIX:-}" in
  */com.termux/files/usr) ;;
  *) error "este script solo funciona dentro de la app Termux." ;;
esac

# Se consulta a dpkg y no a uname: en algunos teléfonos el sistema es de 64 bits
# pero Termux está instalado en su versión de 32 bits.
arquitectura="$(dpkg --print-architecture)"
[ "$arquitectura" = "aarch64" ] ||
  error "se necesita Termux de 64 bits (aarch64) y este es '$arquitectura'."

aviso "Actualizando los paquetes de Termux"
pkg update -y
# Conserva tus archivos de configuración si un paquete trae una versión nueva.
apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold full-upgrade

aviso "Instalando Python y las bibliotecas nativas"
pkg install -y "${PAQUETES[@]}" "${COMPILACION[@]}"

aviso "Instalando markitdown[$EXTRAS]"
python -m pip install --upgrade --only-binary "$SOLO_BINARIOS" "markitdown[$EXTRAS]"

aviso "Comprobando la instalación"
markitdown --version
printf '<h1>Hola</h1><p>markitdown funciona.</p>' | markitdown -x .html

aviso "Listo. Prueba con: markitdown archivo.pdf -o archivo.md"
