# Mesin rekomendasi berbasis pengetahuan (KBRS) untuk LaptopKu
import math
import pandas as pd

from preprocessing import format_eur, format_idr

KODE_ATURAN_USE_CASE = {
    "Kuliah / Kantor": ("R-08", "R-09"),
    "Gaming": ("R-10", "R-11"),
    "Desain / Arsitektur / Editing": ("R-12", "R-13"),
    "Programming": ("R-14", "R-15"),
    "Mobilitas Tinggi": ("R-16", "R-17"),
}


def turunkan_tier(tier):
    return "Mid" if tier == "High" else "Entry"


class LaptopKuRecommender:
    def __init__(self, df, kb):
        self.df = df.copy()
        self.kb = kb
        self.cpu_order = kb["tier_hierarchies"]["cpu_tier"]
        self.gpu_order = kb["tier_hierarchies"]["gpu_tier"]

        self.df["_cpu_rank"] = self.df["cpu_tier"].map(self.cpu_order).fillna(1).astype(int)
        self.df["_gpu_rank"] = self.df["gpu_tier"].map(self.gpu_order).fillna(1).astype(int)
        self.min_price_idr = int(self.df["price_idr"].min())
        self.max_price_idr = int(self.df["price_idr"].max())

    def evaluate_capabilities(self, laptop, use_case=None):
        # Evaluasi benchmark game (Gaming) atau software berat (Desain / Workstation)
        kategori = str(laptop.get("TypeName", ""))
        grup = None

        if use_case == "Gaming":
            grup = "gaming"
        elif use_case == "Desain / Arsitektur / Editing":
            grup = "creative_workstation"
        elif use_case is None:
            if kategori == "Gaming":
                grup = "gaming"
            elif kategori == "Workstation":
                grup = "creative_workstation"
        elif kategori == "Workstation":
            grup = "creative_workstation"

        if grup is None:
            return None, []

        aturan = self.kb.get("capability_benchmarks", {}).get(grup, [])
        ram = int(laptop.get("RAM (GB)", 0))
        cpu_rank = self.cpu_order.get(str(laptop.get("cpu_tier", "Entry")), 1)
        gpu_score = float(laptop.get("gpu_score", 0.0))
        is_ded = bool(laptop.get("is_dedicated_gpu", False))
        has_ssd = bool(laptop.get("has_ssd", False))
        ram_upg = bool(laptop.get("ram_upgradeable", False))
        sto_upg = bool(laptop.get("storage_upgradeable", False))

        hasil = []
        for r in sorted(aturan, key=lambda x: x.get("order", 99)):
            min_ram = int(r.get("min_ram_gb", 4))
            min_cpu_rank = self.cpu_order.get(str(r.get("min_cpu_tier", "Entry")), 1)
            need_ded = bool(r.get("require_dedicated_gpu", False))
            need_ssd = bool(r.get("require_ssd", False))

            core_hw_ok = (
                cpu_rank >= min_cpu_rank
                and gpu_score >= float(r.get("min_gpu_score", 0.0)) - 1e-9
                and ((not need_ded) or is_ded)
            )
            ram_ok = ram >= min_ram
            ssd_ok = (not need_ssd) or has_ssd
            lolos = core_hw_ok and ram_ok and ssd_ok

            blocked_by_ram = (not lolos) and core_hw_ok and (not ram_ok)
            blocked_by_ssd = (not lolos) and core_hw_ok and (not ssd_ok)
            upgrade_fixable = (
                (not lolos)
                and core_hw_ok
                and ((not blocked_by_ram) or ram_upg)
                and ((not blocked_by_ssd) or sto_upg)
            )

            hasil.append({
                "id": r["id"],
                "name": r["name"],
                "passed": lolos,
                "status_label": "Cocok" if lolos else "Tidak disarankan",
                "requirement_summary": r.get("requirement_summary", ""),
                "blocked_by_ram": blocked_by_ram,
                "blocked_by_ssd": blocked_by_ssd,
                "needed_ram_gb": min_ram,
                "upgrade_fixable": upgrade_fixable,
            })

        return grup, hasil

    def build_upgrade_note(self, laptop, caps):
        # Buat catatan hambatan: bedakan hambatan RAM/SSD (bisa di-upgrade) vs keterbatasan GPU (permanen)
        if not caps:
            return None

        ram_now = int(laptop.get("RAM (GB)", 0))
        ram_upg = bool(laptop.get("ram_upgradeable", False))
        sto_upg = bool(laptop.get("storage_upgradeable", False))

        fixable_ram_only = [c for c in caps if c.get("blocked_by_ram") and not c.get("blocked_by_ssd") and c.get("upgrade_fixable")]
        fixable_ram_ssd = [c for c in caps if c.get("blocked_by_ram") and c.get("blocked_by_ssd") and c.get("upgrade_fixable")]
        fixable_ssd_only = [c for c in caps if c.get("blocked_by_ssd") and not c.get("blocked_by_ram") and c.get("upgrade_fixable")]
        soldered_ram = [c for c in caps if c.get("blocked_by_ram") and not ram_upg]
        gpu_limited = [c for c in caps if (not c["passed"]) and (not c.get("blocked_by_ram")) and (not c.get("blocked_by_ssd"))]

        bagian = []
        if fixable_ram_only:
            target_ram = max(c["needed_ram_gb"] for c in fixable_ram_only)
            target_ram = 16 if target_ram >= 12 else target_ram
            daftar = ", ".join(c["name"] for c in fixable_ram_only)
            bagian.append(
                f"GPU & CPU sudah memadai, hanya tertahan RAM bawaan {ram_now} GB — "
                f"karena mendukung upgrade RAM, menambah RAM ke {target_ram} GB akan membuka dukungan {daftar}."
            )
        if fixable_ram_ssd:
            target_ram = max(c["needed_ram_gb"] for c in fixable_ram_ssd)
            target_ram = 16 if target_ram >= 12 else target_ram
            daftar = ", ".join(c["name"] for c in fixable_ram_ssd)
            bagian.append(
                f"Untuk {daftar}, GPU & CPU sudah cukup — perlu upgrade RAM ke {target_ram} GB dan tambah SSD."
            )
        if fixable_ssd_only and sto_upg:
            daftar = ", ".join(c["name"] for c in fixable_ssd_only)
            bagian.append(
                f"GPU, CPU, & RAM sudah cukup, hanya belum memakai SSD — "
                f"pemasangan SSD akan membuka dukungan {daftar}."
            )
        if not bagian and soldered_ram:
            target_ram = max(c["needed_ram_gb"] for c in soldered_ram)
            daftar = ", ".join(c["name"] for c in soldered_ram)
            bagian.append(
                f"GPU & CPU sebenarnya cukup untuk {daftar}, tetapi tertahan RAM {ram_now} GB "
                f"(butuh ≥ {target_ram} GB) dan model tipis ini umumnya ber-RAM permanen/terbatas."
            )

        if bagian:
            return {"kind": "upgrade", "title": "Catatan Upgrade", "text": " ".join(bagian)}

        if gpu_limited:
            daftar = ", ".join(c["name"] for c in gpu_limited)
            gpu_nama = str(laptop.get("gpu_full", "GPU bawaan"))
            tambahan = (
                " Upgrade RAM/SSD tetap bisa dilakukan untuk kelancaran multitasking & loading."
                if (ram_upg or sto_upg)
                else ""
            )
            return {
                "kind": "hardware",
                "title": "Catatan Batas Hardware",
                "text": f"Batas pada {daftar} berasal dari kelas GPU ({gpu_nama}) yang permanen di laptop dan tidak dapat di-upgrade.{tambahan}",
            }

        return None

    def build_initial_constraints(self, query):
        uc = self.kb["use_cases"][query["use_case"]]
        hc = uc["hard_constraints"]
        mob = self.kb["mobility_profiles"][query["mobility"]]

        max_weight = float(mob["max_weight_kg"])
        weight_source = "mobility"
        if hc.get("max_weight_kg") is not None and float(hc["max_weight_kg"]) < max_weight:
            max_weight = float(hc["max_weight_kg"])
            weight_source = "use_case"

        uc_gpu_ded = bool(hc.get("require_dedicated_gpu", False))
        user_gpu_ded = bool(query.get("require_dedicated_gpu", False))
        if user_gpu_ded and uc_gpu_ded:
            ded_source = "both"
        elif user_gpu_ded:
            ded_source = "user"
        elif uc_gpu_ded:
            ded_source = "use_case"
        else:
            ded_source = "none"

        return {
            "max_price_idr": int(query["max_budget_idr"]),
            "max_weight_kg": round(max_weight, 2),
            "os_pref": query.get("os_pref", "Bebas (Semua OS)"),
            "require_ssd": bool(query.get("require_ssd", False)),
            "require_ips": bool(query.get("require_ips", False)) or bool(hc.get("require_ips", False)),
            "require_touchscreen": bool(query.get("require_touchscreen", False)),
            "require_dedicated_gpu": user_gpu_ded or uc_gpu_ded,
            "require_fhd": bool(hc.get("require_fhd", False)),
            "min_ram_gb": int(hc.get("min_ram_gb", 4)),
            "min_storage_gb": int(hc.get("min_storage_gb", 128)),
            "min_cpu_tier": str(hc.get("min_cpu_tier", "Entry")),
            "min_gpu_tier": str(hc.get("min_gpu_tier", "Entry")),
            "open_fallback": False,
            "weight_source": weight_source,
            "dedicated_gpu_source": ded_source,
        }

    def filter_candidates(self, state):
        if state["open_fallback"]:
            return self.df.copy()

        mask = pd.Series(True, index=self.df.index)
        mask &= self.df["price_idr"] <= state["max_price_idr"]
        mask &= self.df["Weight (kg)"] <= state["max_weight_kg"] + 1e-6

        if state["os_pref"] and state["os_pref"] != "Bebas (Semua OS)":
            mask &= self.df["os_group"] == state["os_pref"]
        if state["require_ssd"]:
            mask &= self.df["has_ssd"]
        if state["require_ips"]:
            mask &= self.df["is_ips"]
        if state["require_touchscreen"]:
            mask &= self.df["is_touchscreen"]
        if state["require_dedicated_gpu"]:
            mask &= self.df["is_dedicated_gpu"]
        if state["require_fhd"]:
            mask &= self.df["is_full_hd_plus"]

        mask &= self.df["RAM (GB)"] >= state["min_ram_gb"]
        mask &= self.df["total_storage_gb"] >= state["min_storage_gb"]
        mask &= self.df["_cpu_rank"] >= self.cpu_order.get(state["min_cpu_tier"], 1)
        mask &= self.df["_gpu_rank"] >= self.gpu_order.get(state["min_gpu_tier"], 1)

        return self.df.loc[mask].copy()

    def apply_relaxation_step(self, step, initial, current):
        key = step["key"]

        if key == "weight_plus_03" and initial["max_weight_kg"] < 4.7:
            new_w = round(initial["max_weight_kg"] + float(step.get("delta_kg", 0.3)), 2)
            if new_w > current["max_weight_kg"]:
                current["max_weight_kg"] = new_w
                return f"Batas berat dilonggarkan +0,3 kg (≤ {initial['max_weight_kg']:.2f} kg → ≤ {new_w:.2f} kg)."

        if key == "budget_plus_15" and initial["max_price_idr"] < self.max_price_idr:
            new_b = int(round(initial["max_price_idr"] * float(step.get("multiplier", 1.15))))
            if new_b > current["max_price_idr"]:
                current["max_price_idr"] = new_b
                return f"Batas budget dilonggarkan +15% ({format_idr(initial['max_price_idr'])} → {format_idr(new_b)})."

        if key == "display_special" and (current["require_touchscreen"] or current["require_ips"]):
            items = []
            if current["require_touchscreen"]:
                current["require_touchscreen"] = False
                items.append("Touchscreen")
            if current["require_ips"]:
                current["require_ips"] = False
                items.append("Panel IPS")
            return f"Syarat wajib {' & '.join(items)} dilonggarkan menjadi opsional."

        if key == "gpu_tier_down" and current["min_gpu_tier"] != "Entry":
            lama = current["min_gpu_tier"]
            current["min_gpu_tier"] = turunkan_tier(lama)
            return f"Kelas GPU minimum diturunkan ({lama} → {current['min_gpu_tier']})."

        if key == "weight_plus_09" and initial["max_weight_kg"] < 4.5:
            new_w = round(initial["max_weight_kg"] + float(step.get("delta_kg", 0.9)), 2)
            if new_w > current["max_weight_kg"]:
                current["max_weight_kg"] = new_w
                return f"Batas berat dilonggarkan hingga ≤ {new_w:.2f} kg."

        if key == "budget_plus_35" and current["max_price_idr"] < self.max_price_idr:
            new_b = int(round(initial["max_price_idr"] * float(step.get("multiplier", 1.35))))
            if new_b > current["max_price_idr"]:
                current["max_price_idr"] = new_b
                return f"Batas budget dilonggarkan +35% (menjadi {format_idr(new_b)})."

        if key == "os" and current["os_pref"] != "Bebas (Semua OS)":
            lama = current["os_pref"]
            current["os_pref"] = "Bebas (Semua OS)"
            return f"Filter sistem operasi ({lama}) dibuka ke semua OS."

        if key == "hardware_special" and (
            current["require_ssd"] or current["require_fhd"] or current["require_dedicated_gpu"]
        ):
            items = []
            if current["require_ssd"]:
                current["require_ssd"] = False
                items.append("SSD")
            if current["require_fhd"]:
                current["require_fhd"] = False
                items.append("Full HD+")
            if current["require_dedicated_gpu"]:
                current["require_dedicated_gpu"] = False
                items.append("GPU Dedicated")
            return f"Syarat wajib {', '.join(items)} dilonggarkan menjadi opsional."

        if key == "use_case_baseline" and (
            current["min_ram_gb"] > 4 or current["min_storage_gb"] > 128 or current["min_cpu_tier"] != "Entry"
        ):
            ubah = []
            if current["min_ram_gb"] > 4:
                ubah.append(f"RAM ≥ {current['min_ram_gb']} GB → ≥ 4 GB")
                current["min_ram_gb"] = 4
            if current["min_storage_gb"] > 128:
                ubah.append(f"Storage ≥ {current['min_storage_gb']} GB → ≥ 128 GB")
                current["min_storage_gb"] = 128
            if current["min_cpu_tier"] != "Entry":
                ubah.append(f"CPU ≥ {current['min_cpu_tier']} → ≥ Entry")
                current["min_cpu_tier"] = "Entry"
            return f"Ambang spesifikasi minimal diturunkan ({'; '.join(ubah)})."

        if key == "open_fallback":
            current["open_fallback"] = True
            current["max_price_idr"] = self.max_price_idr
            current["max_weight_kg"] = 5.0
            return "Menampilkan alternatif terdekat karena seluruh syarat ketat belum menghasilkan kecocokan."

        return None

    def compute_utility(self, row, query, initial, is_open_fallback):
        uc = self.kb["use_cases"][query["use_case"]]
        sp = uc["soft_preferences"]
        weights = uc["weights"]
        mob = self.kb["mobility_profiles"][query["mobility"]]

        # 1. Efisiensi harga (profil performa tidak menghukum pemakaian budget yang pas untuk spek lebih tinggi)
        price = float(row["price_idr"])
        budget = max(float(initial["max_price_idr"]), 1.0)
        is_perf_uc = query["use_case"] in ("Gaming", "Desain / Arsitektur / Editing", "Programming")
        if price <= budget:
            if is_perf_uc:
                price_score = 0.90 + 0.10 * (1.0 - price / budget)
            else:
                price_score = 0.70 + 0.30 * (1.0 - price / budget)
        else:
            over_ratio = (price - budget) / budget
            price_score = max(0.0, 0.55 * math.exp(-2.2 * over_ratio))

        # 2. CPU dan GPU (bonus GPU profesional khusus Desain / Arsitektur / Editing)
        cpu_score = float(row["cpu_score"])
        gpu_score = float(row["gpu_score"])
        if query["use_case"] == "Desain / Arsitektur / Editing":
            gpu_upper = str(row.get("gpu_full", "")).upper()
            if any(pro in gpu_upper for pro in ("QUADRO", "FIREPRO", "RADEON PRO")):
                gpu_score = min(1.0, gpu_score + 0.14)

        # 3. RAM
        ram = float(row["RAM (GB)"])
        ideal_ram = float(sp["ideal_ram_gb"])
        if ram >= ideal_ram * 2:
            ram_score = 1.0
        elif ram >= ideal_ram:
            ram_score = 0.88 + 0.12 * ((ram - ideal_ram) / max(ideal_ram, 1.0))
        else:
            ram_score = max(0.15, 0.88 * (math.log2(max(ram, 2.0)) / math.log2(max(ideal_ram, 4.0))))

        # 4. Storage dan SSD
        storage = float(row["total_storage_gb"])
        ideal_storage = float(sp["ideal_storage_gb"])
        if storage >= ideal_storage * 1.5:
            cap_score = 0.65
        elif storage >= ideal_storage:
            cap_score = 0.56 + 0.09 * ((storage - ideal_storage) / max(ideal_storage * 0.5, 1.0))
        else:
            cap_score = max(0.10, 0.56 * (math.log2(max(storage, 32.0)) / math.log2(max(ideal_storage, 128.0))))

        if sp.get("prefer_ssd", True) or query.get("require_ssd", False):
            if bool(row["has_ssd"]):
                speed_score = 0.35
            elif "Flash" in str(row["storage_type"]) and str(row["Company"]).lower() == "apple":
                speed_score = 0.28
            elif "Hybrid" in str(row["storage_type"]):
                speed_score = 0.18
            elif "Flash" in str(row["storage_type"]):
                speed_score = 0.14
            else:
                speed_score = 0.06
        else:
            speed_score = 0.35 if bool(row["has_ssd"]) else 0.20
        storage_score = min(1.0, cap_score + speed_score)

        # 5. Portabilitas
        weight = float(row["Weight (kg)"])
        ideal_w = min(float(sp["ideal_weight_kg"]), float(mob["ideal_weight_kg"]))
        if weight <= ideal_w:
            port_score = 1.0
        else:
            span = max(3.6 - ideal_w, 1.0)
            port_score = max(0.08, 1.0 - 0.92 * ((weight - ideal_w) / span))

        # 6. Layar
        res_base = {"4K UHD": 0.55, "QHD / Retina": 0.50, "Full HD": 0.42, "HD+": 0.24, "HD": 0.14}.get(
            str(row["resolution_tier"]), 0.20
        )
        want_ips = bool(sp.get("prefer_ips", False)) or bool(query.get("require_ips", False))
        want_touch = bool(sp.get("prefer_touchscreen", False)) or bool(query.get("require_touchscreen", False))
        ips_w = 0.30 if want_ips else 0.16
        touch_w = 0.15 if want_touch else 0.05
        max_disp = 0.55 + ips_w + touch_w
        disp_raw = res_base + (ips_w if bool(row["is_ips"]) else 0.0) + (touch_w if bool(row["is_touchscreen"]) else 0.0)
        display_score = min(1.0, disp_raw / max_disp)

        # 7. Kesesuaian kategori
        tname = str(row["TypeName"])
        if tname in sp["preferred_categories"]:
            cat_score = 1.0
        elif tname in sp["secondary_categories"]:
            cat_score = 0.72
        else:
            cat_score = 0.42

        # 8. Kemampuan menjalankan game/software target & potensi upgrade RAM/SSD
        _, caps = self.evaluate_capabilities(row, use_case=query["use_case"])
        if caps:
            n_pass = sum(1 for c in caps if c["passed"])
            n_fix = sum(1 for c in caps if c.get("upgrade_fixable", False))
            cap_score_total = min(1.0, (n_pass + 0.25 * n_fix) / len(caps))
        else:
            cap_score_total = 0.0

        upgrade_score = float(row.get("upgrade_score", 0.5))

        subs = {
            "price_value": price_score,
            "cpu": cpu_score,
            "gpu": gpu_score,
            "ram": ram_score,
            "storage": storage_score,
            "portability": port_score,
            "display": display_score,
            "category": cat_score,
            "capability": cap_score_total,
            "upgradeability": upgrade_score,
        }
        raw_utility = sum(weights.get(k, 0.0) * v for k, v in subs.items())

        # Hitung penalti per item jika ada batasan awal yang dilonggarkan
        penalty = 0.0
        if price > budget:
            over_pct = (price - budget) / budget
            penalty += min(0.35 if is_open_fallback else 0.16, 0.05 + over_pct * (0.35 if is_open_fallback else 0.22))
        if weight > initial["max_weight_kg"] + 1e-6:
            over_kg = weight - initial["max_weight_kg"]
            penalty += min(0.18, 0.03 + over_kg * 0.08)
        if initial["os_pref"] != "Bebas (Semua OS)" and str(row["os_group"]) != initial["os_pref"]:
            penalty += 0.06
        if initial["require_ssd"] and not bool(row["has_ssd"]):
            penalty += 0.07
        if initial["require_ips"] and not bool(row["is_ips"]):
            penalty += 0.05
        if initial["require_touchscreen"] and not bool(row["is_touchscreen"]):
            penalty += 0.06
        if initial["require_dedicated_gpu"] and not bool(row["is_dedicated_gpu"]):
            penalty += 0.12 if query["use_case"] in ("Gaming", "Desain / Arsitektur / Editing") else 0.08
        if initial["require_fhd"] and not bool(row["is_full_hd_plus"]):
            penalty += 0.05
        if int(row["RAM (GB)"]) < initial["min_ram_gb"]:
            penalty += 0.07
        if int(row["total_storage_gb"]) < initial["min_storage_gb"]:
            penalty += 0.05
        if int(row["_cpu_rank"]) < self.cpu_order.get(initial["min_cpu_tier"], 1):
            penalty += 0.06
        if int(row["_gpu_rank"]) < self.gpu_order.get(initial["min_gpu_tier"], 1):
            penalty += 0.07

        breakdown_pct = {k: round(v * 100.0, 1) for k, v in subs.items()}
        return raw_utility, penalty, breakdown_pct

    def build_explanation(self, row, query, initial):
        uc = self.kb["use_cases"][query["use_case"]]
        sp = uc["soft_preferences"]
        hc_id, sc_id = KODE_ATURAN_USE_CASE[query["use_case"]]

        human_reasons = []
        satisfied = []
        highlights = []
        relaxed_notes = []

        price = int(row["price_idr"])
        eur = float(row["Price (Euro)"])
        weight = float(row["Weight (kg)"])

        # Harga
        is_perf_uc = query["use_case"] in ("Gaming", "Desain / Arsitektur / Editing", "Programming")
        if price <= initial["max_price_idr"]:
            hemat = initial["max_price_idr"] - price
            extra = f" (hemat {format_idr(hemat)})" if hemat >= 500_000 else ""
            satisfied.append(
                f"[R-01] Harga {format_idr(price)} ({format_eur(eur)}) berada dalam batas anggaran {format_idr(initial['max_price_idr'])}{extra}."
            )
            if not is_perf_uc:
                if hemat >= 1_500_000:
                    human_reasons.append(f"Masih di bawah budget, hemat {format_idr(hemat)}.")
                else:
                    human_reasons.append(f"Harga {format_idr(price)} pas di batas anggaran pilihanmu.")
        else:
            selisih = price - initial["max_price_idr"]
            persen = (selisih / max(initial["max_price_idr"], 1)) * 100.0
            relaxed_notes.append(f"Harga melebihi batas awal sebesar {format_idr(selisih)} (+{persen:.1f}%).")

        # Bobot
        mob_rule = self.kb["mobility_profiles"][query["mobility"]]["rule_id"]
        if weight <= initial["max_weight_kg"] + 1e-6:
            tag_berat = hc_id if initial["weight_source"] == "use_case" else f"R-02/{mob_rule}"
            satisfied.append(f"[{tag_berat}] Bobot {weight:.2f} kg memenuhi batas mobilitas ≤ {initial['max_weight_kg']:.2f} kg.")
            if weight <= 1.4:
                human_reasons.append(f"Sangat ringan di {weight:.2f} kg, praktis dibawa seharian.")
            elif weight <= 2.0 and query["use_case"] in ("Kuliah / Kantor", "Mobilitas Tinggi", "Programming"):
                human_reasons.append(f"Bobot {weight:.2f} kg masih nyaman dimasukkan ke tas.")
        else:
            relaxed_notes.append(f"Bobot {weight:.2f} kg lebih berat +{weight - initial['max_weight_kg']:.2f} kg dari batas awal.")

        # OS dan syarat tambahan
        if initial["os_pref"] != "Bebas (Semua OS)":
            if str(row["os_group"]) == initial["os_pref"]:
                satisfied.append(f"[R-03] Sistem operasi {row['OpSys']} sesuai pilihan {initial['os_pref']}.")
            else:
                relaxed_notes.append(f"Memakai OS {row['OpSys']}, berbeda dari pilihan awal {initial['os_pref']}.")

        if initial["require_ssd"]:
            if bool(row["has_ssd"]):
                satisfied.append(f"[R-04] Menggunakan SSD ({row['Memory_clean']}).")
            else:
                relaxed_notes.append(f"Belum memakai SSD ({row['Memory_clean']}).")
        if initial["require_ips"]:
            if bool(row["is_ips"]):
                satisfied.append("[R-05] Layar berpanel IPS sesuai syarat wajib.")
            else:
                relaxed_notes.append("Layar belum tercatat sebagai panel IPS.")
        if initial["require_touchscreen"]:
            if bool(row["is_touchscreen"]):
                satisfied.append("[R-06] Mendukung fitur layar sentuh (Touchscreen).")
            else:
                relaxed_notes.append("Tidak dilengkapi fitur layar sentuh.")
        if initial["require_dedicated_gpu"]:
            if bool(row["is_dedicated_gpu"]):
                tag_gpu = "R-07" if initial["dedicated_gpu_source"] in ("user", "both") else hc_id
                satisfied.append(f"[{tag_gpu}] GPU dedicated {row['gpu_full']} (kelas {row['gpu_tier']}).")
            else:
                relaxed_notes.append(f"Masih memakai GPU terintegrasi ({row['gpu_full']}).")

        # Alasan natural performa, kemampuan, upgradeability, dan layar
        _, caps = self.evaluate_capabilities(row, use_case=query["use_case"])
        if caps:
            lolos_list = [c["name"] for c in caps if c["passed"]]
            if len(lolos_list) == len(caps):
                jenis_b = "game" if query["use_case"] == "Gaming" else "software berat"
                human_reasons.append(f"Lolos seluruh {len(caps)}/{len(caps)} benchmark {jenis_b} langsung tanpa perlu upgrade.")
            elif lolos_list:
                human_reasons.append(f"Langsung mendukung {len(lolos_list)}/{len(caps)} target ({', '.join(lolos_list[:3])}).")

        if bool(row["is_dedicated_gpu"]) and query["use_case"] in ("Gaming", "Desain / Arsitektur / Editing"):
            human_reasons.append(
                f"GPU {row['gpu_full']}, prosesor {row['cpu_full']}, dan RAM {int(row['RAM (GB)'])} GB solid untuk beban berat."
            )
        else:
            human_reasons.append(
                f"Kombinasi {row['cpu_full']}, RAM {int(row['RAM (GB)'])} GB, dan {row['Memory_clean']} lancar untuk {query['use_case'].lower()}."
            )

        if bool(row.get("ram_upgradeable")) and bool(row.get("storage_upgradeable")) and is_perf_uc:
            human_reasons.append("Mendukung upgrade RAM dan SSD sehingga performanya mudah ditingkatkan.")
        elif bool(row["is_ips"]) and (bool(row["is_qhd_plus"]) or bool(row["is_4k"])):
            human_reasons.append(f"Layar {row['resolution_tier']} ({row['resolution_px']}) berpanel IPS tajam untuk kerja visual.")
        elif bool(row["is_ips"]) and bool(row["is_full_hd_plus"]):
            human_reasons.append(f"Layar Full HD ({row['resolution_px']}) dengan panel IPS nyaman dipandang lama.")
        elif bool(row["is_touchscreen"]) and query["use_case"] == "Mobilitas Tinggi":
            human_reasons.append("Sudah mendukung layar sentuh yang fleksibel saat berpindah tempat.")
        elif bool(row["has_ssd"]) and not any("SSD" in r for r in human_reasons):
            human_reasons.append(f"Penyimpanan {row['Memory_clean']} membuat booting dan buka aplikasi lebih cepat.")

        # Cek baseline profil
        cpu_ok = int(row["_cpu_rank"]) >= self.cpu_order.get(initial["min_cpu_tier"], 1)
        gpu_ok = int(row["_gpu_rank"]) >= self.gpu_order.get(initial["min_gpu_tier"], 1)
        ram_ok = int(row["RAM (GB)"]) >= initial["min_ram_gb"]
        sto_ok = int(row["total_storage_gb"]) >= initial["min_storage_gb"]
        fhd_ok = (not initial["require_fhd"]) or bool(row["is_full_hd_plus"])

        if cpu_ok and ram_ok and sto_ok and gpu_ok and fhd_ok:
            satisfied.append(
                f"[{hc_id}] Spesifikasi inti memenuhi profil {query['use_case']}: "
                f"{row['cpu_full']} (kelas {row['cpu_tier']}), RAM {row['RAM (GB)']} GB, {row['Memory_clean']}."
            )
        else:
            if not cpu_ok:
                relaxed_notes.append(f"CPU kelas {row['cpu_tier']} di bawah syarat minimal {initial['min_cpu_tier']}.")
            if not gpu_ok:
                relaxed_notes.append(f"GPU kelas {row['gpu_tier']} di bawah syarat minimal {initial['min_gpu_tier']}.")
            if not ram_ok:
                relaxed_notes.append(f"RAM {row['RAM (GB)']} GB di bawah syarat minimal {initial['min_ram_gb']} GB.")
            if not sto_ok:
                relaxed_notes.append(f"Penyimpanan {row['total_storage_gb']} GB di bawah syarat minimal {initial['min_storage_gb']} GB.")
            if not fhd_ok:
                relaxed_notes.append(f"Resolusi {row['resolution_px']} di bawah Full HD (1920x1080).")

        # Soft preference
        if str(row["TypeName"]) in sp["preferred_categories"]:
            highlights.append(f"[{sc_id}] Kategori {row['TypeName']} termasuk kategori prioritas untuk {query['use_case']}.")
        if int(row["RAM (GB)"]) >= int(sp["ideal_ram_gb"]):
            highlights.append(f"[{sc_id}] RAM {row['RAM (GB)']} GB mencapai/melampaui target ideal ({sp['ideal_ram_gb']} GB).")
        if bool(row["has_ssd"]) and not initial["require_ssd"] and sp.get("prefer_ssd", False):
            highlights.append(f"[{sc_id}] Dilengkapi SSD ({row['Memory_clean']}) untuk respons lebih cepat.")
        if bool(row["is_ips"]) and not initial["require_ips"] and sp.get("prefer_ips", False):
            highlights.append(f"[{sc_id}] Panel IPS {row['resolution_tier']} ({row['resolution_px']}) mendukung akurasi warna.")
        elif bool(row["is_qhd_plus"]) or bool(row["is_4k"]):
            highlights.append(f"[{sc_id}] Resolusi layar tinggi {row['resolution_tier']} ({row['resolution_px']}).")

        if not relaxed_notes:
            summary = f"Pilihan solid untuk {query['use_case'].lower()}: performa dan harganya seimbang di kelas {row['TypeName']}."
        else:
            summary = f"Alternatif terdekat yang paling masuk akal setelah {len(relaxed_notes)} penyesuaian syarat."

        return summary, human_reasons[:3], satisfied, highlights[:4], relaxed_notes

    def build_active_rules_table(self, query, initial, final):
        rows = []
        hc_id, sc_id = KODE_ATURAN_USE_CASE[query["use_case"]]
        mob = self.kb["mobility_profiles"][query["mobility"]]
        uc = self.kb["use_cases"][query["use_case"]]
        sp = uc["soft_preferences"]

        def tambah(rid, rtype, source, desc, relaxed=False):
            if relaxed:
                status = "Dilonggarkan"
            elif rtype == "Soft Constraint":
                status = "Preferensi (Bobot)"
            else:
                status = "Aktif (Ketat)"
            rows.append({
                "Rule ID": rid,
                "Tipe": rtype,
                "Sumber": source,
                "Batasan / Aturan Aktif": desc,
                "Status": status,
            })

        b_rel = final["open_fallback"] or final["max_price_idr"] > initial["max_price_idr"]
        b_desc = f"price_idr ≤ {format_idr(initial['max_price_idr'])}"
        if b_rel:
            b_desc += f" → {format_idr(final['max_price_idr'])}" if not final["open_fallback"] else " → dibuka (fallback)"
        tambah("R-01", "Hard Constraint", "Input User", b_desc, b_rel)

        w_rel = final["open_fallback"] or final["max_weight_kg"] > initial["max_weight_kg"]
        w_desc = f"Weight ≤ {initial['max_weight_kg']:.2f} kg"
        if w_rel:
            w_desc += f" → {final['max_weight_kg']:.2f} kg" if not final["open_fallback"] else " → dibuka (fallback)"
        w_src = f"Profil {query['use_case']}" if initial["weight_source"] == "use_case" else "Input User"
        tambah(f"R-02 / {mob['rule_id']}", "Hard Constraint", w_src, w_desc, w_rel)

        if initial["os_pref"] != "Bebas (Semua OS)":
            tambah("R-03", "Hard Constraint", "Input User", f"os_group == {initial['os_pref']}", final["os_pref"] != initial["os_pref"])
        if initial["require_ssd"]:
            tambah("R-04", "Hard Constraint", "Input User", "has_ssd == True", not final["require_ssd"])
        if initial["require_ips"]:
            tambah("R-05", "Hard Constraint", "Input User", "is_ips == True", not final["require_ips"])
        if initial["require_touchscreen"]:
            tambah("R-06", "Hard Constraint", "Input User", "is_touchscreen == True", not final["require_touchscreen"])
        if initial["require_dedicated_gpu"]:
            sumber = {"user": "Input User", "use_case": f"Profil {query['use_case']}", "both": "User + Profil"}.get(
                initial["dedicated_gpu_source"], "Input User"
            )
            kode_gpu = "R-07" if sumber != f"Profil {query['use_case']}" else hc_id
            tambah(kode_gpu, "Hard Constraint", sumber, "is_dedicated_gpu == True", not final["require_dedicated_gpu"])

        base_rel = (
            final["min_ram_gb"] < initial["min_ram_gb"]
            or final["min_storage_gb"] < initial["min_storage_gb"]
            or final["min_cpu_tier"] != initial["min_cpu_tier"]
            or final["min_gpu_tier"] != initial["min_gpu_tier"]
            or (initial["require_fhd"] and not final["require_fhd"])
        )
        bagian = [
            f"RAM ≥ {initial['min_ram_gb']} GB",
            f"Storage ≥ {initial['min_storage_gb']} GB",
            f"CPU ≥ {initial['min_cpu_tier']}",
        ]
        if initial["min_gpu_tier"] != "Entry":
            bagian.append(f"GPU ≥ {initial['min_gpu_tier']}")
        if initial["require_fhd"]:
            bagian.append("Full HD+ == True")
        tambah(hc_id, "Hard Constraint", f"Profil {query['use_case']}", " AND ".join(bagian), base_rel)

        pref_cats = ", ".join(sp["preferred_categories"])
        tambah(
            sc_id,
            "Soft Constraint",
            f"Profil {query['use_case']}",
            f"Prioritaskan {{{pref_cats}}} (lintas kategori diperbolehkan), RAM ideal {sp['ideal_ram_gb']} GB, Storage ideal {sp['ideal_storage_gb']} GB",
            False,
        )

        if query["use_case"] == "Gaming":
            tambah("R-19", "Capability Rule", "Profil Gaming", "Evaluasi benchmark CAP-G1..G5 (Genshin Impact → Cyberpunk 2077) dengan bobot 20%", False)
        elif query["use_case"] == "Desain / Arsitektur / Editing":
            tambah("R-19", "Capability Rule", "Profil Desain", "Evaluasi benchmark CAP-C1..C3 (AutoCAD, Blender 3D, Premiere Pro 4K) dengan bobot 22%", False)

        tambah("R-20", "Upgradeability Rule", "Global", "Penilaian potensi upgrade slot RAM & SSD serta deteksi hambatan RAM/SSD pada benchmark", False)

        return rows

    def recommend(self, query):
        initial = self.build_initial_constraints(query)
        current = dict(initial)

        candidates = self.filter_candidates(current)
        strict_count = len(candidates)

        relaxation_log = []
        if candidates.empty:
            for step in self.kb["relaxation_steps"]:
                pesan = self.apply_relaxation_step(step, initial, current)
                if pesan is None:
                    continue
                candidates = self.filter_candidates(current)
                relaxation_log.append({
                    "id": step["id"],
                    "label": step["label"],
                    "message": pesan,
                    "found_count": str(len(candidates)),
                })
                if not candidates.empty:
                    break

        scored = []
        for _, row in candidates.iterrows():
            raw_u, pen, breakdown = self.compute_utility(row, query, initial, current["open_fallback"])
            final_u = max(0.05, min(0.99, raw_u - pen))
            scored.append((final_u, raw_u, pen, breakdown, row))

        scored.sort(key=lambda x: (-round(x[0], 6), int(x[4]["price_idr"]), int(x[4]["laptop_id"])))

        top_n = int(query.get("top_n", 5))
        items = []
        for rank_idx, (final_u, raw_u, pen, breakdown, row) in enumerate(scored[:top_n], start=1):
            summary, human_reasons, sat, hi, rel_notes = self.build_explanation(row, query, initial)
            laptop_dict = {k: v for k, v in row.to_dict().items() if not str(k).startswith("_")}
            cap_group, caps = self.evaluate_capabilities(laptop_dict, use_case=query["use_case"])
            upgrade_note = self.build_upgrade_note(laptop_dict, caps)
            items.append({
                "rank": rank_idx,
                "laptop": laptop_dict,
                "match_score_pct": round(final_u * 100.0, 1),
                "raw_utility": round(raw_u * 100.0, 1),
                "penalty": round(pen * 100.0, 1),
                "score_breakdown": breakdown,
                "summary": summary,
                "human_reasons": human_reasons,
                "satisfied_rules": sat,
                "soft_highlights": hi,
                "relaxed_notes": rel_notes,
                "capabilities": caps,
                "capability_group": cap_group,
                "upgrade_note": upgrade_note,
            })

        return {
            "query": query,
            "initial_constraints": initial,
            "final_constraints": current,
            "strict_match_count": strict_count,
            "final_candidate_count": len(candidates),
            "relaxed": bool(relaxation_log),
            "relaxation_log": relaxation_log,
            "active_rules": self.build_active_rules_table(query, initial, current),
            "items": items,
        }

    def get_top_picks(self, segment, count=3):
        segmen_query = {
            "Top Gaming": {
                "use_case": "Gaming",
                "max_budget_idr": 35_000_000,
                "mobility": "Bebas (Sering di meja)",
                "require_ssd": True,
                "top_n": count * 2,
            },
            "Top Tipis & Ringan": {
                "use_case": "Mobilitas Tinggi",
                "max_budget_idr": 22_000_000,
                "mobility": "Super Ringan (≤ 1,3 kg)",
                "require_ssd": True,
                "top_n": count * 2,
            },
            "Top Hemat Kuliah": {
                "use_case": "Kuliah / Kantor",
                "max_budget_idr": 12_000_000,
                "mobility": "Sedang (≤ 2,2 kg)",
                "require_ssd": True,
                "top_n": count * 2,
            },
            "Top Desain & Workstation": {
                "use_case": "Desain / Arsitektur / Editing",
                "max_budget_idr": 40_000_000,
                "mobility": "Bebas (Sering di meja)",
                "require_ssd": True,
                "require_ips": True,
                "top_n": count * 2,
            },
        }
        res = self.recommend(segmen_query[segment])

        nama_sudah = set()
        picks = []
        for it in res["items"]:
            kunci_nama = it["laptop"]["display_name"].lower()
            if kunci_nama in nama_sudah:
                continue
            nama_sudah.add(kunci_nama)
            picks.append({
                "laptop": it["laptop"],
                "score_pct": it["match_score_pct"],
                "capabilities": it["capabilities"],
                "capability_group": it["capability_group"],
                "summary": it["summary"],
            })
            if len(picks) >= count:
                break
        return picks

    def search_catalog(self, keyword="", category_filter=None, sort_by="Harga Termurah", max_price_idr=None):
        out = self.df.copy()

        if category_filter and category_filter != "Semua":
            if category_filter == "Apple / MacBook":
                out = out[out["Company"] == "Apple"]
            else:
                out = out[out["TypeName"] == category_filter]

        if max_price_idr is not None:
            out = out[out["price_idr"] <= max_price_idr]

        kw = keyword.strip().lower()
        if kw:
            kata_kunci = [t for t in kw.split() if t]
            gabungan = (
                out["display_name"].str.lower() + " "
                + out["TypeName"].str.lower() + " "
                + out["cpu_full"].str.lower() + " "
                + out["gpu_full"].str.lower() + " "
                + out["Memory_clean"].str.lower() + " "
                + out["OpSys"].str.lower()
            )
            mask = pd.Series(True, index=out.index)
            for kata in kata_kunci:
                mask &= gabungan.str.contains(kata, regex=False)
            out = out.loc[mask]

        if sort_by == "Harga Termurah":
            out = out.sort_values(["price_idr", "laptop_id"], ascending=[True, True])
        elif sort_by == "Harga Termahal":
            out = out.sort_values(["price_idr", "laptop_id"], ascending=[False, True])
        elif sort_by == "Paling Ringan":
            out = out.sort_values(["Weight (kg)", "price_idr"], ascending=[True, True])
        elif sort_by == "Performa Tertinggi":
            out = out.assign(_perf=out["cpu_score"] * 0.5 + out["gpu_score"] * 0.5).sort_values(
                ["_perf", "RAM (GB)", "price_idr"], ascending=[False, False, True]
            )
        elif sort_by == "RAM Terbesar":
            out = out.sort_values(["RAM (GB)", "price_idr"], ascending=[False, True])

        return out
