"use strict";

const PREVIEW_CHARACTERS = 20000;

const $ = (id) => document.getElementById(id);
const form = $("form");
const status = $("status");
let markdown = "";
let downloadUrl = "";

function show(message, isError = false) {
  status.textContent = message;
  status.className = isError ? "error" : "";
}

function clearResult() {
  $("result").hidden = true;
  $("preview").value = "";
  markdown = "";
  if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  downloadUrl = "";
}

async function convert(file) {
  const response = await fetch("/convert", {
    method: "POST",
    headers: {
      "Content-Type": "application/octet-stream",
      "X-Filename": encodeURIComponent(file.name),
    },
    body: file,
  });
  if (response.status === 401) {
    location.href = "/login";
    return null;
  }
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(problem.error || "El servidor no pudo convertir el archivo.");
  }
  return response.text();
}

$("file").addEventListener("change", () => {
  clearResult();
  show("");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = $("file").files[0];
  if (!file) return;
  clearResult();
  if (file.size > Number(form.dataset.maxBytes)) {
    show("El archivo supera el tamaño máximo.", true);
    return;
  }

  $("convert").disabled = true;
  $("file").disabled = true;
  show("Subiendo y convirtiendo…");
  try {
    const text = await convert(file);
    if (text === null) return;
    if (!text.trim()) {
      show("No se encontró texto. Puede ser un documento escaneado.", true);
      return;
    }
    markdown = text;
    const name = file.name.replace(/\.[^.]+$/, "") + ".md";
    // octet-stream keeps Android from renaming the download to .txt.
    downloadUrl = URL.createObjectURL(
      new Blob([text], { type: "application/octet-stream" }),
    );
    $("download").href = downloadUrl;
    $("download").download = name;
    $("preview").value =
      text.length > PREVIEW_CHARACTERS
        ? text.slice(0, PREVIEW_CHARACTERS) + "\n\n[La vista previa termina aquí]"
        : text;
    $("result").hidden = false;
    show("Listo: " + name);
  } catch (error) {
    show(
      error instanceof TypeError
        ? "No hay conexión con el servidor. Inténtalo de nuevo."
        : error.message,
      true,
    );
  } finally {
    $("convert").disabled = false;
    $("file").disabled = false;
  }
});

$("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(markdown);
    show("Texto copiado.");
  } catch {
    show("El navegador no permitió copiar. Usa la descarga.", true);
  }
});
