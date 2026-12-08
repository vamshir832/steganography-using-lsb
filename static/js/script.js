(() => {
  const showNotice = (element, message, isError = false) => {
    element.textContent = message;
    element.classList.toggle("error", isError);
    element.hidden = false;
  };

  document.querySelectorAll("[data-image-input]").forEach((input) => {
    const box = input.closest(".upload-box");
    const preview = document.querySelector("[data-image-preview]");
    const updateFile = (file) => {
      if (!file) return;
      box.querySelector("strong").textContent = file.name;
      if (preview && file.type === "image/png") {
        preview.src = URL.createObjectURL(file);
        preview.hidden = false;
      }
    };
    input.addEventListener("change", () => updateFile(input.files[0]));
    box.addEventListener("dragover", (event) => {
      event.preventDefault();
      box.classList.add("dragging");
    });
    box.addEventListener("dragleave", () => box.classList.remove("dragging"));
    box.addEventListener("drop", (event) => {
      event.preventDefault();
      box.classList.remove("dragging");
      if (event.dataTransfer.files.length) {
        input.files = event.dataTransfer.files;
        updateFile(input.files[0]);
      }
    });
  });

  const messageInput = document.querySelector("[data-message-input]");
  if (messageInput) {
    const count = document.querySelector("[data-character-count]");
    messageInput.addEventListener("input", () => {
      count.textContent = `${messageInput.value.length.toLocaleString()} / 100,000`;
    });
  }

  const encodeForm = document.querySelector("[data-encode-form]");
  if (encodeForm) {
    encodeForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = encodeForm.querySelector("[data-submit-button]");
      const notice = encodeForm.querySelector("[data-notification]");
      button.disabled = true;
      button.textContent = "Encoding image…";
      notice.hidden = true;
      try {
        const response = await fetch(encodeForm.action, {
          method: "POST",
          body: new FormData(encodeForm),
          headers: { Accept: "application/json" },
        });
        if (!response.ok) {
          const result = await response.json();
          throw new Error(result.error || "The message could not be encoded.");
        }
        const blob = await response.blob();
        const disposition = response.headers.get("Content-Disposition") || "";
        const filename = disposition.match(/filename="?([^";]+)"?/)?.[1] || "stego-image.png";
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = filename;
        link.click();
        URL.revokeObjectURL(link.href);
        showNotice(notice, "Success — your new encoded PNG has been downloaded.");
      } catch (error) {
        showNotice(notice, error.message, true);
      } finally {
        button.disabled = false;
        button.innerHTML = 'Encode and download <span aria-hidden="true">→</span>';
      }
    });
  }

  const decodeForm = document.querySelector("[data-decode-form]");
  if (decodeForm) {
    decodeForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = decodeForm.querySelector("[data-submit-button]");
      const notice = decodeForm.querySelector("[data-notification]");
      const result = decodeForm.querySelector("[data-result]");
      button.disabled = true;
      button.textContent = "Extracting message…";
      notice.hidden = true;
      result.hidden = true;
      try {
        const response = await fetch(decodeForm.action, {
          method: "POST",
          body: new FormData(decodeForm),
          headers: { Accept: "application/json" },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "The message could not be decoded.");
        decodeForm.querySelector("[data-result-message]").textContent = data.message;
        result.hidden = false;
        showNotice(notice, "Message recovered successfully.");
      } catch (error) {
        showNotice(notice, error.message, true);
      } finally {
        button.disabled = false;
        button.innerHTML = 'Extract message <span aria-hidden="true">→</span>';
      }
    });
  }

  const copyButton = document.querySelector("[data-copy-button]");
  if (copyButton) {
    copyButton.addEventListener("click", async () => {
      const message = document.querySelector("[data-result-message]").textContent;
      const notice = document.querySelector("[data-notification]");
      try {
        await navigator.clipboard.writeText(message);
        showNotice(notice, "Recovered message copied to the clipboard.");
      } catch {
        showNotice(notice, "Could not access the clipboard. Select and copy the message.", true);
      }
    });
  }
})();
