# Pengujian sederhana fungsi preprocessing dan rekomendasi LaptopKu
import os

from preprocessing import (
    classify_gpu,
    format_eur,
    format_idr,
    load_and_preprocess_data,
    load_knowledge_base,
    map_image_path,
    parse_memory,
    parse_screen_resolution,
    resolve_image_path,
)
from recommender import LaptopKuRecommender


def jalankan_pengujian():
    kb = load_knowledge_base()
    df = load_and_preprocess_data(kb=kb)
    engine = LaptopKuRecommender(df=df, kb=kb)

    # 1. Cek kelengkapan dataset & gambar
    assert len(df) == 1275, "Jumlah baris harus 1275"
    for col in ("Company", "Product", "TypeName", "RAM (GB)", "Weight (kg)", "price_idr", "image_path"):
        assert int(df[col].isna().sum()) == 0, f"Ada nilai kosong pada {col}"

    gambar_hilang = [p for p in df["image_path"] if not os.path.isfile(resolve_image_path(p))]
    assert len(gambar_hilang) == 0, f"Ada gambar tidak ditemukan: {gambar_hilang[:3]}"

    apple_df = df[df["Company"] == "Apple"]
    assert len(apple_df) == 21
    assert all(p.endswith("/Macbook.jpeg") for p in apple_df["image_path"])
    assert map_image_path(0, "BrandX", "ModelX", "TipeBaru") == "assets/images/laptop.jpeg"
    assert not df["GPU_Type_clean"].str.contains("<U+039C>", regex=False).any()

    # 2. Cek ekstraksi fitur kasus khusus
    assert parse_memory("256GB SSD +  1TB HDD") == (True, 1280, "SSD + HDD")
    assert parse_memory("512GB SSD +  512GB SSD") == (True, 1024, "SSD")
    res_anomali = parse_screen_resolution("IPS Panel Full HD 1366x768")
    assert res_anomali["is_ips"] is True and res_anomali["is_full_hd_plus"] is False
    assert classify_gpu("Nvidia", "GeForce GTX 960<U+039C>")[:2] == (True, "Mid")
    assert classify_gpu("AMD", "Radeon R5 Graphics")[:2] == (False, "Entry")

    # 3. Cek total bobot setiap profil = 1.0
    for nama_uc, uc in kb["use_cases"].items():
        total_bobot = sum(uc["weights"].values())
        assert abs(total_bobot - 1.0) < 1e-5, f"Total bobot {nama_uc} bukan 1.0"

    # 4. Skenario Gaming & urutan 5 tag benchmark game
    res_gaming = engine.recommend({
        "use_case": "Gaming",
        "max_budget_idr": 24_000_000,
        "mobility": "Bebas (Sering di meja)",
        "os_pref": "Windows",
        "require_ssd": True,
        "require_dedicated_gpu": True,
        "top_n": 5,
    })
    assert res_gaming["relaxed"] is False and res_gaming["strict_match_count"] > 0
    assert [c["name"] for c in res_gaming["items"][0]["capabilities"]] == [
        "Genshin Impact", "GTA V", "EA Sports FC 26", "Elden Ring", "Cyberpunk 2077"
    ]

    # 5. Skenario Desain / Arsitektur / Editing (lintas kategori & 3 software berat)
    res_desain = engine.recommend({
        "use_case": "Desain / Arsitektur / Editing",
        "max_budget_idr": 28_000_000,
        "mobility": "Sedang (≤ 2,2 kg)",
        "require_ssd": True,
        "require_ips": True,
        "require_dedicated_gpu": True,
        "top_n": 5,
    })
    assert res_desain["relaxed"] is False
    assert [c["name"] for c in res_desain["items"][0]["capabilities"]] == [
        "AutoCAD / 3D Rendering", "Blender 3D", "Premiere Pro 4K"
    ]
    kategori_desain = {it["laptop"]["TypeName"] for it in res_desain["items"]}
    assert len(kategori_desain) >= 2, f"Desain harus lintas kategori, dapat: {kategori_desain}"

    # 6. Skenario Kuliah / Kantor (tidak boleh ada tag game & tidak ada kode [R-] di alasan natural)
    res_kuliah = engine.recommend({
        "use_case": "Kuliah / Kantor",
        "max_budget_idr": 15_000_000,
        "mobility": "Sedang (≤ 2,2 kg)",
        "top_n": 5,
    })
    assert res_kuliah["relaxed"] is False
    for it in res_kuliah["items"]:
        assert it["capability_group"] != "gaming"
        for alasan in it["human_reasons"]:
            assert "[R-" not in alasan

    # 7. Skenario Mobilitas Tinggi & Programming
    res_mob = engine.recommend({
        "use_case": "Mobilitas Tinggi",
        "max_budget_idr": 16_000_000,
        "mobility": "Ringan (≤ 1,6 kg)",
        "require_ssd": True,
        "top_n": 5,
    })
    assert res_mob["relaxed"] is False
    assert all(it["laptop"]["Weight (kg)"] <= 1.6 for it in res_mob["items"])

    res_prog = engine.recommend({
        "use_case": "Programming",
        "max_budget_idr": 20_000_000,
        "mobility": "Sedang (≤ 2,2 kg)",
        "require_ssd": True,
        "top_n": 5,
    })
    assert res_prog["relaxed"] is False
    assert all(it["laptop"]["RAM (GB)"] >= 8 for it in res_prog["items"])

    # 8. Skenario Constraint Relaxation (syarat ketat -> 0 ketat -> relaksasi otomatis)
    res_relax = engine.recommend({
        "use_case": "Gaming",
        "max_budget_idr": 14_000_000,
        "mobility": "Super Ringan (≤ 1,3 kg)",
        "os_pref": "Windows",
        "require_ssd": True,
        "require_ips": True,
        "require_touchscreen": True,
        "require_dedicated_gpu": True,
        "top_n": 5,
    })
    assert res_relax["strict_match_count"] == 0
    assert res_relax["relaxed"] is True
    assert len(res_relax["items"]) > 0

    # 9. Pencarian katalog & Pilihan Teratas
    assert len(engine.search_catalog(keyword="ThinkPad")) > 20
    assert len(engine.search_catalog(category_filter="Apple / MacBook")) == 21
    for seg in ("Top Gaming", "Top Tipis & Ringan", "Top Hemat Kuliah", "Top Desain & Workstation"):
        assert len(engine.get_top_picks(seg, count=3)) == 3

    print("Semua 9 pengujian LaptopKu LULUS!\n")

    # Ringkasan hasil skenario utama
    for judul, res in [
        ("Kuliah / Kantor (Rp 15 jt)", res_kuliah),
        ("Gaming (Rp 24 jt, Windows, SSD)", res_gaming),
        ("Mobilitas Tinggi (Rp 16 jt, <=1.6 kg, SSD)", res_mob),
        ("Desain / Arsitektur / Editing (Rp 28 jt, IPS, SSD)", res_desain),
        ("Programming (Rp 20 jt, SSD)", res_prog),
        ("Uji Constraint Relaxation (Gaming, Rp 14 jt, <=1.3 kg, IPS+Touch+SSD)", res_relax),
    ]:
        print(f"[{judul}] strict={res['strict_match_count']} | final={res['final_candidate_count']} | relaxed={res['relaxed']}")
        if res["relaxation_log"]:
            for s in res["relaxation_log"]:
                print(f"  -> {s['id']}: {s['message']} (kandidat={s['found_count']})")
        for it in res["items"][:3]:
            l = it["laptop"]
            caps = ", ".join(f"{'✓' if c['passed'] else '✕'} {c['name']}" for c in it["capabilities"])
            print(
                f"  #{it['rank']} {l['display_name']} [{l['TypeName']}] | "
                f"{format_idr(l['price_idr'])} ({format_eur(l['Price (Euro)'])}) | "
                f"{it['match_score_pct']:.1f}% | {l['cpu_full']} | {l['RAM (GB)']}GB | "
                f"{l['Memory_clean']} | {l['gpu_full']} | {l['Weight (kg)']}kg"
            )
            if caps:
                print(f"      Benchmark: {caps}")
        print()


if __name__ == "__main__":
    jalankan_pengujian()
