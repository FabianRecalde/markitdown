# Convertir archivos desde el menú Compartir de Android

`termux-file-editor` recibe un archivo compartido con Termux, lo convierte con
markitdown y guarda el `.md` en Descargas.

> **Sin probar en un teléfono.** Solo se ha probado en Linux, simulando las
> carpetas de Termux. Ver [Falta probar](#falta-probar-en-un-teléfono-real).

## Requisitos

- **markitdown ya instalado en Termux.** Este script no lo instala. Comprueba
  que `markitdown --version` funciona en una sesión nueva. Cada formato (PDF,
  Word, Excel…) necesita su extra de markitdown.
- Si lo instalaste en un entorno virtual, enlázalo para que Termux lo encuentre
  (al compartir no se lee `.bashrc`):

  ```bash
  ln -s /ruta/al/entorno/bin/markitdown "$PREFIX/bin/markitdown"
  ```

## Instalación

1. Da acceso al almacenamiento y acepta el permiso que muestra Android:

   ```bash
   termux-setup-storage
   ```

   Esto crea `~/storage/downloads`, que apunta a Descargas.

2. Desde la raíz de este repositorio, copia el script. El nombre y la carpeta
   tienen que ser exactamente estos:

   ```bash
   mkdir -p ~/bin
   cp -b termux/compartir/termux-file-editor ~/bin/termux-file-editor
   chmod +x ~/bin/termux-file-editor
   ```

   Solo puede haber un `termux-file-editor`. Si ya tenías uno, `cp -b` lo
   conserva como `~/bin/termux-file-editor~`.

## Uso

1. En cualquier app, abre un archivo y pulsa **Compartir → Termux**.
2. Termux muestra el nombre del archivo. No quites la extensión y pulsa
   **Edit** (el texto puede variar según la versión).
3. Al terminar verás el nombre del `.md` guardado en Descargas.

También se puede usar a mano: `~/bin/termux-file-editor "mi archivo.pdf"`.

## Qué hace en cada caso

| Caso | Resultado |
| --- | --- |
| Nombre con espacios o acentos | Se conserva. |
| Caracteres que Android no admite (`: * ? " < > \|`) | Se cambian por `_`. |
| Ya existe `informe.md` | Guarda `informe (1).md`, `informe (2).md`… Nunca sobrescribe. |
| Falla la conversión | Muestra el error, no guarda nada en Descargas y deja el detalle en `~/.cache/markitdown-compartir/ultimo-error.log`. |
| No hay texto (escaneos, fotos) | Avisa y no guarda un `.md` vacío. |
| Falta markitdown o el permiso | Indica qué hay que hacer. |

## Límites

- Se comparte **un archivo cada vez**: Termux no acepta envíos múltiples.
- Los enlaces no pasan por este script, sino por `~/bin/termux-url-opener`, que
  aquí no se incluye.
- Termux guarda una copia de cada archivo recibido en `~/downloads` (dentro de
  Termux, no en Descargas) y el script no la borra. Si recibes otro archivo con
  el mismo nombre, Termux sustituye esa copia. Bórralas cuando quieras.

## Falta probar en un teléfono real

- [ ] Termux aparece en Compartir y el botón **Edit** ejecuta el script.
- [ ] `termux-setup-storage` da permiso de escritura en Descargas en tu versión
      de Android (en Android 11 o posterior el permiso puede ser distinto).
- [ ] El `.md` se ve enseguida en la app Archivos o Descargas.
- [ ] markitdown convierte dentro de Termux los formatos que usas.
- [ ] Nombres con espacios, acentos y emojis; compartir dos veces lo mismo.
- [ ] Los mensajes de error y el aviso final se quedan en pantalla.
- [ ] La versión de Termux de Google Play, que es distinta de la de F-Droid y
      GitHub. Aquí solo se revisó el código de esta última.

## Fuentes

- [`FileReceiverActivity.java`](https://github.com/termux/termux-app/blob/master/app/src/main/java/com/termux/app/api/file/FileReceiverActivity.java):
  cómo recibe Termux los archivos compartidos.
- [`AndroidManifest.xml`](https://github.com/termux/termux-app/blob/master/app/src/main/AndroidManifest.xml):
  tipos admitidos y permisos.
- [`termux-setup-storage`](https://github.com/termux/termux-tools/blob/master/scripts/termux-setup-storage.in)
  y [`TermuxInstaller.java`](https://github.com/termux/termux-app/blob/master/app/src/main/java/com/termux/app/TermuxInstaller.java):
  permiso y enlaces de `~/storage`.
