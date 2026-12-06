
const phoneInput = document.getElementById("phone");
const startButton = document.getElementById("startButton");
const processCard = document.getElementById("processCard");

let selectedDuration = 30;
let running = false;
let pollTimer = null;

const $ = id => document.getElementById(id);

async function api(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok || !data.success) {
        throw new Error(data.message || "Terjadi kesalahan.");
    }

    return data;
}

// Pilihan durasi
document.querySelectorAll(".duration").forEach(button => {
    button.addEventListener("click", () => {
        if (running) return;

        document.querySelectorAll(".duration").forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");
        selectedDuration = Number(button.dataset.time);
    });
});

// Validasi dan normalisasi nomor
function normalizeNumber(value) {
    let number = value.replace(/\D/g, "");

    if (number.startsWith("0")) {
        number = "62" + number.slice(1);
    } else if (number.startsWith("8")) {
        number = "62" + number;
    }

    return /^62[0-9]{8,13}$/.test(number)
        ? number
        : null;
}

function formatTime(seconds) {
    const min = Math.floor(seconds / 60);
    const sec = seconds % 60;

    return String(min).padStart(2, "0") +
        ":" +
        String(sec).padStart(2, "0");
}

// Mulai pemeriksaan
async function startCheck() {
    if (running) return;

    const number = normalizeNumber(phoneInput.value);

    if (!number) {
        alert("Nomor tidak valid. Contoh: 081234567890");
        phoneInput.focus();
        return;
    }

    running = true;
    startButton.disabled = true;
    startButton.textContent = "MEMULAI...";

    $("result").classList.add("hidden");
    processCard.classList.remove("hidden");

    $("processStatus").textContent = "Menghubungkan backend...";
    $("percent").textContent = "0%";
    $("progressBar").style.width = "0%";

    try {
        const data = await api("/api/check", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                number,
                duration: selectedDuration
            })
        });

        $("sessionId").textContent = "#" + data.id;
        $("sessionNumber").textContent = data.number;

        $("processStatus").textContent =
            "Pemeriksaan format nomor berlangsung";

        await pollStatus(data.id);

    } catch (error) {
        alert(error.message);
        resetButton();
    }
}

// Ambil status dari server
async function pollStatus(id) {
    if (pollTimer) clearTimeout(pollTimer);

    try {
        const data = await api("/api/check/" + id);

        $("percent").textContent = data.progress + "%";
        $("progressBar").style.width = data.progress + "%";
        $("timer").textContent = formatTime(data.remaining);

        if (data.completed) {
            $("processStatus").textContent =
                "Pemeriksaan selesai";

            $("resultMessage").textContent = data.result;
            $("result").classList.remove("hidden");

            resetButton();
            loadHistory();
            loadStats();
            return;
        }

        $("processStatus").textContent =
            "Pemeriksaan format nomor...";

        pollTimer = setTimeout(() => {
            pollStatus(id);
        }, 1000);

    } catch (error) {
        $("processStatus").textContent =
            "Koneksi terganggu. Mencoba kembali...";

        pollTimer = setTimeout(() => {
            pollStatus(id);
        }, 3000);
    }
}

function resetButton() {
    running = false;
    startButton.disabled = false;
    startButton.innerHTML =
        'MULAI PEMERIKSAAN <span>→</span>';
}

// Riwayat pemeriksaan
async function loadHistory() {
    try {
        const data = await api("/api/history");
        const container = $("history");

        container.replaceChildren();

        if (!data.history.length) {
            const empty = document.createElement("p");
            empty.className = "empty";
            empty.textContent = "Belum ada pemeriksaan.";
            container.appendChild(empty);
            return;
        }

        data.history.forEach(item => {
            const row = document.createElement("div");
            row.className = "history-item";

            const number = document.createElement("span");
            number.textContent = item.phone;

            const info = document.createElement("span");
            info.textContent = item.duration + " detik";

            row.append(number, info);
            container.appendChild(row);
        });

    } catch (error) {
        $("history").textContent =
            "Riwayat belum dapat dimuat.";
    }
}

// Statistik
async function loadStats() {
    try {
        const data = await api("/api/stats");
        $("totalChecks").textContent = data.total;
    } catch (error) {
        $("totalChecks").textContent = "-";
    }
}

// Input hanya angka
phoneInput.addEventListener("input", () => {
    phoneInput.value = phoneInput.value.replace(/\D/g, "");
});

startButton.addEventListener("click", startCheck);

// Inisialisasi
loadHistory();
loadStats();
