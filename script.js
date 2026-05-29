const excelFile = document.getElementById("excelFile");
const fileName  = document.getElementById("fileName");
const status    = document.getElementById("status");
const uploadBtn  = document.getElementById("uploadBtn");
const processBtn = document.getElementById("processBtn");
const downloadBtn = document.getElementById("downloadBtn");

function setStatus(msg, type = "success") {
    status.textContent = msg;
    status.className = type;
}

excelFile.addEventListener("change", () => {
    fileName.textContent = excelFile.files[0]?.name || "Belum ada file dipilih";
});

uploadBtn.addEventListener("click", async () => {
    const file = excelFile.files[0];
    if (!file) return alert("Pilih file dulu!");

    const formData = new FormData();
    formData.append("file", file);

    uploadBtn.disabled = true;
    setStatus("⏳ Mengupload...", "loading");

    const res  = await fetch("/upload", { method: "POST", body: formData });
    const data = await res.json();

    uploadBtn.disabled = false;

    if (data.success) {
        localStorage.setItem("uploadedFile", data.filename);
        setStatus("✅ Upload berhasil: " + data.filename, "success");
    } else {
        setStatus("❌ Upload gagal: " + data.error, "error");
    }
});

processBtn.addEventListener("click", async () => {
    const filename = localStorage.getItem("uploadedFile");
    if (!filename) return alert("Upload file dulu!");

    processBtn.disabled = true;
    setStatus("⏳ Memproses data...", "loading");

    const res  = await fetch("/process", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename })
    });
    const data = await res.json();

    processBtn.disabled = false;

    if (data.success) {
        setStatus("✅ Proses selesai! Silakan klik Download.", "success");
    } else {
        setStatus("❌ Gagal: " + data.error, "error");
    }
});

downloadBtn.addEventListener("click", () => {
    window.location.href = "/download";
});