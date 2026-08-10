const input = document.querySelector("#archivos");
const form = document.querySelector("#upload-form");
const dropZone = document.querySelector("#drop-zone");
const selectionPanel = document.querySelector("#selection-panel");
const selectionCount = document.querySelector("#selection-count");
const fileList = document.querySelector("#file-list");
const clearButton = document.querySelector("#clear-button");
const submitButton = document.querySelector("#submit-button");
const buttonText = document.querySelector(".button-text");

let selectedFiles = [];

function formatBytes(bytes) {
  if (bytes === 0) return "0 KB";

  const kb = bytes / 1024;

  if (kb < 1024) {
    return `${kb.toFixed(kb < 100 ? 1 : 0)} KB`;
  }

  return `${(kb / 1024).toFixed(1)} MB`;
}

function syncInputFiles() {
  const transfer = new DataTransfer();

  selectedFiles.forEach((file) => {
    transfer.items.add(file);
  });

  input.files = transfer.files;
}

function updateButton() {
  const count = selectedFiles.length;

  submitButton.disabled = count === 0;

  if (count === 0) {
    buttonText.textContent = "Selecciona archivos para continuar";
    return;
  }

  buttonText.textContent =
    count === 1
      ? "Generar FORMATO ICI"
      : `Generar ${count} formatos ICI`;
}

function renderFiles() {
  const count = selectedFiles.length;

  selectionPanel.hidden = count === 0;

  selectionCount.textContent =
    count === 1
      ? "1 archivo"
      : `${count} archivos`;

  fileList.innerHTML = "";

  selectedFiles.forEach((file, index) => {
    const item = document.createElement("div");
    item.className = "file-item";

    const info = document.createElement("div");
    info.className = "file-info";

    const name = document.createElement("span");
    name.className = "file-name";
    name.textContent = file.name;

    const size = document.createElement("span");
    size.className = "file-size";
    size.textContent = formatBytes(file.size);

    const removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.className = "remove-button";
    removeButton.setAttribute(
      "aria-label",
      `Quitar ${file.name}`
    );
    removeButton.textContent = "×";

    removeButton.addEventListener("click", () => {
      selectedFiles.splice(index, 1);
      syncInputFiles();
      renderFiles();
    });

    info.append(name, size);
    item.append(info, removeButton);
    fileList.append(item);
  });

  updateButton();
}

function addFiles(files) {
  const validFiles = Array.from(files).filter((file) =>
    [".xlsx", ".xls"].some((ext) => file.name.toLowerCase().endsWith(ext))
  );

  validFiles.forEach((file) => {
    const duplicate = selectedFiles.some(
      (existing) =>
        existing.name === file.name &&
        existing.size === file.size &&
        existing.lastModified === file.lastModified
    );

    if (!duplicate) {
      selectedFiles.push(file);
    }
  });

  syncInputFiles();
  renderFiles();
}

input.addEventListener("change", () => {
  addFiles(input.files);
});

clearButton.addEventListener("click", () => {
  selectedFiles = [];
  syncInputFiles();
  renderFiles();
});

["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
  });
});

dropZone.addEventListener("drop", (event) => {
  addFiles(event.dataTransfer.files);
});

form.addEventListener("submit", () => {
  if (selectedFiles.length === 0) {
    return;
  }

  submitButton.disabled = true;
  submitButton.classList.add("loading");
  buttonText.textContent =
    selectedFiles.length === 1
      ? "Generando formato…"
      : "Generando formatos…";

  // La respuesta inicia una descarga, así que el navegador no navega
  // a una página de confirmación.
  window.setTimeout(() => {
    submitButton.classList.remove("loading");
    submitButton.disabled = selectedFiles.length === 0;
    updateButton();
  }, 2500);
});

renderFiles();
