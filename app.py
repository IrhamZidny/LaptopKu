# Aplikasi web katalog dan rekomendasi laptop LaptopKu (Streamlit)
import base64
import html
import math
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from preprocessing import (
    KURS_EUR_IDR,
    format_eur,
    format_idr,
    load_and_preprocess_data,
    load_knowledge_base,
    resolve_image_path,
)
from recommender import LaptopKuRecommender

WARNA = {
    "bg": "#0E1117",
    "surface": "#161B22",
    "card": "#1C2128",
    "card_elev": "#22272E",
    "border": "#30363D",
    "border_strong": "#444C56",
    "text": "#E6EDF3",
    "text_muted": "#8B949E",
    "accent": "#3B82F6",
    "accent_hover": "#2563EB",
    "accent_soft": "rgba(59, 130, 246, 0.14)",
    "accent_border": "rgba(59, 130, 246, 0.42)",
    "accent_text": "#79C0FF",
    "price": "#F0F6FC",
    "green_bg": "rgba(46, 160, 67, 0.16)",
    "green_border": "rgba(63, 185, 80, 0.48)",
    "green_text": "#56D364",
    "red_bg": "rgba(248, 81, 73, 0.14)",
    "red_border": "rgba(248, 81, 73, 0.45)",
    "red_text": "#FF7B72",
    "amber_bg": "rgba(210, 153, 34, 0.14)",
    "amber_border": "rgba(210, 153, 34, 0.50)",
    "amber_text": "#E3B341",
    "input_bg": "#0D1117",
    "img_bg": "#11161D",
    "pill_bg": "#262C36",
    "pill_text": "#C9D1D9",
    "plotly_bg": "#161B22",
    "plotly_grid": "#2B313B",
}

PLOTLY_CONFIG = {
    "displayModeBar": True,
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "toImage", "zoom2d", "pan2d", "select2d", "lasso2d",
        "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d",
        "hoverClosestCartesian", "hoverCompareCartesian", "toggleSpikelines",
    ],
}

WARNA_KATEGORI = {
    "Notebook": "#3B82F6",
    "Gaming": "#EF4444",
    "Ultrabook": "#10B981",
    "2 in 1 Convertible": "#F59E0B",
    "Workstation": "#8B5CF6",
    "Netbook": "#06B6D4",
}

FILTER_AWAL = {
    "use_case": "Kuliah / Kantor",
    "budget_idr": 15_000_000,
    "mobility": "Sedang (≤ 2,2 kg)",
    "os_pref": "Bebas (Semua OS)",
    "req_ssd": False,
    "req_ips": False,
    "req_touch": False,
    "req_dedicated_gpu": False,
    "top_n": 5,
}

st.set_page_config(page_title="LaptopKu", page_icon="💻", layout="wide", initial_sidebar_state="expanded")


@st.cache_resource
def muat_sistem():
    kb = load_knowledge_base()
    df = load_and_preprocess_data(kb=kb)
    engine = LaptopKuRecommender(df=df, kb=kb)
    return kb, df, engine


@st.cache_data
def ambil_gambar_base64(rel_path):
    path = resolve_image_path(rel_path)
    if not os.path.isfile(path):
        path = resolve_image_path("assets/images/laptop.jpeg")
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return "data:image/jpeg;base64," + encoded


def tampilkan_html(markup):
    baris = [line.lstrip() for line in markup.splitlines() if line.strip()]
    st.markdown("\n".join(baris), unsafe_allow_html=True)


def gabung_spasi(bagian, jarak_em=0.85):
    bersih = [html.escape(str(p)) for p in bagian if str(p).strip()]
    if not bersih:
        return ""
    pemisah = f'<span style="display:inline-block; width:{jarak_em}em;"></span>'
    return pemisah.join(bersih)


def pasang_css():
    t = WARNA
    st.markdown(
        f"""
        <style>
        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
        [data-testid="stStatusWidget"], .stAppDeployButton {{
            display: none !important;
            visibility: hidden !important;
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
            height: 0 !important;
            min-height: 0 !important;
            border: none !important;
        }}
        [data-testid="stSidebarCollapsedControl"] {{
            top: 0.5rem !important;
            left: 0.5rem !important;
            background: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 8px !important;
            color: {t['text']} !important;
        }}
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
        }}
        .block-container {{
            padding-top: 0.45rem !important;
            padding-bottom: 2rem !important;
            padding-left: 1.8rem !important;
            padding-right: 1.8rem !important;
            max-width: 1320px !important;
        }}
        section[data-testid="stSidebar"] {{
            background-color: {t['surface']} !important;
            border-right: 1px solid {t['border']} !important;
            min-width: 265px !important;
            max-width: 295px !important;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding-top: 0.85rem !important;
            padding-left: 0.95rem !important;
            padding-right: 0.95rem !important;
        }}
        [data-testid="stCaptionContainer"] p, .stCaption p {{
            color: {t['text_muted']} !important;
        }}
        .stApp input, .stApp textarea, .stApp [data-baseweb="base-input"],
        .stApp [data-baseweb="input"], .stApp [data-baseweb="input"] > div {{
            background-color: {t['input_bg']} !important;
            color: {t['text']} !important;
            border-color: {t['border']} !important;
        }}
        .stApp [data-testid="stSelectbox"] * {{
            cursor: pointer !important;
        }}
        .stApp [data-testid="stSelectbox"] input,
        .stApp input[role="combobox"][data-rac] {{
            caret-color: transparent !important;
            user-select: none !important;
        }}
        .stTextInput input::placeholder {{
            color: {t['text_muted']} !important;
            opacity: 1 !important;
        }}
        button[data-testid="stBaseButton-secondary"], button[kind="secondary"] {{
            background-color: {t['card']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
            padding-left: 0.6rem !important;
            padding-right: 0.6rem !important;
        }}
        button[data-testid="stBaseButton-secondary"]:hover, button[kind="secondary"]:hover {{
            border-color: {t['accent']} !important;
            color: {t['accent_text']} !important;
            background-color: {t['card_elev']} !important;
        }}
        button[data-testid="stBaseButton-primary"], button[kind="primary"] {{
            background-color: {t['accent']} !important;
            color: #FFFFFF !important;
            border: 1px solid {t['accent']} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            padding-left: 0.6rem !important;
            padding-right: 0.6rem !important;
        }}
        button[data-testid="stBaseButton-primary"]:hover, button[kind="primary"]:hover {{
            background-color: {t['accent_hover']} !important;
            border-color: {t['accent_hover']} !important;
        }}
        button[data-testid="stBaseButton-primary"] p {{
            color: #FFFFFF !important;
        }}
        button[data-testid^="stBaseButton"] p {{
            font-size: 0.85rem !important;
        }}
        button[data-testid="stBaseButton-tertiary"], button[kind="tertiary"] {{
            background: transparent !important;
            border: none !important;
            border-bottom: 2px solid transparent !important;
            box-shadow: none !important;
            border-radius: 0 !important;
            padding: 0.15rem 0.15rem !important;
            min-height: 36px !important;
            height: 36px !important;
            color: {t['text_muted']} !important;
        }}
        button[data-testid="stBaseButton-tertiary"] p, button[kind="tertiary"] p {{
            color: {t['text_muted']} !important;
            font-weight: 600 !important;
            letter-spacing: 0.02em;
            font-size: 0.86rem !important;
            margin: 0 !important;
        }}
        button[data-testid="stBaseButton-tertiary"]:hover p, button[kind="tertiary"]:hover p {{
            color: {t['text']} !important;
        }}
        button[data-testid="stBaseButton-tertiary"]:has(strong), button[kind="tertiary"]:has(strong) {{
            border-bottom: 2px solid {t['accent']} !important;
        }}
        button[data-testid="stBaseButton-tertiary"] strong, button[kind="tertiary"] strong {{
            color: {t['text']} !important;
            font-weight: 700 !important;
        }}
        button:disabled {{
            opacity: 0.45 !important;
        }}
        .brand-logo {{
            display: flex;
            align-items: center;
            height: 36px;
            line-height: 1;
            margin: 0;
            padding: 0;
            transform: translateY(-5px);
            font-size: 1.38rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            color: {t['text']};
            white-space: nowrap;
            user-select: none;
        }}
        .sec-spacer {{ height: 1.05rem; }}
        .tab-spacer {{ height: 0.55rem; }}
        [data-testid="stExpander"] {{
            background-color: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{
            color: {t['text']} !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 12px !important;
            margin-bottom: 0.72rem;
        }}
        .lk-table-wrap {{
            width: 100%;
            overflow-x: auto;
            border: 1px solid {t['border']};
            border-radius: 10px;
            background: {t['card']};
            margin: 0.35rem 0 0.7rem 0;
        }}
        .lk-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.81rem;
            color: {t['text']};
        }}
        .lk-table thead th {{
            background: {t['card_elev']};
            color: {t['text']};
            font-weight: 600;
            text-align: left;
            padding: 0.55rem 0.72rem;
            border-bottom: 1px solid {t['border']};
            white-space: nowrap;
        }}
        .lk-table tbody td {{
            padding: 0.5rem 0.72rem;
            border-bottom: 1px solid {t['border']};
            color: {t['text']};
            vertical-align: top;
            line-height: 1.35;
        }}
        .lk-table tbody tr:last-child td {{ border-bottom: none; }}
        .lk-table tbody tr:hover td {{ background: {t['card_elev']}; }}
        .sb-title {{ font-size: 1.02rem; font-weight: 700; color: {t['text']}; margin: 0 0 0.12rem 0; }}
        .sb-sub {{ font-size: 0.78rem; color: {t['text_muted']}; margin: 0 0 0.75rem 0; }}
        .unsaved-note {{ font-size: 0.76rem; color: {t['amber_text']}; margin: 0.15rem 0 0.35rem 0; font-weight: 600; }}
        .sec-head {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            gap: 0.75rem;
            flex-wrap: wrap;
            margin: 0.2rem 0 0.45rem 0;
        }}
        .sec-title {{ font-size: 1.16rem; font-weight: 700; color: {t['text']}; margin: 0; }}
        .sec-sub {{ font-size: 0.81rem; color: {t['text_muted']}; }}
        .summary-banner {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            background: {t['card']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 0.78rem 0;
            margin: 0.45rem 0 0.85rem 0;
        }}
        .summary-banner.cols-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
        .summary-cell {{ padding: 0.05rem 1rem; border-right: 1px dashed {t['border_strong']}; }}
        .summary-cell:last-child {{ border-right: none; }}
        .summary-label {{
            font-size: 0.69rem;
            color: {t['text_muted']};
            text-transform: uppercase;
            letter-spacing: 0.05em;
            font-weight: 600;
            margin-bottom: 0.2rem;
        }}
        .summary-value {{ font-size: 1.02rem; color: {t['text']}; font-weight: 700; line-height: 1.25; }}
        .summary-sub {{ font-size: 0.73rem; color: {t['text_muted']}; margin-top: 0.14rem; }}
        .relax-banner {{
            background: {t['amber_bg']};
            border: 1px solid {t['amber_border']};
            border-left: 4px solid {t['amber_text']};
            border-radius: 10px;
            padding: 0.85rem 1.05rem;
            margin: 0.65rem 0 0.9rem 0;
            color: {t['text']};
            font-size: 0.85rem;
        }}
        .relax-banner strong {{ color: {t['amber_text']}; }}
        .relax-banner ol {{ margin: 0.4rem 0 0.15rem 1.2rem; padding: 0; }}
        .relax-banner li {{ margin-bottom: 0.18rem; color: {t['text']}; }}
        .img-frame {{
            background: {t['img_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            overflow: hidden;
            height: 195px;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
        }}
        .img-frame.compact {{ height: 155px; }}
        .img-frame img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
        .rank-pill {{
            position: absolute;
            top: 8px;
            left: 8px;
            background: {t['accent']};
            color: #FFFFFF;
            font-size: 0.73rem;
            font-weight: 700;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
        }}
        .rank-pill.secondary {{
            background: rgba(15, 23, 42, 0.82);
            border: 1px solid rgba(255, 255, 255, 0.18);
        }}
        .score-clean {{ margin: 0.58rem 0.08rem 0.62rem 0.08rem; }}
        .score-row {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.28rem; }}
        .score-label {{ font-size: 0.76rem; color: {t['text_muted']}; font-weight: 600; }}
        .score-num {{ font-size: 0.98rem; font-weight: 800; color: {t['accent_text']}; }}
        .score-track {{ width: 100%; height: 5px; background: {t['border']}; border-radius: 999px; overflow: hidden; }}
        .score-fill {{ height: 100%; background: {t['accent']}; border-radius: 999px; }}
        .card-header-flex {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.75rem;
            flex-wrap: wrap;
            margin-bottom: 0.35rem;
        }}
        .laptop-title {{ font-size: 1.12rem; font-weight: 700; color: {t['text']}; margin: 0; line-height: 1.25; }}
        .laptop-title.compact {{
            font-size: 0.96rem;
            margin-top: 0.45rem;
            min-height: 2.4em;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }}
        .price-block {{ text-align: right; white-space: nowrap; }}
        .price-idr {{ font-size: 1.14rem; font-weight: 800; color: {t['price']}; line-height: 1.2; }}
        .price-idr.compact {{ font-size: 1.02rem; margin-top: 0.25rem; }}
        .price-eur {{ font-size: 0.76rem; color: {t['text_muted']}; }}
        .badge-row {{ display: flex; flex-wrap: wrap; gap: 0.3rem; margin-top: 0.3rem; }}
        .badge {{
            display: inline-block;
            font-size: 0.71rem;
            font-weight: 600;
            padding: 0.14rem 0.5rem;
            border-radius: 6px;
            border: 1px solid {t['border']};
            background: {t['pill_bg']};
            color: {t['pill_text']};
        }}
        .badge-cat {{
            background: {t['accent_soft']};
            color: {t['accent_text']};
            border-color: {t['accent_border']};
        }}
        .spec-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.45rem 0.65rem;
            background: {t['card_elev']};
            border: 1px solid {t['border']};
            border-radius: 9px;
            padding: 0.58rem 0.78rem;
            margin: 0.5rem 0 0.55rem 0;
        }}
        .spec-item-label {{
            font-size: 0.68rem;
            color: {t['text_muted']};
            text-transform: uppercase;
            letter-spacing: 0.03em;
            font-weight: 600;
        }}
        .spec-item-val {{ font-size: 0.81rem; color: {t['text']}; font-weight: 600; line-height: 1.3; word-break: break-word; }}
        .compact-specs {{ font-size: 0.79rem; color: {t['text_muted']}; line-height: 1.45; margin: 0.35rem 0 0.45rem 0; min-height: 2.9em; }}
        .cap-wrap {{ margin: 0.42rem 0 0.52rem 0; }}
        .cap-title {{ font-size: 0.72rem; color: {t['text_muted']}; font-weight: 600; margin-bottom: 0.28rem; }}
        .cap-tags {{ display: flex; flex-wrap: wrap; gap: 0.32rem; }}
        .cap-tag {{
            display: inline-flex;
            align-items: center;
            gap: 0.24rem;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.16rem 0.52rem;
            border-radius: 6px;
            border: 1px solid transparent;
            white-space: nowrap;
        }}
        .cap-pass {{ background: {t['green_bg']}; border-color: {t['green_border']}; color: {t['green_text']}; }}
        .cap-fail {{ background: {t['red_bg']}; border-color: {t['red_border']}; color: {t['red_text']}; }}
        .upgrade-note {{
            margin: 0.36rem 0 0.52rem 0;
            padding: 0.44rem 0.7rem;
            border-radius: 7px;
            background: {t['amber_bg']};
            border: 1px solid {t['amber_border']};
            color: {t['amber_text']};
            font-size: 0.78rem;
            line-height: 1.45;
        }}
        .upgrade-note.hardware {{
            background: {t['card_elev']};
            border-color: {t['border']};
            color: {t['text_muted']};
        }}
        .upgrade-note.compact {{
            font-size: 0.72rem;
            padding: 0.32rem 0.52rem;
            margin: 0.28rem 0 0.42rem 0;
        }}
        .explain-box {{
            background: {t['card_elev']};
            border: 1px solid {t['border']};
            border-left: 3px solid {t['accent']};
            border-radius: 9px;
            padding: 0.62rem 0.85rem;
            font-size: 0.82rem;
            color: {t['text']};
            margin-bottom: 0.45rem;
        }}
        .explain-title {{ font-weight: 700; font-size: 0.82rem; margin-bottom: 0.22rem; color: {t['text']}; }}
        .explain-summary {{ margin: 0 0 0.3rem 0; color: {t['text_muted']}; line-height: 1.38; }}
        .explain-list {{ margin: 0.18rem 0 0 1.2rem; padding: 0; line-height: 1.42; list-style-type: decimal; }}
        .explain-list li {{ margin-bottom: 0.16rem; color: {t['text']}; padding-left: 0.15rem; }}
        .explain-warn {{
            margin-top: 0.45rem;
            padding: 0.44rem 0.65rem;
            background: {t['amber_bg']};
            border: 1px solid {t['amber_border']};
            border-radius: 7px;
            color: {t['amber_text']};
            font-size: 0.78rem;
        }}
        .explain-warn li {{ color: {t['text']}; }}
        .site-footer {{
            margin-top: 2.4rem;
            padding-top: 0.85rem;
            border-top: 1px solid {t['border']};
            text-align: center;
            font-size: 0.72rem;
            color: {t['text_muted']};
            opacity: 0.76;
        }}
        @media (max-width: 768px) {{
            .spec-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .summary-banner, .summary-banner.cols-3 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 0.65rem; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def inisialisasi_state():
    nilai_awal = {
        "active_page": "Home",
        "search_query": "",
        "top_pick_segment": "Top Gaming",
        "selected_category": "Gaming",
        "catalog_sort": "Performa Tertinggi",
        "catalog_page": 1,
        "search_sort": "Harga Termurah",
        "search_page": 1,
        "ds_page": 1,
        "cart_ids": [],
        "applied_filters": dict(FILTER_AWAL),
        "draft_use_case": FILTER_AWAL["use_case"],
        "draft_budget_num": FILTER_AWAL["budget_idr"],
        "draft_budget_slider": FILTER_AWAL["budget_idr"],
        "draft_mobility": FILTER_AWAL["mobility"],
        "draft_os_pref": FILTER_AWAL["os_pref"],
        "draft_req_ssd": FILTER_AWAL["req_ssd"],
        "draft_req_ips": FILTER_AWAL["req_ips"],
        "draft_req_touch": FILTER_AWAL["req_touch"],
        "draft_req_dedicated_gpu": FILTER_AWAL["req_dedicated_gpu"],
        "draft_top_n": FILTER_AWAL["top_n"],
        "last_notice": None,
    }
    for k, v in nilai_awal.items():
        if k not in st.session_state:
            st.session_state[k] = v


def pindah_halaman(halaman, hapus_cari=False):
    st.session_state.active_page = halaman
    if hapus_cari:
        st.session_state.search_query = ""
        st.session_state.search_page = 1


def hapus_pencarian():
    st.session_state.search_query = ""
    st.session_state.search_page = 1


def ubah_keranjang(laptop_id, nama_laptop):
    isi = list(st.session_state.cart_ids)
    if laptop_id in isi:
        isi.remove(laptop_id)
        st.session_state.last_notice = f"Dihapus dari keranjang: {nama_laptop}"
    else:
        isi.append(laptop_id)
        st.session_state.last_notice = f"Ditambahkan ke keranjang: {nama_laptop}"
    st.session_state.cart_ids = isi


def kosongkan_keranjang():
    st.session_state.cart_ids = []
    st.session_state.last_notice = "Keranjang dikosongkan."


def sinkron_dari_angka():
    val = max(3_000_000, min(125_000_000, int(st.session_state.draft_budget_num)))
    st.session_state.draft_budget_num = val
    slider_val = int(round(val / 100_000) * 100_000)
    st.session_state.draft_budget_slider = max(3_000_000, min(125_000_000, slider_val))


def sinkron_dari_slider():
    st.session_state.draft_budget_num = int(st.session_state.draft_budget_slider)


def ambil_draft_filter():
    return {
        "use_case": st.session_state.draft_use_case,
        "budget_idr": int(st.session_state.draft_budget_num),
        "mobility": st.session_state.draft_mobility,
        "os_pref": st.session_state.draft_os_pref,
        "req_ssd": bool(st.session_state.draft_req_ssd),
        "req_ips": bool(st.session_state.draft_req_ips),
        "req_touch": bool(st.session_state.draft_req_touch),
        "req_dedicated_gpu": bool(st.session_state.draft_req_dedicated_gpu),
        "top_n": int(st.session_state.draft_top_n),
    }


def simpan_filter():
    st.session_state.applied_filters = ambil_draft_filter()
    st.session_state.active_page = "Home"
    st.session_state.search_query = ""
    st.session_state.last_notice = "Filter disimpan. Rekomendasi berhasil diperbarui."


def reset_filter():
    st.session_state.applied_filters = dict(FILTER_AWAL)
    st.session_state.draft_use_case = FILTER_AWAL["use_case"]
    st.session_state.draft_budget_num = FILTER_AWAL["budget_idr"]
    st.session_state.draft_budget_slider = FILTER_AWAL["budget_idr"]
    st.session_state.draft_mobility = FILTER_AWAL["mobility"]
    st.session_state.draft_os_pref = FILTER_AWAL["os_pref"]
    st.session_state.draft_req_ssd = FILTER_AWAL["req_ssd"]
    st.session_state.draft_req_ips = FILTER_AWAL["req_ips"]
    st.session_state.draft_req_touch = FILTER_AWAL["req_touch"]
    st.session_state.draft_req_dedicated_gpu = FILTER_AWAL["req_dedicated_gpu"]
    st.session_state.draft_top_n = FILTER_AWAL["top_n"]
    st.session_state.active_page = "Home"
    st.session_state.search_query = ""
    st.session_state.last_notice = "Filter dikembalikan ke pengaturan awal."


def pilih_kategori(kat):
    st.session_state.selected_category = kat
    st.session_state.catalog_page = 1


def pilih_segmen(seg):
    st.session_state.top_pick_segment = seg


def buat_tag_kemampuan(capabilities, cap_group, ringkas=False):
    if not capabilities or not cap_group:
        return ""
    judul = "Kemampuan Game:" if cap_group == "gaming" else "Kemampuan Software Berat:"
    daftar_pill = []
    for cap in capabilities:
        cls = "cap-pass" if cap["passed"] else "cap-fail"
        simbol = "✓" if cap["passed"] else "✕"
        tip = html.escape(f"{cap['status_label']} — {cap['requirement_summary']}")
        nama = html.escape(str(cap["name"]))
        daftar_pill.append(f'<span class="cap-tag {cls}" title="{tip}">{simbol} {nama}</span>')

    judul_html = "" if ringkas else f'<div class="cap-title">{judul}</div>'
    return f'<div class="cap-wrap">{judul_html}<div class="cap-tags">{"".join(daftar_pill)}</div></div>'


def tampilkan_tabel(df_in):
    kepala = "".join(f"<th>{html.escape(str(col))}</th>" for col in df_in.columns)
    baris_html = []
    for _, row in df_in.iterrows():
        sel = "".join(f"<td>{html.escape(str(val))}</td>" for val in row.values)
        baris_html.append(f"<tr>{sel}</tr>")
    tampilkan_html(
        f'<div class="lk-table-wrap"><table class="lk-table"><thead><tr>{kepala}</tr></thead>'
        f'<tbody>{"".join(baris_html)}</tbody></table></div>'
    )


def tampilkan_banner_ringkasan(daftar_item):
    cls = "summary-banner cols-3" if len(daftar_item) == 3 else "summary-banner"
    sel_html = []
    for item in daftar_item:
        gaya = f' style="color: {item["color"]};"' if item.get("color") else ""
        sel_html.append(
            f'<div class="summary-cell">'
            f'<div class="summary-label">{html.escape(str(item["label"]))}</div>'
            f'<div class="summary-value"{gaya}>{html.escape(str(item["value"]))}</div>'
            f'<div class="summary-sub">{html.escape(str(item["sub"]))}</div>'
            f"</div>"
        )
    tampilkan_html(f'<div class="{cls}">{"".join(sel_html)}</div>')


def tombol_nav_teks(label, key, aktif, on_click, args=(), bantuan=None):
    teks = f"**{label}**" if aktif else label
    st.button(teks, key=key, type="tertiary", help=bantuan, on_click=on_click, args=args, width="stretch")


def tampilkan_navbar():
    page = st.session_state.active_page
    sedang_cari = bool(st.session_state.search_query.strip())

    c_logo, c_home, c_cat, c_rules, c_ds, c_gap, c_cart = st.columns(
        [1.55, 0.8, 0.95, 0.8, 0.95, 0.65, 1.1],
        gap="small",
        vertical_alignment="center",
    )

    with c_logo:
        tampilkan_html('<div class="brand-logo">LaptopKu</div>')
    with c_home:
        tombol_nav_teks("Home", "nav_home", page == "Home" and not sedang_cari, pindah_halaman, ("Home", True))
    with c_cat:
        tombol_nav_teks("Kategori", "nav_cat", page == "Kategori" and not sedang_cari, pindah_halaman, ("Kategori", True))
    with c_rules:
        tombol_nav_teks("Rules", "nav_rules", page == "Rules" and not sedang_cari, pindah_halaman, ("Rules", True),
                        bantuan="Lihat aturan dan batasan aktif LaptopKu")
    with c_ds:
        tombol_nav_teks("Dataset", "nav_ds", page == "Dataset" and not sedang_cari, pindah_halaman, ("Dataset", True),
                        bantuan="Lihat statistik 1.275 laptop")
    with c_gap:
        st.empty()
    with c_cart:
        tombol_nav_teks("Keranjang", "nav_cart", page == "Keranjang" and not sedang_cari, pindah_halaman, ("Keranjang", True))

    if page not in ("Rules", "Dataset"):
        st.text_input(
            "Cari laptop",
            key="search_query",
            label_visibility="collapsed",
            placeholder="Cari nama laptop atau merek, misal: ThinkPad, MacBook, ROG...",
        )
    tampilkan_html('<div class="tab-spacer"></div>')


def tampilkan_sidebar(kb):
    kurs = float(kb["metadata"]["exchange_rate_eur_to_idr"])
    daftar_use_case = list(kb["use_cases"].keys())
    daftar_mobilitas = list(kb["mobility_profiles"].keys())
    daftar_os = list(kb["os_groups"].keys())

    with st.sidebar:
        tampilkan_html(
            """
            <p class="sb-title">Cari Sesuai Kebutuhan</p>
            <p class="sb-sub">Atur kriteria lalu klik Simpan untuk memperbarui rekomendasi.</p>
            """
        )

        st.selectbox("Kebutuhan Utama", options=daftar_use_case, key="draft_use_case", filter_mode=None)
        uc_info = kb["use_cases"][st.session_state.draft_use_case]
        st.caption(uc_info["description"])

        st.number_input(
            "Budget Maksimal (Rp)",
            min_value=3_000_000,
            max_value=125_000_000,
            step=500_000,
            key="draft_budget_num",
            on_change=sinkron_dari_angka,
            help="Ketik nominal budget langsung atau geser slider di bawah.",
        )
        st.slider(
            "Slider budget",
            min_value=3_000_000,
            max_value=125_000_000,
            step=100_000,
            key="draft_budget_slider",
            on_change=sinkron_dari_slider,
            label_visibility="collapsed",
            format="Rp %d",
        )
        estimasi_eur = st.session_state.draft_budget_num / kurs
        saran_idr = uc_info["default_budget_hint_idr"]
        st.caption(
            f"Terpilih: **{format_idr(st.session_state.draft_budget_num)}** (~{format_eur(estimasi_eur)})  \n"
            f"Kisaran ideal: {format_idr(saran_idr)}"
        )

        st.selectbox("Mobilitas / Berat", options=daftar_mobilitas, key="draft_mobility", filter_mode=None)
        st.selectbox("Sistem Operasi", options=daftar_os, key="draft_os_pref", filter_mode=None)

        st.markdown("**Syarat Tambahan**")
        st.checkbox("Wajib SSD", key="draft_req_ssd")
        st.checkbox("Wajib Layar IPS", key="draft_req_ips")
        st.checkbox("Wajib Touchscreen", key="draft_req_touch")
        st.checkbox("Wajib GPU Dedicated", key="draft_req_dedicated_gpu")

        if uc_info["hard_constraints"].get("require_dedicated_gpu") and not st.session_state.draft_req_dedicated_gpu:
            st.caption(f"Kebutuhan *{st.session_state.draft_use_case}* otomatis menyaring GPU Dedicated.")

        st.slider("Jumlah Rekomendasi", min_value=3, max_value=10, key="draft_top_n")

        if ambil_draft_filter() != st.session_state.applied_filters:
            tampilkan_html('<div class="unsaved-note">Perubahan belum disimpan. Klik Simpan untuk menerapkan.</div>')

        b_save, b_reset = st.columns([1.2, 1.0], gap="small")
        with b_save:
            st.button("Simpan", key="sb_save_filters", type="primary", on_click=simpan_filter, width="stretch")
        with b_reset:
            st.button("Reset", key="sb_reset_filters", on_click=reset_filter, width="stretch")

    af = st.session_state.applied_filters
    return {
        "use_case": af["use_case"],
        "max_budget_idr": int(af["budget_idr"]),
        "mobility": af["mobility"],
        "os_pref": af["os_pref"],
        "require_ssd": bool(af["req_ssd"]),
        "require_ips": bool(af["req_ips"]),
        "require_touchscreen": bool(af["req_touch"]),
        "require_dedicated_gpu": bool(af["req_dedicated_gpu"]),
        "top_n": int(af["top_n"]),
    }


def kartu_produk_ringkas(laptop, engine, prefix, konteks_use_case=None, label_badge=None):
    lid = int(laptop["laptop_id"])
    di_keranjang = lid in st.session_state.cart_ids
    img_uri = ambil_gambar_base64(laptop["image_path"])
    nama = html.escape(str(laptop["display_name"]))
    kat = html.escape(str(laptop["TypeName"]))

    cap_group, caps = engine.evaluate_capabilities(laptop, use_case=konteks_use_case)
    cap_html = buat_tag_kemampuan(caps, cap_group, ringkas=True)
    upg_note = engine.build_upgrade_note(laptop, caps)
    upg_note_html = ""
    if upg_note:
        cls_u = "upgrade-note compact" if upg_note["kind"] == "upgrade" else "upgrade-note hardware compact"
        upg_note_html = f'<div class="{cls_u}"><strong>{html.escape(upg_note["title"])}:</strong> {html.escape(upg_note["text"])}</div>'

    badge_html = f'<span class="rank-pill">{html.escape(label_badge)}</span>' if label_badge else ""
    upg_badge = (
        f'<span class="badge">{html.escape(str(laptop["upgrade_label"]))}</span>'
        if laptop.get("upgrade_label")
        else ""
    )
    baris1 = gabung_spasi([laptop["cpu_full"], f"RAM {int(laptop['RAM (GB)'])} GB", laptop["Memory_clean"]], 0.75)
    baris2 = gabung_spasi([laptop["gpu_full"], f"{laptop['Inches']:.1f}\" {laptop['resolution_px']}", f"{laptop['Weight (kg)']:.2f} kg"], 0.75)

    with st.container(border=True):
        tampilkan_html(
            f"""
            <div class="img-frame compact">
                {badge_html}
                <img src="{img_uri}" alt="{nama}" />
            </div>
            <div class="badge-row" style="margin-top:0.45rem;">
                <span class="badge badge-cat">{kat}</span>
                <span class="badge">{html.escape(str(laptop['OpSys']))}</span>
                {upg_badge}
            </div>
            <div class="laptop-title compact" title="{nama}">{nama}</div>
            <div class="price-idr compact">{format_idr(laptop['price_idr'])}</div>
            <div class="price-eur">{format_eur(laptop['Price (Euro)'])}</div>
            <div class="compact-specs">{baris1}<br/>{baris2}</div>
            {cap_html}
            {upg_note_html}
            """
        )
        st.button(
            "✓ Di Keranjang" if di_keranjang else "+ Keranjang",
            key=f"{prefix}_cart_{lid}",
            type="primary" if di_keranjang else "secondary",
            on_click=ubah_keranjang,
            args=(lid, str(laptop["display_name"])),
            width="stretch",
        )


def kartu_rekomendasi(item):
    lap = item["laptop"]
    lid = int(lap["laptop_id"])
    di_keranjang = lid in st.session_state.cart_ids
    img_uri = ambil_gambar_base64(lap["image_path"])

    nama = html.escape(str(lap["display_name"]))
    kat = html.escape(str(lap["TypeName"]))
    cpu = html.escape(f"{lap['cpu_full']} ({lap['CPU_Frequency (GHz)']:.2f} GHz)")
    jenis_gpu = "Dedicated" if lap["is_dedicated_gpu"] else "Integrated"
    gpu = html.escape(f"{lap['gpu_full']} ({jenis_gpu})")
    mem = html.escape(f"{lap['Memory_clean']} ({lap['storage_type']})")

    bagian_layar = [f"{lap['Inches']:.1f}\"", str(lap["resolution_px"])]
    if lap["is_ips"]:
        bagian_layar.append("IPS")
    if lap["is_touchscreen"]:
        bagian_layar.append("Touch")
    layar_html = gabung_spasi(bagian_layar, 0.85)
    os_html = gabung_spasi([f"{lap['Weight (kg)']:.2f} kg", str(lap["OpSys"])], 0.95)

    fitur_badges = []
    if lap["has_ssd"]:
        fitur_badges.append('<span class="badge">SSD</span>')
    if lap["is_ips"]:
        fitur_badges.append('<span class="badge">IPS</span>')
    if lap["is_touchscreen"]:
        fitur_badges.append('<span class="badge">Touchscreen</span>')
    if lap["is_dedicated_gpu"]:
        fitur_badges.append('<span class="badge">GPU Dedicated</span>')
    if lap.get("upgrade_label"):
        fitur_badges.append(f'<span class="badge">{html.escape(str(lap["upgrade_label"]))}</span>')

    cls_rank = "rank-pill" if item["rank"] == 1 else "rank-pill secondary"
    lebar_bar = max(5.0, min(100.0, item["match_score_pct"]))

    cap_html = buat_tag_kemampuan(item["capabilities"], item["capability_group"], ringkas=False)
    upg_note = item.get("upgrade_note")
    upg_note_html = ""
    if upg_note:
        cls_u = "upgrade-note" if upg_note["kind"] == "upgrade" else "upgrade-note hardware"
        upg_note_html = f'<div class="{cls_u}"><strong>{html.escape(upg_note["title"])}:</strong> {html.escape(upg_note["text"])}</div>'
    alasan_li = "".join(f"<li>{html.escape(r)}</li>" for r in item["human_reasons"])
    alasan_html = f'<ol class="explain-list">{alasan_li}</ol>' if alasan_li else ""

    warn_html = ""
    if item["relaxed_notes"]:
        warn_li = "".join(f"<li>{html.escape(w)}</li>" for w in item["relaxed_notes"])
        warn_html = (
            '<div class="explain-warn">'
            "<strong>Penyesuaian syarat pada laptop ini:</strong>"
            f'<ol class="explain-list">{warn_li}</ol>'
            "</div>"
        )

    with st.container(border=True):
        col_img, col_body = st.columns([0.95, 2.4], gap="medium")

        with col_img:
            tampilkan_html(
                f"""
                <div class="img-frame">
                    <span class="{cls_rank}">#{item['rank']}</span>
                    <img src="{img_uri}" alt="{nama}" />
                </div>
                <div class="score-clean">
                    <div class="score-row">
                        <span class="score-label">Tingkat Kecocokan</span>
                        <span class="score-num">{item['match_score_pct']:.1f}%</span>
                    </div>
                    <div class="score-track">
                        <div class="score-fill" style="width: {lebar_bar:.1f}%;"></div>
                    </div>
                </div>
                """
            )
            st.button(
                "✓ Di Keranjang" if di_keranjang else "+ Keranjang",
                key=f"rec_cart_{item['rank']}_{lid}",
                type="primary" if di_keranjang else "secondary",
                on_click=ubah_keranjang,
                args=(lid, str(lap["display_name"])),
                width="stretch",
            )

        with col_body:
            tampilkan_html(
                f"""
                <div class="card-header-flex">
                    <div>
                        <p class="laptop-title">{nama}</p>
                        <div class="badge-row">
                            <span class="badge badge-cat">{kat}</span>
                            {''.join(fitur_badges)}
                        </div>
                    </div>
                    <div class="price-block">
                        <div class="price-idr">{format_idr(lap['price_idr'])}</div>
                        <div class="price-eur">Harga asli: {format_eur(lap['Price (Euro)'])}</div>
                    </div>
                </div>
                <div class="spec-grid">
                    <div><div class="spec-item-label">Prosesor</div><div class="spec-item-val">{cpu}</div></div>
                    <div><div class="spec-item-label">Grafis (GPU)</div><div class="spec-item-val">{gpu}</div></div>
                    <div><div class="spec-item-label">RAM</div><div class="spec-item-val">{int(lap['RAM (GB)'])} GB</div></div>
                    <div><div class="spec-item-label">Penyimpanan</div><div class="spec-item-val">{mem}</div></div>
                    <div><div class="spec-item-label">Layar</div><div class="spec-item-val">{layar_html}</div></div>
                    <div><div class="spec-item-label">Bobot &amp; OS</div><div class="spec-item-val">{os_html}</div></div>
                </div>
                {cap_html}
                {upg_note_html}
                <div class="explain-box">
                    <div class="explain-title">Kenapa laptop ini cocok untukmu</div>
                    <p class="explain-summary">{html.escape(item['summary'])}</p>
                    {alasan_html}
                    {warn_html}
                </div>
                """
            )


def halaman_pencarian(engine):
    kw = st.session_state.search_query.strip()
    h1, h2, h3 = st.columns([3.0, 1.5, 1.1], gap="small", vertical_alignment="center")
    with h1:
        tampilkan_html(f'<p class="sec-title">Hasil Pencarian: &ldquo;{html.escape(kw)}&rdquo;</p>')
    with h2:
        st.selectbox(
            "Urutkan pencarian",
            options=["Harga Termurah", "Harga Termahal", "Performa Tertinggi", "Paling Ringan", "RAM Terbesar"],
            key="search_sort",
            label_visibility="collapsed",
            filter_mode=None,
        )
    with h3:
        st.button("Hapus Pencarian", on_click=hapus_pencarian, width="stretch")

    res_df = engine.search_catalog(keyword=kw, sort_by=st.session_state.search_sort)
    total = len(res_df)
    st.caption(f"Ditemukan {total:,} laptop yang cocok dari seluruh 1.275 katalog.".replace(",", "."))

    if total == 0:
        st.info("Tidak ada laptop yang cocok dengan kata kunci tersebut. Coba merek atau seri lain seperti ThinkPad, MacBook, Asus, atau GTX 1060.")
        return

    per_hal = 12
    maks_hal = max(1, math.ceil(total / per_hal))
    hal = min(st.session_state.search_page, maks_hal)
    st.session_state.search_page = hal

    mulai = (hal - 1) * per_hal
    daftar = [r.to_dict() for _, r in res_df.iloc[mulai : mulai + per_hal].iterrows()]
    for i in range(0, len(daftar), 3):
        cols = st.columns(3, gap="medium")
        for j, lap in enumerate(daftar[i : i + 3]):
            with cols[j]:
                kartu_produk_ringkas(lap, engine, prefix="search")

    if maks_hal > 1:
        p1, p2, p3 = st.columns([1, 2, 1])
        with p1:
            if st.button("← Sebelumnya", key="sprev", disabled=hal <= 1, width="stretch"):
                st.session_state.search_page = hal - 1
                st.rerun()
        with p2:
            tampilkan_html(f'<div style="text-align:center; padding-top:0.4rem; font-size:0.84rem;">Halaman {hal} dari {maks_hal}</div>')
        with p3:
            if st.button("Berikutnya →", key="snext", disabled=hal >= maks_hal, width="stretch"):
                st.session_state.search_page = hal + 1
                st.rerun()


def halaman_home(result, engine, kb, total_rows):
    t = WARNA

    tampilkan_html(
        """
        <div class="sec-head">
            <p class="sec-title">Pilihan Teratas</p>
            <span class="sec-sub">Kurasi cepat berdasarkan segmen populer</span>
        </div>
        """
    )

    segmen = [
        ("Top Gaming", "GAMING"),
        ("Top Tipis & Ringan", "TIPIS & RINGAN"),
        ("Top Hemat Kuliah", "HEMAT KULIAH"),
        ("Top Desain & Workstation", "DESAIN & PRO"),
    ]
    seg_cols = st.columns([1.0, 1.3, 1.25, 1.25, 1.6], gap="small")
    for col, (kunci, label) in zip(seg_cols[:4], segmen):
        with col:
            tombol_nav_teks(label, f"tp_seg_{kunci}", st.session_state.top_pick_segment == kunci, pilih_segmen, (kunci,))
    tampilkan_html('<div class="tab-spacer"></div>')

    seg_aktif = st.session_state.top_pick_segment
    peta_uc = {
        "Top Gaming": "Gaming",
        "Top Tipis & Ringan": "Mobilitas Tinggi",
        "Top Hemat Kuliah": "Kuliah / Kantor",
        "Top Desain & Workstation": "Desain / Arsitektur / Editing",
    }
    picks = engine.get_top_picks(seg_aktif, count=3)
    tp_cols = st.columns(3, gap="medium")
    for idx, (col, pick) in enumerate(zip(tp_cols, picks), start=1):
        with col:
            kartu_produk_ringkas(
                pick["laptop"],
                engine,
                prefix=f"tp_{seg_aktif}",
                konteks_use_case=peta_uc[seg_aktif],
                label_badge=f"#{idx}  {pick['score_pct']:.0f}%",
            )

    tampilkan_html('<div class="sec-spacer"></div>')

    init_c = result["initial_constraints"]
    final_c = result["final_constraints"]
    uc_aktif = result["query"]["use_case"]

    tampilkan_html(
        f"""
        <div class="sec-head">
            <p class="sec-title">Rekomendasi Sesuai Kebutuhanmu: {html.escape(uc_aktif)}</p>
            <span class="sec-sub">Terbuka lintas kategori fisik selama memenuhi syarat spesifikasi</span>
        </div>
        """
    )

    if result["relaxed"]:
        cand_val = f"0 → {result['final_candidate_count']} laptop"
        cand_sub = "Ditemukan setelah penyesuaian"
        status_color = t["amber_text"]
        status_text = "Syarat Dilonggarkan"
        status_sub = f"{len(result['relaxation_log'])} penyesuaian otomatis"
    else:
        cand_val = f"{result['strict_match_count']:,} laptop".replace(",", ".")
        cand_sub = f"Dari total {total_rows:,} katalog".replace(",", ".")
        status_color = t["green_text"]
        status_text = "Sesuai 100%"
        status_sub = f"Menampilkan Top-{len(result['items'])}"

    tampilkan_banner_ringkasan([
        {
            "label": "Kebutuhan Aktif",
            "value": kb["use_cases"][uc_aktif]["short_label"],
            "sub": f"Batas bobot: ≤ {init_c['max_weight_kg']:.2f} kg",
        },
        {
            "label": "Budget Aktif",
            "value": format_idr(init_c["max_price_idr"]),
            "sub": f"Estimasi ~{format_eur(init_c['max_price_idr'] / KURS_EUR_IDR)}",
        },
        {"label": "Kandidat Cocok", "value": cand_val, "sub": cand_sub},
        {"label": "Status Filter", "value": status_text, "sub": status_sub, "color": status_color},
    ])

    if result["relaxed"]:
        steps_html = "".join(
            f"<li><strong>{html.escape(s['label'])}:</strong> {html.escape(s['message'])} "
            f"<em>({html.escape(s['found_count'])} kandidat)</em></li>"
            for s in result["relaxation_log"]
        )
        tampilkan_html(
            f"""
            <div class="relax-banner">
                <strong>Penyesuaian Syarat Otomatis:</strong>
                Belum ada laptop yang memenuhi seluruh filter awal sekaligus, sehingga sistem melonggarkan syarat berikut secara bertahap:
                <ol>{steps_html}</ol>
                <div style="margin-top: 0.35rem; font-size: 0.8rem;">
                    Batas aktif sekarang: Budget ≤ <strong>{format_idr(final_c['max_price_idr'])}</strong> &nbsp;&nbsp;
                    Berat ≤ <strong>{final_c['max_weight_kg']:.2f} kg</strong> &nbsp;&nbsp;
                    RAM ≥ <strong>{final_c['min_ram_gb']} GB</strong>.
                </div>
            </div>
            """
        )

    if not result["items"]:
        st.info("Tidak ada kandidat yang dapat ditampilkan.")
        return

    for item in result["items"]:
        kartu_rekomendasi(item)


def halaman_kategori(engine, df):
    tampilkan_html(
        """
        <div class="sec-head">
            <p class="sec-title">Kategori Laptop</p>
            <span class="sec-sub">Jelajahi katalog berdasarkan jenis fisik perangkat atau lini Apple / MacBook</span>
        </div>
        """
    )

    jumlah_kat = df["TypeName"].value_counts().to_dict()
    jumlah_apple = int((df["Company"] == "Apple").sum())
    daftar_kat = [
        ("Gaming", f"GAMING ({jumlah_kat.get('Gaming', 0)})"),
        ("Ultrabook", f"ULTRABOOK ({jumlah_kat.get('Ultrabook', 0)})"),
        ("Notebook", f"NOTEBOOK ({jumlah_kat.get('Notebook', 0)})"),
        ("2 in 1 Convertible", f"2 IN 1 ({jumlah_kat.get('2 in 1 Convertible', 0)})"),
        ("Workstation", f"WORKSTATION ({jumlah_kat.get('Workstation', 0)})"),
        ("Netbook", f"NETBOOK ({jumlah_kat.get('Netbook', 0)})"),
        ("Apple / MacBook", f"APPLE ({jumlah_apple})"),
    ]

    r1 = st.columns(4, gap="small")
    for col, (kunci, label) in zip(r1, daftar_kat[:4]):
        with col:
            tombol_nav_teks(label, f"cat_btn_{kunci}", st.session_state.selected_category == kunci, pilih_kategori, (kunci,))
    r2 = st.columns(4, gap="small")
    for col, (kunci, label) in zip(r2[:3], daftar_kat[4:]):
        with col:
            tombol_nav_teks(label, f"cat_btn_{kunci}", st.session_state.selected_category == kunci, pilih_kategori, (kunci,))
    tampilkan_html('<div class="tab-spacer"></div>')

    kat_aktif = st.session_state.selected_category
    f1, f2 = st.columns([2.2, 1.4], gap="medium", vertical_alignment="center")
    with f1:
        batas_label = st.selectbox(
            "Filter Harga Kategori",
            options=["Semua Harga", "≤ Rp 10.000.000", "≤ Rp 15.000.000", "≤ Rp 25.000.000", "≤ Rp 40.000.000"],
            key="cat_price_cap",
            filter_mode=None,
        )
    with f2:
        st.selectbox(
            "Urutkan",
            options=["Performa Tertinggi", "Harga Termurah", "Harga Termahal", "Paling Ringan", "RAM Terbesar"],
            key="catalog_sort",
            filter_mode=None,
        )

    peta_harga = {
        "Semua Harga": None,
        "≤ Rp 10.000.000": 10_000_000,
        "≤ Rp 15.000.000": 15_000_000,
        "≤ Rp 25.000.000": 25_000_000,
        "≤ Rp 40.000.000": 40_000_000,
    }

    cat_df = engine.search_catalog(
        category_filter=kat_aktif,
        sort_by=st.session_state.catalog_sort,
        max_price_idr=peta_harga[batas_label],
    )
    total = len(cat_df)
    st.caption(f"Menampilkan kategori **{kat_aktif}** — {total:,} laptop tersedia.".replace(",", "."))

    if total == 0:
        st.info("Tidak ada laptop di kategori ini untuk batas harga tersebut. Coba pilih 'Semua Harga'.")
        return

    per_hal = 12
    maks_hal = max(1, math.ceil(total / per_hal))
    hal = min(st.session_state.catalog_page, maks_hal)
    st.session_state.catalog_page = hal

    mulai = (hal - 1) * per_hal
    daftar = [r.to_dict() for _, r in cat_df.iloc[mulai : mulai + per_hal].iterrows()]
    for i in range(0, len(daftar), 3):
        cols = st.columns(3, gap="medium")
        for j, lap in enumerate(daftar[i : i + 3]):
            with cols[j]:
                kartu_produk_ringkas(lap, engine, prefix=f"cat_{kat_aktif}")

    if maks_hal > 1:
        p1, p2, p3 = st.columns([1, 2, 1])
        with p1:
            if st.button("← Sebelumnya", key="cprev", disabled=hal <= 1, width="stretch"):
                st.session_state.catalog_page = hal - 1
                st.rerun()
        with p2:
            tampilkan_html(f'<div style="text-align:center; padding-top:0.4rem; font-size:0.84rem;">Halaman {hal} dari {maks_hal}</div>')
        with p3:
            if st.button("Berikutnya →", key="cnext", disabled=hal >= maks_hal, width="stretch"):
                st.session_state.catalog_page = hal + 1
                st.rerun()


def halaman_keranjang(df, engine):
    cart_ids = list(st.session_state.cart_ids)

    h1, h2 = st.columns([2.8, 1.6], vertical_alignment="center")
    with h1:
        tampilkan_html('<div class="sec-head" style="margin-bottom:0;"><p class="sec-title">Keranjang &amp; Perbandingan</p></div>')
    with h2:
        if cart_ids:
            st.button("Kosongkan Keranjang", on_click=kosongkan_keranjang, width="stretch")

    if not cart_ids:
        st.info("Keranjang masih kosong. Klik tombol **+ Keranjang** pada laptop mana saja untuk menyimpan dan membandingkan spesifikasinya.")
        b1, b2 = st.columns([1.2, 1.2])
        with b1:
            st.button("Jelajahi Home", type="primary", on_click=pindah_halaman, args=("Home", True), width="stretch")
        with b2:
            st.button("Lihat Kategori", on_click=pindah_halaman, args=("Kategori", True), width="stretch")
        return

    isi_keranjang = []
    for cid in cart_ids:
        cocok = df[df["laptop_id"] == cid]
        if not cocok.empty:
            isi_keranjang.append(cocok.iloc[0].to_dict())

    total_idr = sum(int(r["price_idr"]) for r in isi_keranjang)
    total_eur = sum(float(r["Price (Euro)"]) for r in isi_keranjang)

    tampilkan_banner_ringkasan([
        {"label": "Jumlah Laptop", "value": f"{len(isi_keranjang)} unit", "sub": "Siap dibandingkan"},
        {"label": "Total Estimasi (IDR)", "value": format_idr(total_idr), "sub": f"Kurs 1 EUR = {format_idr(KURS_EUR_IDR)}"},
        {
            "label": "Total Harga Asli (EUR)",
            "value": format_eur(total_eur),
            "sub": f"Rata-rata {format_idr(total_idr / max(len(isi_keranjang), 1))}",
        },
    ])

    st.markdown("#### Daftar Laptop Tersimpan")
    for lap in isi_keranjang:
        lid = int(lap["laptop_id"])
        img_uri = ambil_gambar_base64(lap["image_path"])
        nama = html.escape(str(lap["display_name"]))
        cap_group, caps = engine.evaluate_capabilities(lap, use_case=None)
        cap_html = buat_tag_kemampuan(caps, cap_group, ringkas=True)
        baris1 = gabung_spasi([lap["cpu_full"], f"RAM {int(lap['RAM (GB)'])} GB", lap["Memory_clean"]], 0.8)
        baris2 = gabung_spasi([lap["gpu_full"], f"{lap['Inches']:.1f}\" {lap['resolution_px']}"], 0.8)

        with st.container(border=True):
            c1, c2, c3 = st.columns([0.8, 2.25, 1.2], gap="medium", vertical_alignment="center")
            with c1:
                tampilkan_html(f'<div class="img-frame compact" style="height:110px;"><img src="{img_uri}" alt="{nama}" /></div>')
            with c2:
                tampilkan_html(
                    f"""
                    <div class="laptop-title">{nama}</div>
                    <div class="badge-row">
                        <span class="badge badge-cat">{html.escape(str(lap['TypeName']))}</span>
                        <span class="badge">{html.escape(str(lap['OpSys']))}</span>
                        <span class="badge">{lap['Weight (kg)']:.2f} kg</span>
                    </div>
                    <div class="compact-specs" style="min-height:auto; margin-top:0.35rem;">{baris1}<br/>{baris2}</div>
                    {cap_html}
                    """
                )
            with c3:
                tampilkan_html(
                    f"""
                    <div style="text-align:right; margin-bottom:0.45rem; white-space:nowrap;">
                        <div class="price-idr compact" style="white-space:nowrap;">{format_idr(lap['price_idr'])}</div>
                        <div class="price-eur">{format_eur(lap['Price (Euro)'])}</div>
                    </div>
                    """
                )
                st.button("Hapus", key=f"cart_rm_{lid}", on_click=ubah_keranjang, args=(lid, str(lap["display_name"])), width="stretch")

    st.markdown("#### Perbandingan Spesifikasi Singkat")
    tabel_banding = []
    for lap in isi_keranjang:
        tabel_banding.append({
            "Laptop": lap["display_name"],
            "Kategori": lap["TypeName"],
            "Harga (Rp)": format_idr(lap["price_idr"]),
            "Harga (EUR)": format_eur(lap["Price (Euro)"]),
            "Prosesor": lap["cpu_full"],
            "GPU": lap["gpu_full"],
            "RAM": f"{int(lap['RAM (GB)'])} GB",
            "Penyimpanan": lap["Memory_clean"],
            "Layar": f"{lap['Inches']:.1f}\" {lap['resolution_px']}" + (" IPS" if lap["is_ips"] else ""),
            "Berat": f"{lap['Weight (kg)']:.2f} kg",
            "OS": lap["OpSys"],
        })
    tampilkan_tabel(pd.DataFrame(tabel_banding))


def halaman_rules(kb, result):
    tampilkan_html(
        f"""
        <div class="sec-head">
            <p class="sec-title">Rules &amp; Constraints Aktif</p>
            <span class="sec-sub">Profil aktif: {html.escape(result['query']['use_case'])}</span>
        </div>
        """
    )

    tampilkan_tabel(pd.DataFrame(result["active_rules"]))

    with st.expander("Lihat Aturan Benchmark Kemampuan (CAP-G1..G5 & CAP-C1..C3)"):
        baris_cap = []
        for grup, label in (("gaming", "Gaming"), ("creative_workstation", "Desain / Arsitektur / Editing & Workstation")):
            for r in kb["capability_benchmarks"][grup]:
                baris_cap.append({
                    "ID": r["id"],
                    "Konteks": label,
                    "Game / Software": r["name"],
                    "RAM Min": f"{r['min_ram_gb']} GB",
                    "CPU Min": r["min_cpu_tier"],
                    "GPU Score Min": r["min_gpu_score"],
                    "Wajib Dedicated": "Ya" if r["require_dedicated_gpu"] else "Tidak",
                    "Wajib SSD": "Ya" if r["require_ssd"] else "Tidak",
                    "Acuan Resmi": r.get("source", "-"),
                })
        tampilkan_tabel(pd.DataFrame(baris_cap))

    with st.expander("Lihat Katalog Lengkap Aturan (R-01 s.d. R-20)"):
        rules_df = pd.DataFrame(kb["rules"]).rename(columns={
            "id": "Rule ID",
            "scope": "Cakupan",
            "category": "Kategori",
            "condition": "Kondisi (IF)",
            "action": "Aksi (THEN)",
            "rationale": "Alasan Domain",
        })
        tampilkan_tabel(rules_df)


def rapikan_grafik(fig):
    t = WARNA
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor=t["plotly_bg"],
        paper_bgcolor=t["plotly_bg"],
        font=dict(color=t["text"], size=11.5),
        legend=dict(font=dict(color=t["text"])),
    )
    fig.update_xaxes(gridcolor=t["plotly_grid"], zerolinecolor=t["plotly_grid"], tickfont=dict(color=t["text"]), automargin=True)
    fig.update_yaxes(gridcolor=t["plotly_grid"], zerolinecolor=t["plotly_grid"], tickfont=dict(color=t["text"]), automargin=True)
    fig.update_traces(textfont=dict(color=t["text"]), selector=dict(type="bar"))
    return fig


def halaman_dataset(df, budget_idr):
    t = WARNA
    tampilkan_html(
        """
        <div class="sec-head">
            <p class="sec-title">Eksplorasi Dataset</p>
            <span class="sec-sub">Statistik 1.275 laptop hasil ekstraksi fitur</span>
        </div>
        """
    )

    med_idr = df["price_idr"].median()
    med_eur = df["Price (Euro)"].median()
    min_idr = df["price_idr"].min()
    max_idr = df["price_idr"].max()
    ssd_pct = df["has_ssd"].mean() * 100.0

    tampilkan_banner_ringkasan([
        {"label": "Total Laptop", "value": f"{len(df):,}".replace(",", "."), "sub": "0 missing value"},
        {"label": "Jumlah Merek", "value": f"{df['Company'].nunique()}", "sub": f"{df['TypeName'].nunique()} kategori fisik"},
        {"label": "Median Harga", "value": f"Rp {med_idr / 1e6:.1f} jt".replace(".", ","), "sub": format_eur(med_eur)},
        {
            "label": "Rentang Harga",
            "value": f"Rp {min_idr / 1e6:.1f}–{max_idr / 1e6:.1f} jt".replace(".", ","),
            "sub": f"{ssd_pct:.1f}% pakai SSD".replace(".", ","),
        },
    ])

    r1c1, r1c2 = st.columns(2, gap="medium")
    with r1c1:
        st.markdown("**Distribusi Kategori Laptop**")
        cat_df = df["TypeName"].value_counts().reset_index()
        cat_df.columns = ["Kategori", "Jumlah"]
        cat_df = cat_df.sort_values("Jumlah", ascending=True)
        fig_cat = px.bar(cat_df, x="Jumlah", y="Kategori", orientation="h", text="Jumlah",
                         color="Kategori", color_discrete_map=WARNA_KATEGORI)
        fig_cat.update_traces(textposition="outside", cliponaxis=False)
        fig_cat.update_layout(showlegend=False, height=330, margin=dict(l=12, r=52, t=10, b=10),
                              xaxis_title="Jumlah Laptop", yaxis_title="",
                              xaxis=dict(range=[0, cat_df["Jumlah"].max() * 1.24]))
        rapikan_grafik(fig_cat)
        st.plotly_chart(fig_cat, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with r1c2:
        st.markdown("**Top 12 Merek Laptop**")
        br_df = df["Company"].value_counts().head(12).reset_index()
        br_df.columns = ["Merek", "Jumlah"]
        br_df = br_df.sort_values("Jumlah", ascending=True)
        fig_br = px.bar(br_df, x="Jumlah", y="Merek", orientation="h", text="Jumlah",
                        color_discrete_sequence=[t["accent"]])
        fig_br.update_traces(textposition="outside", cliponaxis=False)
        fig_br.update_layout(height=330, margin=dict(l=12, r=52, t=10, b=10),
                             xaxis_title="Jumlah Laptop", yaxis_title="",
                             xaxis=dict(range=[0, br_df["Jumlah"].max() * 1.24]))
        rapikan_grafik(fig_br)
        st.plotly_chart(fig_br, width="stretch", theme=None, config=PLOTLY_CONFIG)

    r2c1, r2c2 = st.columns(2, gap="medium")
    with r2c1:
        st.markdown("**Distribusi Harga Estimasi (Juta Rupiah)**")
        plot_df = df.copy()
        plot_df["Harga (Juta Rp)"] = plot_df["price_idr"] / 1_000_000.0
        fig_hist = px.histogram(plot_df, x="Harga (Juta Rp)", nbins=32, color_discrete_sequence=[t["accent"]], opacity=0.88)
        med_m = med_idr / 1e6
        bud_m = budget_idr / 1e6
        fig_hist.add_vline(x=med_m, line_dash="dash", line_color=t["text"])
        fig_hist.add_vline(x=bud_m, line_dash="dot", line_color=t["green_text"], line_width=2)
        fig_hist.add_annotation(
            x=med_m, y=1.03, yref="paper", text=f"Median {med_m:.1f} jt".replace(".", ","),
            showarrow=False, xanchor="left" if med_m >= bud_m else "right",
            xshift=4 if med_m >= bud_m else -4, font=dict(size=11, color=t["text"]),
        )
        fig_hist.add_annotation(
            x=bud_m, y=0.92, yref="paper", text=f"Budget {bud_m:.1f} jt".replace(".", ","),
            showarrow=False, xanchor="right" if bud_m < med_m else "left",
            xshift=-6 if bud_m < med_m else 6, font=dict(size=11, color=t["green_text"]),
        )
        fig_hist.update_layout(height=345, margin=dict(l=12, r=15, t=34, b=10), yaxis_title="Jumlah Laptop")
        rapikan_grafik(fig_hist)
        st.plotly_chart(fig_hist, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with r2c2:
        st.markdown("**Sebaran Harga vs Bobot per Kategori**")
        fig_sc = px.scatter(
            plot_df, x="Weight (kg)", y="Harga (Juta Rp)", color="TypeName",
            color_discrete_map=WARNA_KATEGORI,
            hover_data=["display_name", "RAM (GB)", "cpu_full", "gpu_full", "Memory_clean"],
            opacity=0.76,
        )
        fig_sc.update_layout(
            height=345, margin=dict(l=12, r=10, t=38, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text="", font=dict(size=10, color=t["text"])),
        )
        rapikan_grafik(fig_sc)
        st.plotly_chart(fig_sc, width="stretch", theme=None, config=PLOTLY_CONFIG)

    r3c1, r3c2 = st.columns(2, gap="medium")
    with r3c1:
        st.markdown("**Distribusi Tipe Penyimpanan**")
        st_df = df["storage_type"].value_counts().reset_index()
        st_df.columns = ["Tipe", "Jumlah"]
        st_df = st_df.sort_values("Jumlah", ascending=True)
        fig_st = px.bar(st_df, x="Jumlah", y="Tipe", orientation="h", text="Jumlah", color_discrete_sequence=["#64748B"])
        fig_st.update_traces(textposition="outside", cliponaxis=False)
        fig_st.update_layout(height=305, margin=dict(l=12, r=52, t=10, b=10),
                             yaxis_title="", xaxis_title="Jumlah Laptop",
                             xaxis=dict(range=[0, st_df["Jumlah"].max() * 1.24]))
        rapikan_grafik(fig_st)
        st.plotly_chart(fig_st, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with r3c2:
        st.markdown("**Distribusi Kelas CPU & GPU**")
        tiers = ["Entry", "Mid", "High"]
        cpu_c = [int((df["cpu_tier"] == x).sum()) for x in tiers]
        gpu_c = [int((df["gpu_tier"] == x).sum()) for x in tiers]
        fig_tier = go.Figure(data=[
            go.Bar(name="CPU Tier", x=tiers, y=cpu_c, marker_color=t["accent"], text=cpu_c, textposition="outside", cliponaxis=False),
            go.Bar(name="GPU Tier", x=tiers, y=gpu_c, marker_color="#64748B", text=gpu_c, textposition="outside", cliponaxis=False),
        ])
        fig_tier.update_layout(
            barmode="group", height=305, margin=dict(l=12, r=10, t=34, b=10), yaxis_title="Jumlah Laptop",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=t["text"])),
            yaxis=dict(range=[0, max(cpu_c + gpu_c) * 1.22]),
        )
        rapikan_grafik(fig_tier)
        st.plotly_chart(fig_tier, width="stretch", theme=None, config=PLOTLY_CONFIG)

    st.markdown("##### Tabel Katalog Lengkap")
    ds_kw = st.text_input("Saring tabel dataset", placeholder="Ketik merek, model, CPU, atau GPU...", key="ds_table_filter")
    view_df = df
    if ds_kw.strip():
        kw = ds_kw.strip().lower()
        mask = (
            df["display_name"].str.lower().str.contains(kw, regex=False)
            | df["cpu_full"].str.lower().str.contains(kw, regex=False)
            | df["gpu_full"].str.lower().str.contains(kw, regex=False)
            | df["TypeName"].str.lower().str.contains(kw, regex=False)
        )
        view_df = df.loc[mask]

    per_hal = 15
    total = len(view_df)
    maks_hal = max(1, math.ceil(total / per_hal))
    hal = min(st.session_state.ds_page, maks_hal)
    st.session_state.ds_page = hal
    mulai = (hal - 1) * per_hal

    baris_tabel = []
    for _, r in view_df.iloc[mulai : mulai + per_hal].iterrows():
        baris_tabel.append({
            "Merek": r["Company"],
            "Produk": r["Product"],
            "Kategori": r["TypeName"],
            "Estimasi (Rp)": format_idr(r["price_idr"]),
            "Harga (EUR)": format_eur(r["Price (Euro)"]),
            "CPU": f"{r['cpu_full']} ({r['cpu_tier']})",
            "RAM": f"{int(r['RAM (GB)'])} GB",
            "Penyimpanan": r["Memory_clean"],
            "GPU": f"{r['gpu_full']} ({r['gpu_tier']})",
            "Resolusi": r["resolution_px"],
            "Berat": f"{r['Weight (kg)']:.2f} kg",
            "OS": r["OpSys"],
        })
    st.caption(
        f"Menampilkan baris {mulai + 1 if total else 0}–{min(mulai + per_hal, total)} "
        f"dari {total:,} hasil.".replace(",", ".")
    )
    if baris_tabel:
        tampilkan_tabel(pd.DataFrame(baris_tabel))
    else:
        st.info("Tidak ada data yang cocok.")

    if maks_hal > 1:
        p1, p2, p3 = st.columns([1, 2, 1])
        with p1:
            if st.button("← Sebelumnya", key="dsprev", disabled=hal <= 1, width="stretch"):
                st.session_state.ds_page = hal - 1
                st.rerun()
        with p2:
            tampilkan_html(f'<div style="text-align:center; padding-top:0.4rem; font-size:0.84rem;">Halaman {hal} dari {maks_hal}</div>')
        with p3:
            if st.button("Berikutnya →", key="dsnext", disabled=hal >= maks_hal, width="stretch"):
                st.session_state.ds_page = hal + 1
                st.rerun()


def tampilkan_footer():
    tampilkan_html(
        """
        <div class="site-footer">
            LaptopKu &nbsp;&nbsp; Kelompok 11 — Muhammad Irham Zidny (1301223461) &nbsp;&nbsp; Telkom University
        </div>
        """
    )


def main():
    kb, df, engine = muat_sistem()
    inisialisasi_state()
    pasang_css()

    query = tampilkan_sidebar(kb)
    tampilkan_navbar()

    if st.session_state.get("last_notice"):
        st.toast(st.session_state.last_notice)
        st.session_state.last_notice = None

    if st.session_state.search_query.strip():
        halaman_pencarian(engine)
    else:
        page = st.session_state.active_page
        if page == "Home":
            result = engine.recommend(query)
            halaman_home(result, engine, kb, len(df))
        elif page == "Kategori":
            halaman_kategori(engine, df)
        elif page == "Keranjang":
            halaman_keranjang(df, engine)
        elif page == "Rules":
            result = engine.recommend(query)
            halaman_rules(kb, result)
        elif page == "Dataset":
            halaman_dataset(df, query["max_budget_idr"])

    tampilkan_footer()


if __name__ == "__main__":
    main()
