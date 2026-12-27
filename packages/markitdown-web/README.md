# markitdown-web

Página web privada para convertir archivos a Markdown desde el navegador del móvil: entras con una contraseña, eliges un archivo y descargas el `.md`.

Convierte PDF, Word, Excel, PowerPoint, EPUB, HTML, CSV, RSS, cuadernos de Jupyter, correos de Outlook (`.msg`), texto y ZIP con esos formatos.

No convierte audio, porque `markitdown` lo envía a Google para transcribirlo. Tampoco imágenes ni documentos escaneados, porque no incluye OCR.

## Probarla en un ordenador

Necesita Linux (en Windows, WSL) y Python 3.10 o posterior. En macOS, usa Docker. Desde la raíz del repositorio:

```sh
pip install "./packages/markitdown[docx,outlook,pdf,pptx,xls,xlsx]" ./packages/markitdown-web
read -rs MARKITDOWN_WEB_PASSWORD && export MARKITDOWN_WEB_PASSWORD
markitdown-web
```

Abre <http://localhost:8080>. Con Docker:

```sh
docker build -f packages/markitdown-web/Dockerfile -t markitdown-web .
docker run --rm -p 127.0.0.1:8080:8080 -e MARKITDOWN_WEB_PASSWORD markitdown-web
```

Desde otro dispositivo hace falta HTTPS. Sin él, el navegador rechaza la cookie de sesión y no se puede entrar.

## Configuración

| Variable | Por defecto | Uso |
| --- | --- | --- |
| `MARKITDOWN_WEB_PASSWORD` | ninguno | Obligatoria, de 12 caracteres o más. Cambiarla cierra todas las sesiones. |
| `MARKITDOWN_WEB_MAX_MB` | `25` | Tamaño máximo del archivo. |
| `MARKITDOWN_WEB_TIMEOUT_SECONDS` | `90` | Tiempo máximo de cada conversión. |
| `MARKITDOWN_WEB_WORKER_MEMORY_MB` | `1024` | Memoria virtual máxima de cada conversión. |
| `PORT` | `8080` | Puerto. |

## Seguridad

- **Acceso.** Sin sesión no se puede subir nada. La sesión dura 7 días. Tras 10 contraseñas incorrectas se bloquean los inicios de sesión durante 15 minutos.
- **Archivos.** El servidor no escribe el archivo ni el resultado en disco, ni registra su nombre. Están en memoria mientras se convierten y desaparecen al terminar.
- **Aislamiento.** Cada conversión se hace en un proceso aparte, con límites de memoria y tiempo. Solo se hace una a la vez.
- **Sin terceros.** Los conversores que envían archivos a otros servicios y los complementos están desactivados.

El proveedor de alojamiento sí puede acceder técnicamente a lo que pasa por su servidor.

Esta página no usa `markitdown-mcp`. Ese servidor no tiene autenticación y no debe publicarse en internet.

## Pruebas

```sh
pip install "./packages/markitdown-web[test]"
cd packages/markitdown-web && pytest
```
