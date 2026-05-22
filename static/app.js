let aktifMudurlukId = null;
let durumChart = null;
let donemChart = null;
let seciliRaporId = null;

// Müdürlükleri getir
async function mudurlukleriGetir() {
    try {
        const response = await fetch("/api/mudurlukler");
        const data = await response.json();

        const alan = document.getElementById("mudurluk-listesi");
        alan.innerHTML = "";

        data.forEach(mudurluk => {
            const item = document.createElement("div");
            item.className = "mudurluk-item";
            item.textContent = mudurluk.mudurluk_adi;

            item.onclick = () => {
                document.querySelectorAll(".mudurluk-item").forEach(el => {
                    el.classList.remove("active");
                });

                const menu = document.getElementById("dropdown-menu");
                if (menu) {
                menu.classList.remove("show");
                }

                item.classList.add("active");
                aktifMudurlukId = mudurluk.mudurluk_id;

                document.getElementById("secili-mudurluk-baslik").textContent =
                    mudurluk.mudurluk_adi + " - Rapor Listesi";

                document.getElementById("rapor-detay-karti").style.display = "none";

                raporlariGetir(mudurluk.mudurluk_id);
            };

            alan.appendChild(item);
        });

    } catch (error) {
        console.error("Müdürlükler alınamadı:", error);
    }
}

// Raporları getir
async function raporlariGetir(mudurlukId) {
    try {
        const response = await fetch(`/api/raporlar/${mudurlukId}`);
        const data = await response.json();

        const tbody = document.getElementById("rapor-body");
        tbody.innerHTML = "";

        if (data.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="4" class="empty-row">Bu müdürlüğe ait rapor bulunamadı.</td>
                </tr>
            `;
            document.getElementById("rapor-detay-karti").style.display = "none";
            return;
        }

        data.forEach(rapor => {
            const satir = `
                <tr class="rapor-satiri" onclick="raporDetayiGetir(${rapor.rapor_id}, '${rapor.rapor_adi}', '${rapor.rapor_kodu}')">
                    <td>${rapor.rapor_id}</td>
                    <td>${rapor.rapor_adi}</td>
                    <td>${rapor.rapor_kodu}</td>
                    <td>${rapor.aktif_mi ? "Aktif" : "Pasif"}</td>
                </tr>
            `;
            tbody.innerHTML += satir;
        });

    } catch (error) {
        console.error("Raporlar alınamadı:", error);
    }
}

// Rapor detayı
async function raporDetayiGetir(raporId, raporAdi, raporKodu) {
    try {
        seciliRaporId = raporId;

        const response = await fetch(`/api/rapor-detay/${raporId}`);
        const data = await response.json();

        document.getElementById("rapor-detay-karti").style.display = "block";
        document.getElementById("detay-baslik").textContent = raporAdi + " - Rapor Detayı";
        document.getElementById("detay-rapor-kodu").textContent = raporKodu;
        document.getElementById("detay-toplam-kayit").textContent = data.toplam_kayit;
        document.getElementById("detay-aktif-kayit").textContent = data.aktif_kayit;
        document.getElementById("detay-pasif-kayit").textContent = data.pasif_kayit;

        const tbody = document.getElementById("rapor-detay-body");
        tbody.innerHTML = "";

        if (data.kayitlar.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="4" class="empty-row">Bu rapora ait detay veri bulunamadı.</td>
                </tr>
            `;
        } else {
            data.kayitlar.forEach(kayit => {
                tbody.innerHTML += `
                    <tr>
                        <td>${kayit.kayit_no}</td>
                        <td>${kayit.aciklama}</td>
                        <td>${kayit.tarih}</td>
                        <td>${kayit.durum}</td>
                    </tr>
                `;
            });
        }

        grafikCiz(data);

    } catch (error) {
        console.error("Rapor detayı alınamadı:", error);
    }
}

// Grafik çiz
function grafikCiz(data) {
    const durumCtx = document.getElementById("durumChart").getContext("2d");
    const donemCtx = document.getElementById("donemChart").getContext("2d");

    if (durumChart) durumChart.destroy();
    if (donemChart) donemChart.destroy();

    durumChart = new Chart(durumCtx, {
        type: "pie",
        data: {
            labels: ["Aktif", "Pasif"],
            datasets: [{
                label: "Durum Dağılımı",
                data: [data.aktif_kayit, data.pasif_kayit],
                backgroundColor: ["#4e48c9", "#ec1010"],
                borderColor: ["#ffffff", "#ffffff"],
                borderWidth: 2
            }]
        },
        options: {
            plugins: {
                legend: {
                    position: "bottom"
                }
            }
        }
    });

    donemChart = new Chart(donemCtx, {
        type: "bar",
        data: {
            labels: data.donem_labels,
            datasets: [{
                label: "Başvuru Sayısı",
                data: data.donem_values,
                backgroundColor: "#0eaf34",
                borderRadius: 6
            }]
        }
    });
}

// Dropdown
function toggleDropdown(event) {
    event.stopPropagation();
    const menu = document.getElementById("dropdown-menu");
    menu.classList.toggle("show");
}

// İndir
function indir(tip) {
    if (!seciliRaporId) {
        alert("Lütfen önce bir rapor seçiniz.");
        return;
    }

    if (tip === "excel") {
        window.location.href = `/excel/rapor/${seciliRaporId}`;
    }

    if (tip === "pdf") {
        window.location.href = `/pdf/rapor/${seciliRaporId}`;
    }

    if (tip === "word") {
        window.location.href = `/word/rapor/${seciliRaporId}`;
    }

    document.getElementById("dropdown-menu").classList.remove("show");
}

// sayfa yüklenince çalıştır
document.addEventListener("DOMContentLoaded", function () {
    mudurlukleriGetir();
});

function toggleUserMenu() {
    document
        .getElementById("user-dropdown")
        .classList.toggle("show");
}