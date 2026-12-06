const input = document.querySelector("#input");
const canvas = document.querySelector("#qr");
const download = document.querySelector("#download");
const status = document.querySelector("#status");

function clear() {
  canvas.hidden = true;
  download.disabled = true;
  status.textContent = "";
}
input.addEventListener("input", clear);
document.querySelector("#generate").addEventListener("click", () => {
  clear();
  if (!input.value) {
    status.textContent = "Enter text or a URL.";
    return;
  }
  try {
    QRCode.render(canvas, QRCode.generate(input.value, "M"));
    canvas.hidden = false;
    download.disabled = false;
    status.textContent = "QR code ready.";
  } catch {
    status.textContent = "The text exceeds QR code capacity. Shorten it and generate again.";
  }
});
download.addEventListener("click", () => {
  const link = document.createElement("a");
  link.download = "qr-code.png";
  link.href = canvas.toDataURL("image/png");
  link.click();
});
