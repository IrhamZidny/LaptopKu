# Preprocessing dataset laptop untuk aplikasi LaptopKu
import json
import os
import re
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "laptop_price - dataset.csv")
IMAGES_DIR = os.path.join(BASE_DIR, "assets", "images")
KB_PATH = os.path.join(BASE_DIR, "knowledge_base.json")

KURS_EUR_IDR = 19700

GAMBAR_PER_KATEGORI = {
    "Gaming": [
        "gaming.jpeg", "gaming2.jpeg", "gaming3.jpeg", "gaming4.jpeg", "gaming5.jpeg",
        "gaming6.jpeg", "gaming7.jpeg", "gaming8.jpeg", "gaming9.jpeg", "gaming10.jpeg",
    ],
    "2 in 1 Convertible": [
        "2in1Laptop.jpeg", "2in1Laptop2.jpeg", "2in1Laptop3.jpeg", "2in1Laptop4.jpeg",
        "2in1Laptop5.jpeg", "2in1Laptop6.jpeg", "2in1Laptop7.jpeg", "2in1Laptop8.jpeg",
    ],
    "Netbook": [
        "Netbook.jpeg", "Netbook2.jpeg", "Netbook3.jpeg",
        "Netbook4.jpeg", "Netbook5.jpeg", "Netbook6.jpeg",
    ],
    "Notebook": [
        "Notebook.jpeg", "Notebook2.jpeg", "Notebook3.jpeg", "Notebook4.jpeg", "Notebook5.jpeg",
    ],
    "Workstation": [
        "workstation.jpeg", "workstation2.jpeg", "workstation3.jpeg",
    ],
    "Ultrabook": [
        "ultrabook.jpeg", "ultrabook2.jpeg",
    ],
}

GAMBAR_APPLE = "Macbook.jpeg"
GAMBAR_FALLBACK = "laptop.jpeg"


def load_knowledge_base(kb_path=KB_PATH):
    with open(kb_path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_memory(memory_str):
    # Pisahkan penyimpanan ganda (misal: 256GB SSD + 1TB HDD) dengan konversi 1 TB = 1024 GB
    if not isinstance(memory_str, str) or not memory_str.strip():
        return False, 0, "Unknown"

    bagian = [p.strip() for p in memory_str.split("+") if p.strip()]
    total_gb = 0
    tipe_ditemukan = []

    for item in bagian:
        cocok = re.search(r"(\d+(?:\.\d+)?)\s*(TB|GB)\s*(.*)", item, re.IGNORECASE)
        if not cocok:
            continue

        nilai = float(cocok.group(1))
        satuan = cocok.group(2).upper()
        label = cocok.group(3).strip().upper()

        gb = int(round(nilai * 1024)) if satuan == "TB" else int(round(nilai))
        total_gb += gb

        if "SSD" in label:
            nama_tipe = "SSD"
        elif "HYBRID" in label:
            nama_tipe = "Hybrid"
        elif "FLASH" in label:
            nama_tipe = "Flash Storage"
        elif "HDD" in label:
            nama_tipe = "HDD"
        else:
            nama_tipe = label.title() if label else "Other"

        if nama_tipe not in tipe_ditemukan:
            tipe_ditemukan.append(nama_tipe)

    urutan = {"SSD": 0, "Hybrid": 1, "Flash Storage": 2, "HDD": 3}
    tipe_ditemukan.sort(key=lambda t: urutan.get(t, 99))

    has_ssd = "SSD" in tipe_ditemukan
    storage_type = " + ".join(tipe_ditemukan) if tipe_ditemukan else "Unknown"
    return has_ssd, total_gb, storage_type


def parse_screen_resolution(res_str):
    # Ambil dimensi piksel agar label anomali 'IPS Panel Full HD 1366x768' tetap akurat
    teks = str(res_str or "").strip()
    besar = teks.upper()

    is_ips = "IPS" in besar
    is_touchscreen = "TOUCHSCREEN" in besar

    cocok = re.search(r"(\d{3,4})\s*x\s*(\d{3,4})", teks, re.IGNORECASE)
    if cocok:
        lebar = int(cocok.group(1))
        tinggi = int(cocok.group(2))
        resolution_px = f"{lebar}x{tinggi}"
    else:
        lebar, tinggi = 0, 0
        resolution_px = "Unknown"

    is_full_hd_plus = lebar >= 1920 and tinggi >= 1080
    is_qhd_plus = lebar >= 2560 and tinggi >= 1440
    is_4k = lebar >= 3840 and tinggi >= 2160

    if is_4k:
        res_tier = "4K UHD"
    elif is_qhd_plus or (lebar >= 2256 and tinggi >= 1440):
        res_tier = "QHD / Retina"
    elif is_full_hd_plus:
        res_tier = "Full HD"
    elif lebar >= 1440:
        res_tier = "HD+"
    else:
        res_tier = "HD"

    return {
        "is_ips": is_ips,
        "is_touchscreen": is_touchscreen,
        "is_full_hd_plus": is_full_hd_plus,
        "is_qhd_plus": is_qhd_plus,
        "is_4k": is_4k,
        "resolution_px": resolution_px,
        "res_width": lebar,
        "res_height": tinggi,
        "resolution_tier": res_tier,
    }


def classify_gpu(company, gpu_type):
    # Klasifikasi GPU menjadi (is_dedicated_gpu, gpu_tier, gpu_score)
    comp = str(company or "").strip().upper()
    bersih = (
        str(gpu_type or "")
        .replace("<U+039C>", "M")
        .replace("\u039c", "M")
        .replace("\u03bc", "M")
        .strip()
    )
    kode = re.sub(r"\s+", "", bersih.upper())

    if comp == "INTEL":
        if "IRISPRO" in kode:
            return False, "Entry", 0.34
        if "IRISPLUS" in kode or "IRISGRAPHICS" in kode:
            return False, "Entry", 0.31
        if "UHDGRAPHICS620" in kode or "HDGRAPHICS630" in kode:
            return False, "Entry", 0.27
        if any(k in kode for k in ("620", "615", "6000", "540", "530", "520")):
            return False, "Entry", 0.24
        if any(k in kode for k in ("515", "510", "5300", "505", "500")):
            return False, "Entry", 0.20
        return False, "Entry", 0.16

    if comp == "ARM":
        return False, "Entry", 0.15

    if comp == "NVIDIA":
        if "GTX1080" in kode:
            return True, "High", 1.00
        if "GTX980SLI" in kode:
            return True, "High", 0.98
        if "GTX1070" in kode:
            return True, "High", 0.95
        if "GTX1060" in kode:
            return True, "High", 0.89
        if "GTX980M" in kode:
            return True, "High", 0.84
        if "GTX980" in kode:
            return True, "High", 0.88
        if "QUADROM3000M" in kode or "QUADRO3000M" in kode:
            return True, "High", 0.85
        if "QUADROM2200" in kode:
            return True, "High", 0.82
        if "GTX970M" in kode:
            return True, "High", 0.79
        if "QUADROM2000M" in kode:
            return True, "High", 0.79

        if "GTX1050TI" in kode:
            return True, "Mid", 0.77
        if "GTX1050" in kode:
            return True, "Mid", 0.71
        if "QUADROM1200" in kode:
            return True, "Mid", 0.70
        if "GTX965M" in kode:
            return True, "Mid", 0.66
        if "GTX960" in kode or "GEFORCE960M" in kode:
            return True, "Mid", 0.63
        if "QUADROM1000M" in kode:
            return True, "Mid", 0.64
        if "GTX950M" in kode:
            return True, "Mid", 0.59
        if "QUADROM620" in kode:
            return True, "Mid", 0.60
        if "QUADROM520M" in kode or "QUADROM500M" in kode:
            return True, "Mid", 0.54

        if "MX150" in kode or "150MX" in kode:
            return True, "Entry", 0.50
        if "MX130" in kode:
            return True, "Entry", 0.45
        if "940" in kode:
            return True, "Entry", 0.42
        if "930" in kode:
            return True, "Entry", 0.38
        return True, "Entry", 0.35

    if comp == "AMD":
        if "RX580" in kode:
            return True, "High", 0.90
        if "FIREPROW6150M" in kode:
            return True, "High", 0.80

        if "RX560" in kode:
            return True, "Mid", 0.70
        if "RADEONPRO560" in kode:
            return True, "Mid", 0.69
        if "RADEONPRO555" in kode or "RADEONPRO455" in kode:
            return True, "Mid", 0.63
        if "RX550" in kode or "R9M385" in kode:
            return True, "Mid", 0.60
        if "FIREPROW5130M" in kode:
            return True, "Mid", 0.58
        if "FIREPROW4190M" in kode:
            return True, "Mid", 0.54

        if "RX540" in kode or "RADEON540" in kode:
            return True, "Entry", 0.48
        if "RADEON530" in kode:
            return True, "Entry", 0.42
        if "RADEON520" in kode:
            return True, "Entry", 0.38
        if "R17M" in kode:
            return True, "Entry", 0.40
        if re.search(r"R7M\d+", kode):
            return True, "Entry", 0.43
        if re.search(r"R5M\d+", kode) or "R5430" in kode or "R5520" in kode:
            return True, "Entry", 0.37

        if "R7" in kode:
            return False, "Entry", 0.25
        if "R5" in kode:
            return False, "Entry", 0.22
        if "R4" in kode:
            return False, "Entry", 0.19
        return False, "Entry", 0.17

    return False, "Entry", 0.20


def classify_cpu(company, cpu_type, freq_ghz):
    # Klasifikasi CPU menjadi (cpu_tier, cpu_score)
    comp = str(company or "").strip().upper()
    teks = str(cpu_type or "").strip().upper()
    kode = teks.replace(" ", "")
    bonus_freq = min(max((float(freq_ghz or 1.5) - 1.5) * 0.03, 0.0), 0.05)

    if comp == "SAMSUNG":
        return "Entry", 0.18
    if "XEON" in teks:
        return "High", min(1.00, 0.97 + bonus_freq)
    if "RYZEN 1700" in teks:
        return "High", 0.95
    if "RYZEN 1600" in teks:
        return "High", 0.90

    if "CORE I7" in teks:
        if any(k in kode for k in ("7820HK", "7820HQ")):
            return "High", 0.96
        if "7700HQ" in kode:
            return "High", 0.92
        if any(k in kode for k in ("6820HK", "6920HQ")):
            return "High", 0.90
        if any(k in kode for k in ("8650U", "8550U")):
            return "High", 0.89
        if any(k in kode for k in ("6820HQ", "6700HQ")):
            return "High", 0.86
        if any(k in kode for k in ("7660U", "7600U", "7560U", "7500U")):
            return "High", 0.78
        if any(k in kode for k in ("6600U", "6560U", "6500U")):
            return "High", 0.72
        if "7Y75" in kode:
            return "High", 0.69
        return "High", min(0.86, 0.77 + bonus_freq)

    if "CORE I5" in teks:
        if "8250U" in kode:
            return "Mid", 0.79
        if any(k in kode for k in ("7440HQ", "7300HQ")):
            return "Mid", 0.78
        if any(k in kode for k in ("6440HQ", "6300HQ")):
            return "Mid", 0.73
        if any(k in kode for k in ("7500U", "7300U", "7200U")):
            return "Mid", 0.65
        if any(k in kode for k in ("6300U", "6260U", "6200U")):
            return "Mid", 0.59
        if any(k in kode for k in ("7Y57", "7Y54")):
            return "Mid", 0.55
        return "Mid", min(0.72, 0.64 + bonus_freq)

    if "AMD" in comp and "FX" in teks:
        return "Mid", 0.58 if "9830" in kode else 0.54
    if "AMD" in comp and "A12" in teks:
        return "Mid", 0.52

    if "CORE I3" in teks:
        if "7130U" in kode or "7100U" in kode:
            return "Entry", 0.50
        return "Entry", 0.44
    if "CORE M" in teks:
        if "M7" in kode or "6Y75" in kode:
            return "Entry", 0.44
        if "6Y54" in kode:
            return "Entry", 0.41
        return "Entry", 0.38
    if "A10" in teks:
        return "Entry", 0.45
    if "A9" in teks:
        return "Entry", 0.39
    if "A8" in teks:
        return "Entry", 0.37
    if "A6" in teks:
        return "Entry", 0.32
    if "A4" in teks:
        return "Entry", 0.28
    if "PENTIUM" in teks:
        return "Entry", 0.34 if "QUAD" in teks else 0.30
    if "CELERON" in teks:
        return "Entry", 0.27 if "QUAD" in teks else 0.23
    if "E-SERIES" in teks:
        return "Entry", 0.22
    if "ATOM" in teks:
        return "Entry", 0.20

    return "Entry", 0.25


def estimate_upgradeability(company, product, type_name, weight_kg):
    # Estimasi potensi upgrade RAM & SSD berbasis kelas perangkat dan lini produk
    comp = str(company or "").strip().lower()
    prod = str(product or "").strip().lower()
    tname = str(type_name or "").strip()
    berat = float(weight_kg or 2.0)

    # Laptop tertutup / soldered penuh (Apple, Surface, Chromebook, Netbook)
    if comp in ("apple", "microsoft", "google") or tname == "Netbook" or "chromebook" in prod or "surface" in prod:
        return False, False, 0.20, "RAM & SSD Permanen"

    # Gaming & Workstation standar umumnya menyediakan 2 slot RAM SO-DIMM + slot SSD M.2/SATA
    if tname in ("Gaming", "Workstation"):
        if "blade stealth" in prod or berat <= 1.45:
            return False, True, 0.55, "SSD Upgradeable (RAM Soldered)"
        return True, True, 1.00, "RAM & SSD Upgradeable"

    # Ultraportable sangat tipis umumnya RAM tersolder di motherboard, hanya SSD yang bisa diganti
    soldered_thin = (
        "xps 13", "spectre", "yoga 9", "zenbook ux3", "ux305", "ux390",
        "envy 13", "swift 7", "gram", "matebook", "pixelbook", "folio", "x1 carbon",
    )
    if berat <= 1.38 or any(k in prod for k in soldered_thin):
        return False, True, 0.48, "SSD Upgradeable (RAM Soldered)"

    # Notebook standar atau lini bisnis modular (ThinkPad T/L/E/P/W, Latitude, ProBook, dll.)
    modular_lines = (
        "thinkpad", "latitude", "precision", "probook", "elitebook",
        "zbook", "inspiron", "vostro", "aspire", "ideapad", "pavilion",
    )
    if tname == "Notebook" and (berat >= 1.75 or any(k in prod for k in modular_lines)):
        return True, True, 0.92, "RAM & SSD Upgradeable"
    if any(k in prod for k in ("thinkpad t", "thinkpad l", "thinkpad e", "thinkpad p", "elitebook", "probook", "latitude")):
        return True, True, 0.90, "RAM & SSD Upgradeable"

    # Ultrabook & 2-in-1 kelas menengah umumnya SSD bisa di-upgrade, RAM terbatas/sebagian soldered
    return False, True, 0.58, "SSD Upgradeable (RAM Terbatas)"


def map_os_group(opsys, os_groups):
    val = str(opsys or "").strip()
    for nama_grup, daftar in os_groups.items():
        if val in daftar:
            return nama_grup
    return "Lainnya"


def map_image_path(row_idx, company, product, type_name, images_dir=IMAGES_DIR):
    # Apple selalu pakai Macbook.jpeg, lainnya pilih variasi kategori secara deterministik
    if str(company or "").strip().lower() == "apple":
        if os.path.isfile(os.path.join(images_dir, GAMBAR_APPLE)):
            return "assets/images/" + GAMBAR_APPLE

    daftar_gambar = GAMBAR_PER_KATEGORI.get(str(type_name or "").strip(), [])
    tersedia = [f for f in daftar_gambar if os.path.isfile(os.path.join(images_dir, f))]
    if tersedia:
        kunci = f"{row_idx}|{company}|{product}|{type_name}"
        angka = sum((i + 1) * ord(ch) for i, ch in enumerate(kunci))
        dipilih = tersedia[angka % len(tersedia)]
        return "assets/images/" + dipilih

    return "assets/images/" + GAMBAR_FALLBACK


def resolve_image_path(rel_path):
    return os.path.join(BASE_DIR, rel_path.replace("/", os.sep))


def format_idr(amount):
    return "Rp " + f"{int(round(amount)):,}".replace(",", ".")


def format_eur(amount):
    return "€" + f"{float(amount):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def load_and_preprocess_data(csv_path=DATA_PATH, kb=None, images_dir=IMAGES_DIR):
    kb_data = kb if kb is not None else load_knowledge_base()
    kurs = float(kb_data.get("metadata", {}).get("exchange_rate_eur_to_idr", KURS_EUR_IDR))
    os_groups = kb_data.get("os_groups", {})

    df = pd.read_csv(csv_path, encoding="utf-8-sig")

    # Rapikan spasi dan karakter khusus
    df["Company"] = df["Company"].astype(str).str.strip()
    df["Product"] = df["Product"].astype(str).str.strip()
    df["TypeName"] = df["TypeName"].astype(str).str.strip()
    df["Memory_clean"] = df["Memory"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df["GPU_Type_clean"] = (
        df["GPU_Type"]
        .astype(str)
        .str.replace("<U+039C>", "M", regex=False)
        .str.replace("\u039c", "M", regex=False)
        .str.replace("\u03bc", "M", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    df["CPU_Type_clean"] = df["CPU_Type"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()

    # Konversi kolom numerik
    df["Inches"] = pd.to_numeric(df["Inches"], errors="coerce")
    df["CPU_Frequency (GHz)"] = pd.to_numeric(df["CPU_Frequency (GHz)"], errors="coerce")
    df["RAM (GB)"] = pd.to_numeric(df["RAM (GB)"], errors="coerce").astype(int)
    df["Weight (kg)"] = pd.to_numeric(df["Weight (kg)"], errors="coerce")
    df["Price (Euro)"] = pd.to_numeric(df["Price (Euro)"], errors="coerce")

    df["laptop_id"] = df.index.astype(int)
    df["display_name"] = [
        prod if prod.lower().startswith(comp.lower() + " ") else f"{comp} {prod}"
        for comp, prod in zip(df["Company"], df["Product"])
    ]
    df["price_idr"] = (df["Price (Euro)"] * kurs).round(0).astype(int)

    # Ekstraksi fitur Memory
    mem_hasil = [parse_memory(m) for m in df["Memory_clean"]]
    df["has_ssd"] = [m[0] for m in mem_hasil]
    df["total_storage_gb"] = [m[1] for m in mem_hasil]
    df["storage_type"] = [m[2] for m in mem_hasil]

    # Ekstraksi fitur ScreenResolution
    res_hasil = [parse_screen_resolution(r) for r in df["ScreenResolution"]]
    for kolom in ("is_ips", "is_touchscreen", "is_full_hd_plus", "is_qhd_plus", "is_4k",
                  "resolution_px", "res_width", "res_height", "resolution_tier"):
        df[kolom] = [r[kolom] for r in res_hasil]

    # Klasifikasi GPU dan CPU
    gpu_hasil = [classify_gpu(c, g) for c, g in zip(df["GPU_Company"], df["GPU_Type_clean"])]
    df["is_dedicated_gpu"] = [g[0] for g in gpu_hasil]
    df["gpu_tier"] = [g[1] for g in gpu_hasil]
    df["gpu_score"] = [g[2] for g in gpu_hasil]
    df["gpu_full"] = df["GPU_Company"].astype(str).str.strip() + " " + df["GPU_Type_clean"]

    cpu_hasil = [
        classify_cpu(c, t, f)
        for c, t, f in zip(df["CPU_Company"], df["CPU_Type_clean"], df["CPU_Frequency (GHz)"])
    ]
    df["cpu_tier"] = [c[0] for c in cpu_hasil]
    df["cpu_score"] = [c[1] for c in cpu_hasil]
    df["cpu_full"] = df["CPU_Company"].astype(str).str.strip() + " " + df["CPU_Type_clean"]

    # Estimasi upgradeability (slot RAM & SSD)
    upg_hasil = [
        estimate_upgradeability(c, p, t, w)
        for c, p, t, w in zip(df["Company"], df["Product"], df["TypeName"], df["Weight (kg)"])
    ]
    df["ram_upgradeable"] = [u[0] for u in upg_hasil]
    df["storage_upgradeable"] = [u[1] for u in upg_hasil]
    df["upgrade_score"] = [u[2] for u in upg_hasil]
    df["upgrade_label"] = [u[3] for u in upg_hasil]

    # Kelompok OS dan pemetaan gambar
    df["os_group"] = [map_os_group(x, os_groups) for x in df["OpSys"]]
    df["image_path"] = [
        map_image_path(idx, comp, prod, tname, images_dir=images_dir)
        for idx, comp, prod, tname in zip(df["laptop_id"], df["Company"], df["Product"], df["TypeName"])
    ]

    return df
