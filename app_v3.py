import asyncio
import base64
import os
import re
from datetime import datetime
from decimal import Decimal as D, InvalidOperation

import flet as ft
import flet_map as fm
from pydantic import BaseModel, Field, ValidationError

# Bagian identitas aplikasi
JUDUL_APP = "Margin Kedai"
SUBJUDUL_APP = "Coffee Cost Intelligence"

# Bagian palet warna
WINE = "#4A0E1B"
WINE_DARK = "#2B060F"
SOFT = "#F5ECEF"
LINE = "#E8E2E1"
INK = "#1F191A"
MUT = "#6E6566"
BG = "#F7F5F1"
TEAL = ("#0F766E", "#ECFDF8", "#99E6D8")
CARAMEL = ("#B45309", "#FFF7E6", "#FBD38D")
BIRU = ("#1D4ED8", "#EFF4FF", "#BFD3FE")
CARD_BG = "#FFFFFF"

BAD = ("#9F1239", "#FFF1F2", "#FECDD3")
GOOD = ("#166534", "#F0FDF4", "#BBF7D0")
WARN = ("#92400E", "#FFFBEB", "#FDE68A")
INFO = ("#0F766E", "#ECFDF8", "#99E6D8")

# Bagian parameter ekonomi
PORSI_BULAN = 3000
BIAYA_LAIN = D(6600)
HARGA_ROASTERY_B = 132000
ONGKIR_B = 30000

# Bagian preset animasi
ANIM_FAST = ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC)
ANIM_MED = ft.Animation(280, ft.AnimationCurve.EASE_OUT_CUBIC)
ANIM_SLOW = ft.Animation(560, ft.AnimationCurve.EASE_OUT_CUBIC)

CARD_SHADOW = ft.BoxShadow(
    spread_radius=0,
    blur_radius=14,
    color=ft.Colors.with_opacity(0.04, "#1F191A"),
    offset=ft.Offset(0, 4),
)

HOVER_SHADOW = ft.BoxShadow(
    spread_radius=0,
    blur_radius=20,
    color=ft.Colors.with_opacity(0.09, WINE),
    offset=ft.Offset(0, 7),
)

HERO_SHADOW = ft.BoxShadow(
    spread_radius=0,
    blur_radius=18,
    color=ft.Colors.with_opacity(0.20, WINE_DARK),
    offset=ft.Offset(0, 6),
)


class Nota(BaseModel):
    bahan: str = Field(min_length=1)
    supplier: str = Field(min_length=1)
    jumlah: D = Field(gt=0)
    harga_per_satuan: D = Field(gt=0)


LABEL_FIELD = {
    "bahan": "Bahan",
    "supplier": "Supplier",
    "jumlah": "Jumlah (kg / L)",
    "harga_per_satuan": "Harga per satuan",
}


def margin(jual: D, harga_kg: D, gram: D) -> tuple[D, D]:
    hpp = BIAYA_LAIN + harga_kg * gram / 1000
    return hpp, (jual - hpp) / jual * 100


def rp(n) -> str:
    return "Rp" + f"{int(round(n)):,}".replace(",", ".")


def _nota_item(waktu, bahan, supplier, qty, sat, harga, status, warna):
    return {
        "waktu": waktu,
        "bahan": bahan,
        "supplier": supplier,
        "jumlah": f"{qty:g} {sat}",
        "harga": rp(harga),
        "total": rp(qty * harga),
        "status": status,
        "warna": warna,
    }


# Bagian data contoh riwayat nota
DUMMY_NOTA_20 = [
    _nota_item("23 Des", "Kopi Robusta", "Roastery A", 10, "kg", 165000, "Tinggi", BAD),
    _nota_item("22 Des", "Fresh Milk", "Dairy Prima", 24, "L", 18000, "Hemat", GOOD),
    _nota_item("21 Des", "Strawberry Puree", "Tani Segar Tanggamus", 5, "kg", 59000, "Hemat", GOOD),
    _nota_item("20 Des", "Gula Aren", "Aren Liwa Asli", 15, "L", 28000, "Hemat", GOOD),
    _nota_item("19 Des", "Arabika", "Roast Lab BDL", 3, "kg", 215000, "Normal", INFO),
    _nota_item("18 Des", "Kopi Robusta", "Roastery A", 10, "kg", 165000, "Tinggi", BAD),
    _nota_item("17 Des", "Fresh Milk", "Susu Mitra Lampung", 24, "L", 19500, "Normal", INFO),
    _nota_item("16 Des", "Strawberry Puree", "Berry Supply ID", 4, "kg", 68000, "Tinggi", BAD),
    _nota_item("15 Des", "Gula Aren", "Gula Nusantara", 10, "L", 30500, "Normal", INFO),
    _nota_item("14 Des", "Fresh Milk", "FreshMart Grosir", 12, "L", 21000, "Tinggi", BAD),
    _nota_item("13 Des", "Kopi Robusta", "Roastery C", 10, "kg", 138000, "Normal", INFO),
    _nota_item("12 Des", "Gula Aren", "Aren Liwa Asli", 15, "L", 28000, "Hemat", GOOD),
    _nota_item("11 Des", "Strawberry Puree", "Agri Buah Lampung", 5, "kg", 62500, "Normal", INFO),
    _nota_item("10 Des", "Fresh Milk", "Dairy Prima", 24, "L", 18000, "Hemat", GOOD),
    _nota_item("09 Des", "Arabika", "Roast Lab BDL", 2, "kg", 215000, "Normal", INFO),
    _nota_item("08 Des", "Kopi Robusta", "Roastery B", 10, "kg", 135000, "Hemat", GOOD),
    _nota_item("06 Des", "Gula Aren", "Sari Manis Grosir", 10, "L", 32000, "Tinggi", BAD),
    _nota_item("05 Des", "Fresh Milk", "Susu Mitra Lampung", 24, "L", 19500, "Normal", INFO),
    _nota_item("03 Des", "Strawberry Puree", "Tani Segar Tanggamus", 5, "kg", 59000, "Hemat", GOOD),
    _nota_item("01 Des", "Kopi Robusta", "Roastery B", 10, "kg", 120000, "Hemat", GOOD),
]

# Bagian data contoh audit log dan keputusan
DUMMY_LOG_20 = [
    ["23 Des 13:40", "Draf PO-KOPI-001 dibuat (10 kg Robusta)", "Sistem", "Menunggu persetujuan pemilik", "Menunggu izin"],
    ["23 Des 13:15", "Peringatan anomali margin Es Kopi Susu", "Agen", "Margin 45% (-5 pp dari target)", "Sistem"],
    ["22 Des 17:20", "PO-SUSU-014 · 24 L Fresh Milk", "Telegram demo", "Dairy Prima · Rp462.000", "Terkirim"],
    ["22 Des 09:10", "Verifikasi nota Fresh Milk selesai", "Sistem", "Harga efektif Rp18.000/L sesuai", "Terkirim"],
    ["21 Des 16:05", "PO-STRW-009 · 5 kg Strawberry Puree", "Email demo", "Tani Segar Tanggamus · Rp310.000", "Terkirim"],
    ["20 Des 14:30", "PO-AREN-011 · 15 L Gula Aren", "Email demo", "Aren Liwa Asli · Rp435.000", "Terkirim"],
    ["19 Des 11:45", "PO-ARAB-004 · 3 kg Arabika", "Email demo", "Roast Lab BDL · Rp645.000", "Terkirim"],
    ["18 Des 18:10", "Deteksi lonjakan Robusta +37,5%", "Sistem", "Roastery A naik Rp120rb → Rp165rb", "Sistem"],
    ["18 Des 15:00", "PO-KOPI-000 · 10 kg Robusta (lama)", "Telegram demo", "Ditolak pemilik (harga terlalu tinggi)", "Ditolak"],
    ["17 Des 10:25", "Cek takaran resep barista otomatis", "Agen", "Rata-rata tetap 20 g/cup (normal)", "Sistem"],
    ["16 Des 13:50", "PO-STRW-008 · 4 kg Berry Supply ID", "Email demo", "Ditolak — beralih ke Tanggamus", "Ditolak"],
    ["15 Des 16:30", "PO-AREN-010 · 10 L Gula Nusantara", "Email demo", "Total Rp320.000 (inc. ongkir)", "Terkirim"],
    ["14 Des 11:10", "PO-SUSU-013 · 12 L FreshMart", "Telegram demo", "Pembelian darurat saat stok tipis", "Terkirim"],
    ["13 Des 09:40", "Pembandingan 3 roastery selesai", "Agen", "Roastery B unggul Rp1.800.000/bln", "Sistem"],
    ["12 Des 15:20", "PO-AREN-009 · 15 L Aren Liwa Asli", "Email demo", "Total Rp435.000 (inc. ongkir)", "Terkirim"],
    ["11 Des 14:05", "PO-STRW-007 · 5 kg Agri Buah", "Email demo", "Total Rp335.000 (inc. ongkir)", "Terkirim"],
    ["10 Des 10:00", "PO-SUSU-012 · 24 L Dairy Prima", "Telegram demo", "Total Rp462.000 (inc. ongkir)", "Terkirim"],
    ["08 Des 16:15", "PO-KOPI-098 · 10 kg Roastery B", "Email demo", "Total Rp1.350.000 (terverifikasi)", "Terkirim"],
    ["06 Des 12:30", "PO-AREN-008 · 10 L Sari Manis", "Email demo", "Ditolak — di atas patokan Rp28rb/L", "Ditolak"],
    ["01 Des 09:00", "Snapshot awal bulan Desember 2026", "Sistem", "Baseline Robusta Rp120.000/kg", "Sistem"],
]


def parse_angka(raw: str | None, desimal: bool = False) -> D:
    """Bersihkan input angka format Indonesia (mis. 'Rp165.000' atau '10,5')."""
    s = (raw or "").strip().lower()
    s = re.sub(r"rp|\s|/kg|/l|kg|liter|l", "", s)
    if not s:
        raise InvalidOperation("Kosong")
    if desimal:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
            s = s.replace(".", "")
        elif "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
    else:
        s = s.replace(".", "").replace(",", "")
    return D(s)


def ekstrak_demo(teks_input: str) -> dict[str, str]:
    """Parser sederhana untuk mode demo saat OPENAI_API_KEY belum diisi."""
    t = (teks_input or "").strip()
    hasil = {"bahan": "", "supplier": "", "jumlah": "", "harga_per_satuan": ""}
    if not t:
        return hasil
    m_qty = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kg|liter|l)\b", t, re.I)
    if m_qty:
        hasil["jumlah"] = m_qty.group(1).replace(",", ".")
    m_hrg = re.search(r"rp\s*([\d.]+)", t, re.I)
    if m_hrg:
        hasil["harga_per_satuan"] = m_hrg.group(1).replace(".", "")
    parts = [p.strip() for p in re.split(r",(?!\d)", t) if p.strip()]
    if parts:
        bahan_kandidat = re.sub(r"\d+(?:[.,]\d+)?\s*(?:kg|liter|l)\b", "", parts[0], flags=re.I).strip()
        if bahan_kandidat:
            hasil["bahan"] = bahan_kandidat
    if len(parts) >= 3:
        hasil["supplier"] = parts[2]
    return hasil


async def ekstrak_ai(teks_input: str, gambar: bytes | None) -> Nota:
    """LLM hanya membaca nota. Perhitungan tetap dilakukan Python."""
    from openai import AsyncOpenAI

    isi = [{"type": "text", "text": "Ekstrak satu baris nota belanja bahan kedai kopi ini: " + teks_input}]
    if gambar:
        jenis = "png" if gambar.startswith(b"\x89PNG") else "jpeg"
        url = f"data:image/{jenis};base64," + base64.b64encode(gambar).decode()
        isi.append({"type": "image_url", "image_url": {"url": url}})
    async with AsyncOpenAI() as klien:
        hasil = await klien.chat.completions.parse(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "user", "content": isi}],
            response_format=Nota,
        )
    nota = hasil.choices[0].message.parsed
    if nota is None:
        raise ValueError("Model tidak mengembalikan data nota")
    return nota


# Bagian komponen UI
def teks(v, size=14, color=INK, bold=False, medium=False, **kw):
    w = ft.FontWeight.W_700 if bold else (ft.FontWeight.W_500 if medium else None)
    return ft.Text(v, size=size, color=color, weight=w, **kw)


def badge(v, warna, icon=None):
    isi = []
    if icon:
        isi.append(ft.Icon(icon, size=13, color=warna[0]))
    isi.append(teks(v, 11.5, warna[0], medium=True))
    return ft.Container(
        ft.Row(isi, spacing=4, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=warna[1],
        border=ft.Border.all(1, warna[2]),
        border_radius=99,
        padding=ft.Padding.symmetric(vertical=4, horizontal=10),
    )


def pill_row(v, warna, icon=None):
    return ft.Row([badge(v, warna, icon)], tight=True)


def ikon_kotak(icon, warna_fg=WINE, warna_bg=SOFT, size=38):
    return ft.Container(
        ft.Icon(icon, size=size * 0.5, color=warna_fg),
        width=size,
        height=size,
        bgcolor=warna_bg,
        border_radius=10,
        alignment=ft.Alignment.CENTER,
    )


def pasang_hover(
    c: ft.Container,
    normal_bd=None,
    hover_bd=None,
    scale_hover=1.012,
    normal_sh=CARD_SHADOW,
    hover_sh=HOVER_SHADOW,
):
    c.animate = ANIM_FAST
    c.animate_scale = ANIM_FAST
    c.scale = 1.0

    def _hover(e):
        on = str(e.data).lower() == "true"
        c.scale = scale_hover if on else 1.0
        if normal_bd is not None or hover_bd is not None:
            c.border = hover_bd if on else normal_bd
        c.shadow = hover_sh if on else normal_sh
        try:
            c.update()
        except Exception:
            pass

    c.on_hover = _hover
    return c


def card(
    *isi,
    col=12,
    bg=CARD_BG,
    fg=LINE,
    padding=20,
    gradient=None,
    shadow=CARD_SHADOW,
    spacing=12,
    hover=False,
    scale_hover=1.010,
    height=None,
):
    bd = None if gradient else ft.Border.all(1, fg)
    c = ft.Container(
        ft.Column(list(isi), spacing=spacing, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        col={"xs": 12, "lg": col} if isinstance(col, int) else col,
        bgcolor=None if gradient else bg,
        gradient=gradient,
        border=bd,
        border_radius=14,
        padding=padding,
        shadow=shadow,
        height=height,
    )
    if hover:
        hover_bd = None if gradient else ft.Border.all(1, "#D8BEC5")
        pasang_hover(c, normal_bd=bd, hover_bd=hover_bd, scale_hover=scale_hover, normal_sh=shadow)
    return c


def grid(*isi, spacing=16):
    return ft.ResponsiveRow(list(isi), spacing=spacing, run_spacing=spacing)


def tombol(label, klik, utama=False, icon=None, danger=False, **kw):
    if utama:
        bg, fg, bd = WINE, "#FFFFFF", WINE
    elif danger:
        bg, fg, bd = "#FFF1F2", "#9F1239", "#FECDD3"
    else:
        bg, fg, bd = "#FFFFFF", WINE, LINE
    gaya = ft.ButtonStyle(
        bgcolor={ft.ControlState.DEFAULT: bg, ft.ControlState.DISABLED: "#F1EEED"},
        color={ft.ControlState.DEFAULT: fg, ft.ControlState.DISABLED: "#9E9596"},
        shape=ft.RoundedRectangleBorder(radius=9),
        side={ft.ControlState.DEFAULT: ft.BorderSide(1, bd), ft.ControlState.DISABLED: ft.BorderSide(1, LINE)},
        padding=ft.Padding.symmetric(horizontal=15, vertical=11),
        elevation=0,
    )
    return ft.Button(content=label, icon=icon, on_click=klik, style=gaya, **kw)


def gaya_input(label, value="", **kw):
    return ft.TextField(
        label=label,
        value=value,
        border_radius=10,
        border_color=LINE,
        focused_border_color=WINE,
        bgcolor="#FCFBFA",
        content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        text_size=14,
        label_style=ft.TextStyle(color=MUT, size=13),
        **kw,
    )


def header_kartu(judul, sub=None, kanan=None, icon=None):
    kiri_isi = [teks(judul, 15.5, bold=True)]
    if sub:
        kiri_isi.append(teks(sub, 12, MUT))
    row_kiri = ft.Row(
        ([ikon_kotak(icon, TEAL[0], TEAL[1], size=34)] if icon else []) + [ft.Column(kiri_isi, spacing=2, expand=True)],
        spacing=10,
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    items = [row_kiri]
    if kanan is not None:
        items.append(kanan)
    return ft.Row(items, alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)


def chip_filter(label, aktif, klik):
    return ft.Container(
        teks(label, 12, "#FFFFFF" if aktif else INK, medium=True),
        bgcolor=WINE if aktif else "#F6F3F2",
        border=ft.Border.all(1, WINE if aktif else LINE),
        border_radius=99,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        ink=True,
        on_click=klik,
    )


def footer_paging(halaman_idx, total_item, per_hal, on_prev, on_next, label_item="data"):
    if total_item == 0:
        return teks(f"0 {label_item} ditemukan", 12, MUT)
    mulai = halaman_idx * per_hal + 1
    akhir = min(total_item, (halaman_idx + 1) * per_hal)
    max_hal = max(0, (total_item - 1) // per_hal)
    return ft.Row(
        [
            teks(f"Menampilkan {mulai}–{akhir} dari {total_item} {label_item}", 12, MUT, expand=True),
            ft.Row(
                [
                    tombol("Sebelumnya", on_prev, disabled=(halaman_idx <= 0), icon=ft.Icons.ARROW_BACK_ROUNDED),
                    teks(f"{halaman_idx + 1} / {max_hal + 1}", 12.5, INK, bold=True),
                    tombol("Berikutnya", on_next, disabled=(halaman_idx >= max_hal), icon=ft.Icons.ARROW_FORWARD_ROUNDED),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def main(page: ft.Page):
    page.title = JUDUL_APP
    page.bgcolor = BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=WINE, use_material3=True)

    file_picker = ft.FilePicker()
    if hasattr(page, "services"):
        page.services.append(file_picker)

    st = {
        "tab": 0,
        "po": "Menunggu izin",
        "qty": 10,
        "kanal": "Email demo",
        "editing_qty": False,
        "log": [],
        "pilih": "135000",
        "foto": None,
        "foto_nama": None,
        "verif": False,
        "nota_list": [],
        "nota_filter": "Semua",
        "nota_q": "",
        "nota_page": 0,
        "log_filter": "Semua",
        "log_page": 0,
        "last_hp": None,
        "detail_buka": False,
        "bar_aktif": "Roastery B",
        "bar_anim_done": False,
        "step_aktif": 1,
        "map_rev": 0,
    }

    menu = [
        ("Ringkasan", ft.Icons.HOME_OUTLINED, ft.Icons.HOME_ROUNDED, "Pantau margin menu kopi & rekomendasi bahan baku"),
        ("Input Nota", ft.Icons.RECEIPT_LONG_OUTLINED, ft.Icons.RECEIPT_LONG_ROUNDED, "Catat & ekstrak nota kopi, susu, strawberry & gula aren"),
        ("Supplier", ft.Icons.STOREFRONT_OUTLINED, ft.Icons.STOREFRONT_ROUNDED, "Bandingkan supplier bahan kedai kopi & simulasi margin"),
        ("Jejak Agen", ft.Icons.ROUTE_OUTLINED, ft.Icons.ROUTE_ROUNDED, "Alur penalaran deteksi anomali biaya bahan kopi"),
        ("Persetujuan", ft.Icons.VERIFIED_USER_OUTLINED, ft.Icons.VERIFIED_USER_ROUNDED, "Tinjau Purchase Order & verifikasi hasil"),
    ]

    def toast(pesan, warna=TEAL):
        page.show_dialog(ft.SnackBar(ft.Text(pesan, color="#FFFFFF"), bgcolor=warna[0]))

    def bar_biaya(baris):
        maks = max((b[4] for b in baris), default=0) or 1
        hasil = []
        for nama, harga, ongkir, moq, total, catatan, rek in baris:
            warna = TEAL[0] if rek else "#A8A29E"
            hasil.append(
                ft.Column(
                    [
                        ft.Row(
                            [
                                teks(nama, 13, bold=rek, expand=True),
                                teks(f"{rp(total)}/bln" if total else catatan, 13, warna, bold=True),
                            ]
                        ),
                        ft.ProgressBar(value=total / maks, color=warna, bgcolor="#ECE9E4", bar_height=10, border_radius=99),
                        teks(
                            f"{rp(harga)} + ongkir {rp(ongkir)} · MOQ {moq} · {catatan}"
                            if total
                            else "Harga belum tersedia — tandai minta penawaran",
                            11,
                            MUT,
                        ),
                    ],
                    spacing=3,
                )
            )
        return hasil

    def pindah(i):
        if st["tab"] == i:
            return
        st["putar"] = st.get("putar", 0) + 1
        st["tab"] = i
        if i == 0:
            st["bar_anim_done"] = False
        render()

    def buka_bahan(nama_bahan: str):
        dd_bahan.value = nama_bahan
        dd_area.value = "Semua"
        pindah(2)

    # Bagian ringkasan
    def ringkasan():
        hp = (page.width or 1200) < 800

        def kpi(judul, nilai, tag, sub, warna, icon, hero=False):
            fg = "#FFFFFF" if hero else INK
            sub_c = "#EBD7DC" if hero else MUT
            pill = (
                ft.Container(
                    teks(tag, 11.5, "#FFFFFF", medium=True),
                    bgcolor=ft.Colors.with_opacity(0.18, "#FFFFFF"),
                    border=ft.Border.all(1, ft.Colors.with_opacity(0.28, "#FFFFFF")),
                    border_radius=99,
                    padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                )
                if hero
                else badge(tag, warna)
            )
            ic_box = (
                ikon_kotak(icon, "#FFFFFF", ft.Colors.with_opacity(0.15, "#FFFFFF"), size=32)
                if hero
                else ikon_kotak(icon, *{"Margin es kopi susu": CARAMEL, "Harga Robusta/kg": BIRU}.get(judul, TEAL)[:2], size=32)
            )
            return card(
                ft.Row(
                    [teks(judul, 12.5, sub_c, medium=True, expand=True), ic_box],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(expand=True),
                teks(nilai, 23, fg, bold=True),
                ft.Row(
                    [pill, teks(sub, 11.5, sub_c, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                col={"xs": 12, "sm": 6, "lg": 3},
                bg=None if hero else CARD_BG,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                    colors=[WINE, WINE_DARK],
                )
                if hero
                else None,
                shadow=HERO_SHADOW if hero else CARD_SHADOW,
                padding=16,
                spacing=6,
                hover=True,
                height=144,
            )

        status_warna = {"Menunggu izin": WARN, "Terkirim (simulasi)": GOOD, "Ditolak": BAD}[st["po"]]

        poin_inti = [
            (
                "Penyebab utama",
                "Harga Kopi Robusta dari Roastery A naik +37,5% (Rp120.000 → Rp165.000/kg) sejak nota 18 Desember.",
                ft.Icons.TRENDING_UP_ROUNDED,
                BAD,
            ),
            (
                "Dampak ke kedai",
                "Margin Es Kopi Susu turun dari target 50% menjadi 45% — potensi rugi Rp2.700.000/bulan.",
                ft.Icons.LOCAL_CAFE_OUTLINED,
                WARN,
            ),
            (
                "Langkah terbaik",
                "Beralih ke Roastery B (efektif Rp135.000/kg termasuk ongkir), lalu cek juga harga Fresh Milk & Strawberry Puree.",
                ft.Icons.CHECK_CIRCLE_OUTLINE,
                GOOD,
            ),
        ]

        kartu_poin = [
            ft.Container(
                ft.Row(
                    [
                        ikon_kotak(ic, w[0], w[1], size=34),
                        ft.Column([teks(jdl, 12.5, w[0], bold=True), teks(isi, 13, INK)], spacing=2, expand=True),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                bgcolor="#FCFBFA",
                border=ft.Border.all(1, LINE),
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=14, vertical=11),
            )
            for jdl, isi, ic, w in poin_inti
        ]

        detail_tersembunyi = [
            ("Situasi", "Margin turun 50% → 45%"),
            ("Alasan", "Robusta naik Rp120.000 → Rp165.000"),
            ("Area", "Biji Robusta, menu Es Kopi Susu"),
            ("Waktu", "Sejak nota 18 Desember"),
            ("Pihak", "Roastery A; keputusan pemilik"),
            ("Aksi", "Bandingkan roastery & setujui PO"),
        ]

        def buat_panel_detail(buka: bool):
            if not buka:
                return ft.Container(height=0)
            return ft.Container(
                grid(
                    *[
                        ft.Container(
                            ft.Column([teks(k, 11, MUT, medium=True), teks(v, 12.5, INK, medium=True)], spacing=2),
                            col={"xs": 12, "sm": 6},
                            bgcolor="#F7F4F4",
                            border_radius=8,
                            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                        )
                        for k, v in detail_tersembunyi
                    ],
                    spacing=8,
                ),
                padding=ft.Padding.only(top=4),
            )

        panel_detail = ft.Container(content=buat_panel_detail(st["detail_buka"]))

        def toggle_detail(e):
            st["detail_buka"] = not st["detail_buka"]
            render()

        btn_detail = ft.TextButton(
            content="Sembunyikan rincian" if st["detail_buka"] else "Lihat rincian lengkap",
            icon=ft.Icons.EXPAND_LESS_ROUNDED if st["detail_buka"] else ft.Icons.EXPAND_MORE_ROUNDED,
            on_click=toggle_detail,
            style=ft.ButtonStyle(color=MUT),
        )

        # Bagian grafik batang interaktif
        data_batang = [
            ("Awal", 120000, "#9CA3AF", "Patokan", "Harga awal sebelum kenaikan. Margin tepat di target 50%."),
            ("Roastery A", 165000, "#BE123C", "+37,5%", "Supplier aktif saat ini. Margin Es Kopi Susu turun ke 45%."),
            ("Roastery B", 135000, "#15803D", "Terbaik", "Harga efektif inc. ongkir. Memulihkan margin ke 48,3%."),
            ("Roastery C", 138000, "#64748B", "+15%", "Ongkir lebih mahal dibanding B sehingga efektif lebih tinggi."),
        ]
        info_map = {n: (h, c, k, desc) for n, h, c, k, desc in data_batang}

        def teks_info_bar(nama):
            h, _, k, desc = info_map[nama]
            return f"{nama}, {rp(h)}/kg ({k}) — {desc}"

        lbl_bar_info = teks(teks_info_bar(st["bar_aktif"]), 12, INK, medium=True)
        box_bar_info = ft.Container(
            ft.Row(
                [ft.Icon(ft.Icons.TOUCH_APP_OUTLINED, size=15, color=WINE), ft.Container(lbl_bar_info, expand=True)],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor="#F8F5F5",
            border=ft.Border.all(1, LINE),
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=12, vertical=9),
        )

        bar_refs: dict[str, ft.Container] = {}
        kolom_batang = []

        def pilih_bar(nama):
            st["bar_aktif"] = nama
            lbl_bar_info.value = teks_info_bar(nama)
            for nm, b_ct in bar_refs.items():
                aktif = nm == nama
                b_ct.border = ft.Border.all(2, INK) if aktif else None
                b_ct.opacity = 1.0 if aktif else 0.72
            try:
                page.update()
            except Exception:
                pass

        for nama_s, harga, warna_b, ket_b, _ in data_batang:
            target_h = max(46, (harga / 165000) * 124)
            awal_h = target_h if st["bar_anim_done"] else 16
            aktif = nama_s == st["bar_aktif"]
            bar_ct = ft.Container(
                width=48,
                height=awal_h,
                bgcolor=warna_b,
                opacity=1.0 if aktif else 0.74,
                border=ft.Border.all(2, INK) if aktif else None,
                border_radius=ft.BorderRadius.only(top_left=9, top_right=9, bottom_left=0, bottom_right=0),
                animate=ANIM_SLOW,
                animate_opacity=ANIM_FAST,
                ink=True,
                tooltip=f"Klik untuk detail {nama_s}: {rp(harga)}/kg",
                on_click=lambda e, n=nama_s: pilih_bar(n),
                on_hover=lambda e, n=nama_s: pilih_bar(n) if str(e.data).lower() == "true" else None,
            )
            bar_refs[nama_s] = bar_ct
            kolom_batang.append(
                ft.Column(
                    [
                        teks(rp(harga), 10.5, INK, bold=True),
                        teks(ket_b, 10, warna_b if nama_s in ("Roastery A", "Roastery B") else MUT, medium=True),
                        ft.Container(height=3),
                        bar_ct,
                    ],
                    alignment=ft.MainAxisAlignment.END,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                    spacing=2,
                )
            )

        pb_pemulihan = ft.ProgressBar(
            value=0.67 if st["bar_anim_done"] else 0.05,
            color=GOOD[0],
            bgcolor="#ECE6E7",
            bar_height=10,
            border_radius=99,
        )

        if not st["bar_anim_done"]:
            async def jalankan_animasi_ringkasan():
                await asyncio.sleep(0.08)
                if st["tab"] != 0:
                    return
                st["bar_anim_done"] = True
                for nm, b_ct in bar_refs.items():
                    h_val = info_map[nm][0]
                    b_ct.height = max(46, (h_val / 165000) * 124)
                pb_pemulihan.value = 0.30
                try:
                    page.update()
                    await asyncio.sleep(0.14)
                    if st["tab"] == 0:
                        pb_pemulihan.value = 0.52
                        page.update()
                        await asyncio.sleep(0.14)
                    if st["tab"] == 0:
                        pb_pemulihan.value = 0.67
                        page.update()
                except Exception:
                    pass

            page.run_task(jalankan_animasi_ringkasan)

        grafik_batang = ft.Column(
            [
                ft.Container(
                    ft.Row(
                        kolom_batang,
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                    height=180,
                    padding=ft.Padding.only(top=8, left=4, right=4),
                    border=ft.Border.only(bottom=ft.BorderSide(1.5, LINE)),
                ),
                ft.Row(
                    [
                        ft.Container(
                            teks(n, 11.5, INK if n == st["bar_aktif"] else MUT, bold=(n == "Roastery B"), text_align=ft.TextAlign.CENTER),
                            expand=True,
                        )
                        for n, _, _, _, _ in data_batang
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_AROUND,
                ),
                box_bar_info,
            ],
            spacing=8,
        )

        tinggi_tengah = None if (hp or st["detail_buka"]) else 468

        banner_aksi = card(
            ft.ResponsiveRow(
                [
                    ft.Row(
                        [
                            ikon_kotak(ft.Icons.LIGHTBULB_OUTLINE, GOOD[0], GOOD[1], size=42),
                            ft.Column(
                                [
                                    teks("Rekomendasi: Pindah ke Roastery B", 15, bold=True),
                                    teks("Harga efektif Rp135.000/kg (termasuk ongkir) — menghemat biaya Kopi Robusta bulanan.", 12.5, MUT),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                        col={"xs": 12, "md": 8},
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        [
                            badge("Hemat Rp1.800.000/bulan", GOOD, ft.Icons.TRENDING_UP_ROUNDED),
                            tombol("Tinjau PO", lambda e: pindah(4), True, icon=ft.Icons.ARROW_FORWARD_ROUNDED),
                        ],
                        spacing=10,
                        wrap=True,
                        col={"xs": 12, "md": 4},
                        alignment=ft.MainAxisAlignment.END,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=12,
                run_spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bg="#F9F6F6",
            fg="#E9DFE1",
            padding=18,
            hover=True,
            scale_hover=1.005,
        )

        bahan_cepat = [
            ("Fresh Milk", "Rp18.000/L", "Hemat Rp1.500/L", GOOD, ft.Icons.LOCAL_CAFE_OUTLINED),
            ("Strawberry Puree", "Rp59.000/kg", "3 supplier aktif", INFO, ft.Icons.STOREFRONT_OUTLINED),
            ("Gula Aren", "Rp28.000/L", "Stabil", GOOD, ft.Icons.CHECK_CIRCLE_OUTLINE),
            ("Arabika", "Belum lengkap", "2 perlu penawaran", WARN, ft.Icons.WARNING_AMBER_ROUNDED),
        ]

        kartu_cepat = []
        for nm_b, hrg_b, st_b, wr_b, ic_b in bahan_cepat:
            ct_b = ft.Container(
                ft.Column(
                    [
                        ft.Row([teks(nm_b, 13.5, INK, bold=True, expand=True), ft.Icon(ic_b, size=16, color=wr_b[0])]),
                        teks(hrg_b, 15, {"Fresh Milk": BIRU, "Strawberry Puree": BAD, "Gula Aren": CARAMEL}.get(nm_b, TEAL)[0], bold=True),
                        pill_row(st_b, wr_b),
                    ],
                    spacing=6,
                ),
                col={"xs": 12, "sm": 6, "lg": 3},
                bgcolor=CARD_BG,
                border=ft.Border.all(1, LINE),
                border_radius=12,
                padding=14,
                ink=True,
                on_click=lambda e, b=nm_b: buka_bahan(b),
                shadow=CARD_SHADOW,
            )
            pasang_hover(ct_b, ft.Border.all(1, LINE), ft.Border.all(1, "#D8BEC5"), scale_hover=1.012)
            kartu_cepat.append(ct_b)

        return [
            grid(
                kpi("Estimasi rugi/bulan", "Rp900.000" if st["verif"] else "Rp2.700.000", "Sisa" if st["verif"] else "Bocor", "20 g × 100 cup × 30 hari", BAD, ft.Icons.TRENDING_DOWN_ROUNDED, hero=True),
                kpi("Margin es kopi susu", "48,3%" if st["verif"] else "45%", "-1,7 pp" if st["verif"] else "-5 pp", "Target 50%", WARN if st["verif"] else BAD, ft.Icons.PERCENT_ROUNDED),
                kpi("Harga Robusta/kg", "Rp135.000" if st["verif"] else "Rp165.000", "+12,5%" if st["verif"] else "+37,5%", "Awal Rp120.000", WARN if st["verif"] else BAD, ft.Icons.PRICE_CHANGE_OUTLINED),
                kpi("Status tindakan", st["po"], "3 roastery", "Keputusan pemilik", status_warna, ft.Icons.PENDING_ACTIONS_OUTLINED),
            ),
            grid(
                card(
                    header_kartu(
                        "Ringkasan Kebocoran Biaya",
                        "Inti masalah dari nota bahan kopi terakhir dalam bahasa sederhana",
                        kanan=badge("Perlu tindakan", BAD, ft.Icons.WARNING_AMBER_ROUNDED),
                        icon=ft.Icons.INSIGHTS_ROUNDED,
                    ),
                    ft.Column(kartu_poin, spacing=10),
                    ft.Row([btn_detail], alignment=ft.MainAxisAlignment.START),
                    panel_detail,
                    ft.Container(expand=True),
                    ft.Divider(height=1, color=LINE),
                    ft.Row(
                        [
                            tombol("Bandingkan 3 Roastery", lambda e: buka_bahan("Kopi Robusta"), True, icon=ft.Icons.COMPARE_ARROWS_ROUNDED),
                            tombol("Lihat Jejak Agen", lambda e: pindah(3), icon=ft.Icons.ROUTE_OUTLINED),
                        ],
                        wrap=True,
                        spacing=10,
                    ),
                    col=7,
                    spacing=12,
                    height=tinggi_tengah,
                ),
                card(
                    header_kartu("Harga Kopi Robusta/kg", "Arahkan kursor atau klik batang untuk detail", icon=ft.Icons.BAR_CHART_ROUNDED),
                    grafik_batang,
                    ft.Container(expand=True),
                    ft.Divider(height=1, color=LINE),
                    ft.Column(
                        [
                            ft.Row(
                                [teks("Jalur Pemulihan Margin", 14, bold=True, expand=True), badge("48,3% / 50% target", GOOD)],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            pb_pemulihan,
                            ft.Row(
                                [teks("45% sekarang", 11.5, BAD[0], medium=True), teks("48,3% Roastery B", 11.5, GOOD[0], bold=True), teks("50% target", 11.5, MUT)],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                        ],
                        spacing=7,
                    ),
                    col=5,
                    spacing=12,
                    height=tinggi_tengah,
                ),
            ),
            banner_aksi,
            ft.Column(
                [
                    ft.Row([teks("Pantauan Bahan Kedai Kopi Lainnya", 14.5, INK, bold=True, expand=True), teks("Klik kartu untuk bandingkan supplier", 12, MUT)]),
                    grid(*kartu_cepat, spacing=12),
                ],
                spacing=10,
            ),
        ]

    # Bagian input nota
    f_teks = gaya_input(
        "Teks atau isi CSV",
        "Kopi Robusta 10 kg, Rp165.000/kg, Roastery A",
        multiline=True,
        min_lines=3,
        max_lines=5,
        hint_text="Contoh: Fresh Milk 12 L, Rp18.000/L, Dairy Prima",
    )
    f_bahan = gaya_input("Bahan", "Kopi Robusta")
    f_supplier = gaya_input("Supplier", "Roastery A")
    f_jumlah = gaya_input("Jumlah (kg / L)", "10", keyboard_type=ft.KeyboardType.NUMBER)
    f_harga = gaya_input("Harga per satuan (angka)", "165000", prefix=teks("Rp ", 13, MUT), keyboard_type=ft.KeyboardType.NUMBER)
    isian = [f_bahan, f_supplier, f_jumlah, f_harga]

    PATOKAN_HARGA = [
        ("robusta", 120000, 135000, "Roastery B", "kg"),
        ("fresh milk", 19500, 18000, "Dairy Prima", "L"),
        ("susu", 19500, 18000, "Dairy Prima", "L"),
        ("strawberry", 68000, 59000, "Tani Segar Tanggamus", "kg"),
        ("gula aren", 30500, 28000, "Aren Liwa Asli", "L"),
        ("aren", 30500, 28000, "Aren Liwa Asli", "L"),
        ("arabika", 215000, 215000, "Roast Lab BDL", "kg"),
    ]

    lbl_file = teks("Belum ada berkas dipilih (opsional: JPG, PNG, CSV)", 12, MUT)
    preview_total = teks("Rp1.650.000", 20, WINE, bold=True)
    lbl_cek_hrg = teks("", 12.5, INK, medium=True)
    lbl_cek_sub = teks("", 11.5, MUT)
    box_cek_hrg = ft.Container(
        ft.Row(
            [
                ikon_kotak(ft.Icons.WARNING_AMBER_ROUNDED, BAD[0], BAD[1], size=34),
                ft.Column([lbl_cek_hrg, lbl_cek_sub], spacing=2, expand=True),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=BAD[1],
        border=ft.Border.all(1, BAD[2]),
        border_radius=10,
        padding=12,
        animate=ANIM_MED,
    )

    info = teks("Periksa isian sebelum disimpan.", 12.5, MUT)
    info_box = ft.Container(
        ft.Row([ft.Icon(ft.Icons.INFO_OUTLINE, size=16, color=INFO[0]), ft.Container(info, expand=True)], spacing=8),
        bgcolor=INFO[1],
        border=ft.Border.all(1, INFO[2]),
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        animate=ANIM_MED,
    )

    def set_info(pesan: str, warna=INFO):
        info.value = pesan
        info.color = warna[0]
        info_box.bgcolor = warna[1]
        info_box.border = ft.Border.all(1, warna[2])
        info_box.content.controls[0].color = warna[0]

    def evaluasi_harga(bahan_str: str, harga_val: D):
        b = (bahan_str or "").lower()
        for key, awal, terbaik, sup_rek, sat in PATOKAN_HARGA:
            if key in b:
                diff_pct = (float(harga_val) - awal) / awal * 100
                if float(harga_val) > terbaik * 1.05:
                    return (
                        f"Lebih tinggi {diff_pct:+.1f}% dari patokan awal ({rp(awal)}/{sat})".replace(".", ","),
                        f"Rekomendasi: cek {sup_rek} ({rp(terbaik)}/{sat} efektif inc. ongkir).",
                        BAD,
                        ft.Icons.WARNING_AMBER_ROUNDED,
                    )
                if float(harga_val) <= terbaik:
                    return (
                        f"Sesuai / lebih hemat dari harga terbaik ({rp(terbaik)}/{sat})",
                        f"Harga beli sudah kompetitif dibanding patokan {rp(awal)}/{sat}.",
                        GOOD,
                        ft.Icons.CHECK_CIRCLE_OUTLINE,
                    )
                return (
                    f"Wajar — mendekati patokan {rp(awal)}/{sat}",
                    f"Opsi termurah tersedia di {sup_rek} ({rp(terbaik)}/{sat}).",
                    INFO,
                    ft.Icons.INFO_OUTLINE,
                )
        return (
            "Belum ada patokan harga untuk bahan ini",
            "Nota tetap bisa disimpan untuk membangun riwayat harga.",
            INFO,
            ft.Icons.INFO_OUTLINE,
        )

    def update_preview(e=None):
        try:
            q = parse_angka(f_jumlah.value, desimal=True)
            h = parse_angka(f_harga.value, desimal=False)
            if q > 0 and h > 0:
                preview_total.value = rp(q * h)
                preview_total.color = WINE
                jdl_c, sub_c, w_c, ic_c = evaluasi_harga(f_bahan.value or "", h)
            else:
                preview_total.value = "—"
                preview_total.color = MUT
                jdl_c, sub_c, w_c, ic_c = "Menunggu jumlah & harga valid", "Isi angka lebih dari 0.", WARN, ft.Icons.INFO_OUTLINE
        except (InvalidOperation, ValueError):
            preview_total.value = "Format belum valid"
            preview_total.color = BAD[0]
            jdl_c, sub_c, w_c, ic_c = "Format angka belum sesuai", "Gunakan angka saja (mis. 165000).", BAD, ft.Icons.WARNING_AMBER_ROUNDED

        lbl_cek_hrg.value = jdl_c
        lbl_cek_hrg.color = w_c[0]
        lbl_cek_sub.value = sub_c
        box_cek_hrg.bgcolor = w_c[1]
        box_cek_hrg.border = ft.Border.all(1, w_c[2])
        ic_box = box_cek_hrg.content.controls[0]
        ic_box.bgcolor = "#FFFFFF"
        ic_box.content.name = ic_c
        ic_box.content.color = w_c[0]
        if e:
            page.update()

    f_bahan.on_change = update_preview
    f_jumlah.on_change = update_preview
    f_harga.on_change = update_preview

    def reset_form(e):
        f_teks.value = ""
        for fld in isian:
            fld.value = ""
        st["foto"] = None
        st["foto_nama"] = None
        lbl_file.value = "Belum ada berkas dipilih (opsional: JPG, PNG, CSV)"
        lbl_file.color = MUT
        set_info("Form dibersihkan. Silakan pilih contoh atau ketik nota baru.", INFO)
        update_preview()
        page.update()

    def isi_contoh(teks_contoh: str):
        f_teks.value = teks_contoh
        d = ekstrak_demo(teks_contoh)
        f_bahan.value = d["bahan"]
        f_supplier.value = d["supplier"]
        f_jumlah.value = d["jumlah"]
        f_harga.value = d["harga_per_satuan"]
        update_preview()
        set_info("Contoh nota dimuat. Silakan periksa lalu klik 'Simpan nota'.", INFO)
        page.update()

    async def pilih_file(e):
        files = await file_picker.pick_files(
            with_data=True,
            allowed_extensions=["jpg", "jpeg", "png", "csv"],
            file_type=ft.FilePickerFileType.CUSTOM,
        )
        if not files or not files[0].bytes:
            return
        f = files[0]
        st["foto_nama"] = f.name
        if f.name.lower().endswith(".csv"):
            f_teks.value = f.bytes.decode("utf-8", "replace")[:2000]
            st["foto"] = None
        else:
            st["foto"] = f.bytes
        lbl_file.value = f"Berkas aktif: {f.name}"
        lbl_file.color = GOOD[0]
        set_info(f"Berkas dipilih: {f.name}. Klik 'Ekstrak data' untuk memproses.", GOOD)
        page.update()

    async def ekstrak(e):
        if not os.getenv("OPENAI_API_KEY"):
            d = ekstrak_demo(f_teks.value or "")
            f_bahan.value = d["bahan"]
            f_supplier.value = d["supplier"]
            f_jumlah.value = d["jumlah"]
            f_harga.value = d["harga_per_satuan"]
            update_preview()
            set_info("Mode demo: teks diekstrak secara lokal (OPENAI_API_KEY belum diatur).", WARN)
        else:
            set_info("Membaca nota dengan AI…", INFO)
            page.update()
            try:
                n = await ekstrak_ai(f_teks.value or "", st["foto"])
                for field, v in zip(isian, [n.bahan, n.supplier, n.jumlah, n.harga_per_satuan]):
                    if field is f_harga:
                        field.value = str(int(round(v)))
                    else:
                        field.value = str(v).replace(".", ",") if field is f_jumlah else str(v)
                update_preview()
                set_info("Ekstraksi selesai. Periksa kembali hasilnya sebelum disimpan.", GOOD)
            except Exception as err:
                set_info(f"Gagal membaca nota ({type(err).__name__}). Silakan isi manual.", BAD)
        page.update()

    def simpan(e):
        try:
            qty_d = parse_angka(f_jumlah.value, desimal=True)
            hrg_d = parse_angka(f_harga.value, desimal=False)
            n = Nota(
                bahan=(f_bahan.value or "").strip(),
                supplier=(f_supplier.value or "").strip(),
                jumlah=qty_d,
                harga_per_satuan=hrg_d,
            )
            tot = n.jumlah * n.harga_per_satuan
            satuan = "L" if any(k in n.bahan.lower() for k in ("milk", "susu", "aren", "sirup")) else "kg"
            _, _, w_c, _ = evaluasi_harga(n.bahan, n.harga_per_satuan)
            lbl_st = "Tinggi" if w_c == BAD else ("Hemat" if w_c == GOOD else "Normal")
            st["nota_list"].insert(
                0,
                {
                    "waktu": datetime.now().strftime("%H:%M:%S"),
                    "bahan": n.bahan,
                    "supplier": n.supplier,
                    "jumlah": f"{n.jumlah:g} {satuan}",
                    "harga": rp(n.harga_per_satuan),
                    "total": rp(tot),
                    "status": lbl_st,
                    "warna": w_c,
                },
            )
            st["nota_page"] = 0
            set_info(f"Nota tersimpan di sesi ini — Total: {rp(tot)}", GOOD)
            render()
            toast(f"Nota tersimpan, total {rp(tot)}")
        except InvalidOperation:
            set_info("Jumlah dan Harga harus berupa angka yang valid.", BAD)
        except ValidationError as err:
            kolom = ", ".join(LABEL_FIELD.get(str(x["loc"][0]), str(x["loc"][0])) for x in err.errors())
            set_info(f"Periksa kembali kolom: {kolom}. Pastikan terisi dan bernilai > 0.", BAD)
            page.update()

    def nota():
        hp = (page.width or 1200) < 800
        update_preview()
        zona_upload = ft.Container(
            ft.Column(
                [
                    ikon_kotak(ft.Icons.UPLOAD_FILE_OUTLINED, WINE, "#FFFFFF", size=38),
                    teks("Unggah foto nota atau berkas CSV", 13, INK, medium=True),
                    lbl_file,
                    tombol("Pilih foto nota / CSV", pilih_file, icon=ft.Icons.FOLDER_OPEN_OUTLINED),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            bgcolor="#F9F6F6",
            border=ft.Border.all(1.2, "#DFD3D6"),
            border_radius=12,
            padding=14,
            alignment=ft.Alignment.CENTER,
        )
        pasang_hover(zona_upload, ft.Border.all(1.2, "#DFD3D6"), ft.Border.all(1.4, WINE), scale_hover=1.006, normal_sh=None, hover_sh=CARD_SHADOW)

        chips_contoh = ft.Row(
            [
                ft.TextButton("Robusta", on_click=lambda e: isi_contoh("Kopi Robusta 10 kg, Rp165.000/kg, Roastery A")),
                ft.TextButton("Fresh Milk", on_click=lambda e: isi_contoh("Fresh Milk 24 L, Rp18.000/L, Dairy Prima")),
                ft.TextButton("Strawberry", on_click=lambda e: isi_contoh("Strawberry Puree 5 kg, Rp59.000/kg, Tani Segar Tanggamus")),
                ft.TextButton("Gula Aren", on_click=lambda e: isi_contoh("Gula Aren 15 L, Rp28.000/L, Aren Liwa Asli")),
            ],
            wrap=True,
            spacing=2,
        )

        semua = st["nota_list"] + DUMMY_NOTA_20
        q_low = (st["nota_q"] or "").strip().lower()
        terfilter = [
            r for r in semua
            if (st["nota_filter"] == "Semua" or r["status"] == st["nota_filter"])
            and (not q_low or q_low in r["bahan"].lower() or q_low in r["supplier"].lower())
        ]
        PER_HAL = 7
        max_p = max(0, (len(terfilter) - 1) // PER_HAL)
        st["nota_page"] = min(st["nota_page"], max_p)
        potong = terfilter[st["nota_page"] * PER_HAL : (st["nota_page"] + 1) * PER_HAL]

        def set_n_filter(val):
            st["nota_filter"] = val
            st["nota_page"] = 0
            render()

        def set_n_cari(e):
            st["nota_q"] = e.control.value or ""
            st["nota_page"] = 0
            render()

        def n_page(delta):
            st["nota_page"] = max(0, min(max_p, st["nota_page"] + delta))
            render()

        cari_nota = gaya_input(
            "Cari bahan / supplier (Enter)…",
            st["nota_q"],
            width=260,
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            on_submit=set_n_cari,
            dense=True,
        )

        header_tbl_nota = ft.Container(
            ft.Row(
                [
                    ft.Container(teks("Waktu", 12, WINE, bold=True), width=82),
                    ft.Container(teks("Bahan", 12, WINE, bold=True), expand=2),
                    ft.Container(teks("Supplier", 12, WINE, bold=True), expand=2),
                    ft.Container(teks("Jumlah", 12, WINE, bold=True), width=80),
                    ft.Container(teks("Harga", 12, WINE, bold=True), width=110),
                    ft.Container(teks("Total", 12, WINE, bold=True), width=120),
                    ft.Container(teks("Status", 12, WINE, bold=True, text_align=ft.TextAlign.CENTER), width=112),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=SOFT,
            border_radius=ft.BorderRadius.only(top_left=10, top_right=10),
            padding=ft.Padding.symmetric(horizontal=16, vertical=11),
        )

        baris_nota = []
        for idx, r in enumerate(potong):
            baris_nota.append(
                ft.Container(
                    ft.Row(
                        [
                            ft.Container(teks(r["waktu"], 12.5, MUT), width=82),
                            ft.Container(teks(r["bahan"], 13, INK, bold=True), expand=2),
                            ft.Container(teks(r["supplier"], 13, INK), expand=2),
                            ft.Container(teks(r["jumlah"], 13, MUT), width=80),
                            ft.Container(teks(r["harga"], 13, INK), width=110),
                            ft.Container(teks(r["total"], 13, WINE, bold=True), width=120),
                            ft.Container(
                                ft.Row([badge(r["status"], r["warna"])], alignment=ft.MainAxisAlignment.CENTER),
                                width=112,
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bgcolor="#FFFFFF" if idx % 2 == 0 else "#FCFBFA",
                    border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
                    padding=ft.Padding.symmetric(horizontal=16, vertical=11),
                )
            )

        if not baris_nota:
            baris_nota.append(
                ft.Container(
                    teks("Tidak ada nota yang cocok dengan pencarian/filter.", 13, MUT, text_align=ft.TextAlign.CENTER),
                    padding=24,
                    alignment=ft.Alignment.CENTER,
                )
            )

        tabel_nota_full = ft.Container(
            ft.Column([header_tbl_nota, *baris_nota], spacing=0),
            border=ft.Border.all(1, LINE),
            border_radius=11,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )


        tinggi_form = None if hp else 536

        return [
            grid(
                card(
                    header_kartu("Sumber data", "Unggah foto/CSV atau tempel teks nota", icon=ft.Icons.DOCUMENT_SCANNER_OUTLINED),
                    zona_upload,
                    f_teks,
                    ft.Column([teks("Coba contoh cepat:", 11.5, MUT), chips_contoh], spacing=2),
                    ft.Container(expand=True),
                    tombol("Ekstrak data", ekstrak, True, icon=ft.Icons.AUTO_AWESOME_OUTLINED),
                    col=5,
                    spacing=11,
                    height=tinggi_form,
                ),
                card(
                    header_kartu("Koreksi & Cek Harga", "Otomatis dibandingkan dengan patokan kedai", icon=ft.Icons.EDIT_NOTE_ROUNDED),
                    grid(
                        ft.Container(f_bahan, col={"xs": 12, "sm": 6}),
                        ft.Container(f_supplier, col={"xs": 12, "sm": 6}),
                        ft.Container(f_jumlah, col={"xs": 12, "sm": 6}),
                        ft.Container(f_harga, col={"xs": 12, "sm": 6}),
                        spacing=12,
                    ),
                    ft.Container(
                        ft.Row(
                            [teks("Estimasi total nota", 13, MUT, medium=True, expand=True), preview_total],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        bgcolor="#F9F6F6",
                        border=ft.Border.all(1, LINE),
                        border_radius=10,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=11),
                    ),
                    box_cek_hrg,
                    info_box,
                    ft.Container(expand=True),
                    ft.Row(
                        [
                            tombol("Reset", reset_form, icon=ft.Icons.REFRESH_ROUNDED),
                            tombol("Simpan nota", simpan, True, icon=ft.Icons.SAVE_OUTLINED),
                        ],
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                    ),
                    col=7,
                    spacing=11,
                    height=tinggi_form,
                ),
            ),
            card(
                header_kartu(
                    f"Riwayat Nota ({len(semua)} data)",
                    f"{len(st['nota_list'])} nota baru sesi ini · 20 nota contoh demo",
                    kanan=badge("Live check", TEAL),
                    icon=ft.Icons.HISTORY_ROUNDED,
                ),
                ft.Row(
                    [
                        ft.Row(
                            [chip_filter(lbl, st["nota_filter"] == lbl, lambda e, v=lbl: set_n_filter(v)) for lbl in ["Semua", "Tinggi", "Normal", "Hemat"]],
                            spacing=8,
                            wrap=True,
                        ),
                        cari_nota,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                    spacing=10,
                ),
                ft.Row([ft.Container(tabel_nota_full, width=760)], scroll=ft.ScrollMode.AUTO) if hp else tabel_nota_full,
                footer_paging(st["nota_page"], len(terfilter), PER_HAL, lambda e: n_page(-1), lambda e: n_page(1), "nota"),
                spacing=12,
            ),
        ]

    # Bagian supplier
    wilayah = {
        "Bandar Lampung": (-5.42, 105.26),
        "Lampung Barat": (-5.03, 104.07),
        "Tanggamus": (-5.50, 104.62),
        "Metro": (-5.11, 105.31),
    }

    toko = {
        "Kopi Robusta": [
            ("Roastery A", "Bandar Lampung", 165000, "kg", (-5.40, 105.21), False),
            ("Roastery B", "Lampung Barat", 135000, "kg", (-5.02, 104.06), True),
            ("Roastery C", "Tanggamus", 138000, "kg", (-5.50, 104.62), False),
        ],
        "Fresh Milk": [
            ("Susu Mitra Lampung", "Bandar Lampung", 19500, "L", (-5.41, 105.24), False),
            ("Dairy Prima", "Metro", 18000, "L", (-5.11, 105.31), True),
            ("FreshMart Grosir", "Bandar Lampung", 21000, "L", (-5.45, 105.29), False),
        ],
        "Strawberry Puree": [
            ("Berry Supply ID", "Bandar Lampung", 68000, "kg", (-5.40, 105.25), False),
            ("Tani Segar Tanggamus", "Tanggamus", 59000, "kg", (-5.49, 104.60), True),
            ("Agri Buah Lampung", "Lampung Barat", 62500, "kg", (-5.05, 104.09), False),
        ],
        "Gula Aren": [
            ("Aren Liwa Asli", "Lampung Barat", 28000, "L", (-5.01, 104.05), True),
            ("Gula Nusantara", "Tanggamus", 30500, "L", (-5.52, 104.65), False),
            ("Sari Manis Grosir", "Bandar Lampung", 32000, "L", (-5.43, 105.27), False),
        ],
        "Arabika": [
            ("Roast Lab BDL", "Bandar Lampung", 215000, "kg", (-5.42, 105.26), True),
            ("Kopi Dataran Tinggi", "Lampung Barat", None, "kg", (-4.97, 104.01), False),
            ("Tanggamus Beans", "Tanggamus", None, "kg", (-5.51, 104.63), False),
        ],
    }

    tabel_biaya = {
        "Kopi Robusta": (
            "60 kg/bln",
            [
                ("Roastery A (kini)", 165000, 0, "5 kg", 9900000, "Aman", False),
                ("Roastery B (rekomendasi)", 132000, 30000, "10 kg", 8100000, "Aman", True),
                ("Roastery C", 130000, 80000, "10 kg", 8280000, "Perlu cek kualitas", False),
            ],
            "Roastery B paling hemat: Rp135.000/kg efektif inc. ongkir.",
        ),
        "Fresh Milk": (
            "180 L/bln",
            [
                ("Susu Mitra Lampung", 19500, 0, "12 L", 3510000, "Aman", False),
                ("Dairy Prima (rekomendasi)", 17500, 30000, "24 L", 3240000, "Aman", True),
                ("FreshMart Grosir", 21000, 0, "6 L", 3780000, "Aman", False),
            ],
            "Dairy Prima hemat Rp270.000/bln (efektif Rp18.000/L).",
        ),
        "Strawberry Puree": (
            "30 kg/bln",
            [
                ("Berry Supply ID", 68000, 0, "2 kg", 2040000, "Aman", False),
                ("Tani Segar Tanggamus", 58000, 15000, "5 kg", 1770000, "Aman", True),
                ("Agri Buah Lampung", 61000, 22500, "5 kg", 1875000, "Aman", False),
            ],
            "Tani Segar Tanggamus paling hemat: Rp59.000/kg efektif.",
        ),
        "Gula Aren": (
            "45 L/bln",
            [
                ("Aren Liwa Asli (rekomendasi)", 27000, 15000, "5 L", 1260000, "Aman", True),
                ("Gula Nusantara", 29500, 15000, "5 L", 1372500, "Aman", False),
                ("Sari Manis Grosir", 32000, 0, "2 L", 1440000, "Aman", False),
            ],
            "Aren Liwa Asli paling ekonomis di Rp28.000/L efektif.",
        ),
        "Arabika": (
            "15 kg/bln",
            [
                ("Roast Lab BDL (tersedia)", 215000, 0, "2 kg", 3225000, "Aman", True),
                ("Kopi Dataran Tinggi", 0, 0, "-", 0, "Menunggu penawaran", False),
                ("Tanggamus Beans", 0, 0, "-", 0, "Menunggu penawaran", False),
            ],
            "2 kandidat perlu diminta penawaran harga terbaru.",
        ),
    }

    lbl_jual_val = teks("Rp18.000", 12.5, WINE, bold=True)
    lbl_gram_val = teks("20 g", 12.5, WINE, bold=True)
    hasil_margin = teks("", 30, WINE, bold=True)
    hasil_status_m = badge("", GOOD)
    hasil_hpp = teks("", 12, INK, medium=True)
    hasil_laba = teks("", 12, MUT)

    def hitung(e=None):
        jual, gram, harga = D(int(s_jual.value)), D(int(s_gram.value)), D(s_sup.value)
        st["pilih"] = s_sup.value
        lbl_jual_val.value = rp(jual)
        lbl_gram_val.value = f"{int(gram)} g"
        hpp, m = margin(jual, harga, gram)
        dasar, _ = margin(D(18000), D(165000), D(20))
        beda = ((jual - hpp) - (D(18000) - dasar)) * PORSI_BULAN
        hasil_margin.value = f"{m:.1f}%".replace(".", ",")
        if m >= 50:
            warna_m, label_m = GOOD, "Target 50% tercapai"
        elif m >= 47:
            warna_m, label_m = WARN, "Mendekati 50%"
        else:
            warna_m, label_m = BAD, "Di bawah 50%"
        hasil_margin.color = warna_m[0]
        hasil_status_m.bgcolor = warna_m[1]
        hasil_status_m.border = ft.Border.all(1, warna_m[2])
        hasil_status_m.content.controls[0].value = label_m
        hasil_status_m.content.controls[0].color = warna_m[0]
        hasil_hpp.value = f"HPP/cup: {rp(hpp)} · Laba/cup: {rp(jual - hpp)}"
        tanda = "-" if beda < 0 else "+"
        hasil_laba.value = f"Selisih laba/bln vs awal: {tanda}{rp(abs(beda))}"
        if e:
            page.update()

    s_sup = ft.Dropdown(
        label="Roastery Kopi Robusta (simulasi)",
        value=st["pilih"],
        on_select=hitung,
        expand=True,
        border_radius=10,
        border_color=LINE,
        focused_border_color=WINE,
        bgcolor="#FCFBFA",
        options=[
            ft.DropdownOption(key=k, text=t)
            for k, t in [
                ("165000", "Roastery A · Rp165.000/kg"),
                ("135000", "Roastery B · Rp135.000/kg"),
                ("138000", "Roastery C · Rp138.000/kg"),
            ]
        ],
    )
    s_jual = ft.Slider(min=16000, max=22000, divisions=12, value=18000, active_color=WINE, on_change=hitung)
    s_gram = ft.Slider(min=14, max=24, divisions=10, value=20, active_color=WINE, on_change=hitung)
    dd_area = ft.Dropdown(
        label="Wilayah",
        value="Semua",
        width=190,
        border_radius=10,
        border_color=LINE,
        focused_border_color=WINE,
        bgcolor="#FCFBFA",
        on_select=lambda e: render(),
        options=[ft.DropdownOption(a) for a in ["Semua", *wilayah]],
    )
    dd_bahan = ft.Dropdown(
        label="Bahan kedai kopi",
        value="Kopi Robusta",
        width=210,
        border_radius=10,
        border_color=LINE,
        focused_border_color=WINE,
        bgcolor="#FCFBFA",
        on_select=lambda e: render(),
        options=[ft.DropdownOption(b) for b in toko],
    )
    diminta: set[str] = set()

    def aksi_toko(nama, harga, bisa_simulasi):
        if bisa_simulasi and harga:
            s_sup.value = str(harga)
            st["pilih"] = str(harga)
        else:
            diminta.add(nama)
            toast(f"{nama} ditandai untuk minta penawaran", CARAMEL)
        render()

    def reset_peta(e):
        st["map_rev"] += 1
        render()

    def supplier():
        hp = (page.width or 1200) < 800
        hitung()
        bahan_aktif = dd_bahan.value
        area_aktif = dd_area.value
        found = [t for t in toko[bahan_aktif] if area_aktif in ("Semua", t[1])]
        pins, daftar = [], []

        for nama, area, harga, satuan, (lat, lon), is_best in found:
            bisa_sim = bahan_aktif == "Kopi Robusta" and harga is not None
            terpilih = bisa_sim and str(harga) == st["pilih"]
            pins.append(
                fm.Marker(
                    coordinates=fm.MapLatitudeLongitude(lat, lon),
                    content=ft.Icon(
                        ft.Icons.LOCATION_ON,
                        color=GOOD[0] if is_best else WINE,
                        size=32,
                        tooltip=f"{nama} ({area})",
                    ),
                )
            )
            if harga:
                ket = f"Efektif {rp(harga)}/{satuan}"
                w_ket = GOOD if is_best else INFO
            elif nama in diminta:
                ket, w_ket = "Menunggu penawaran", INFO
            else:
                ket, w_ket = "Harga belum tersedia", WARN

            if bisa_sim:
                label_btn = "Dipakai" if terpilih else "Pakai"
                btn_dis = False
            elif nama in diminta:
                label_btn = "Ditandai"
                btn_dis = True
            else:
                label_btn = "Minta harga"
                btn_dis = False

            bd_sup = ft.Border.all(1.3 if (is_best or terpilih) else 1, GOOD[2] if is_best else (WINE if terpilih else LINE))
            baris_sup = ft.Container(
                ft.Row(
                    [
                        ikon_kotak(
                            ft.Icons.LOCATION_ON_OUTLINED,
                            GOOD[0] if is_best else WINE,
                            GOOD[1] if is_best else SOFT,
                            size=38,
                        ),
                        ft.Column(
                            [
                                ft.Row(
                                    [teks(nama, 14, bold=True)]
                                    + ([badge("Terbaik", GOOD)] if is_best else ([badge("Aktif", INFO)] if terpilih else [])),
                                    spacing=6,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Row(
                                    [teks(area, 11.5, MUT), teks("·", 11.5, MUT), badge(ket, w_ket)],
                                    spacing=6,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        tombol(
                            label_btn,
                            lambda e, n=nama, h=harga, bs=bisa_sim: aksi_toko(n, h, bs),
                            utama=is_best or terpilih,
                            icon=ft.Icons.CHECK_ROUNDED if (terpilih or nama in diminta) else None,
                            disabled=btn_dis,
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor="#F4FBF6" if is_best else "#FCFBFA",
                border=bd_sup,
                border_radius=11,
                padding=ft.Padding.symmetric(horizontal=13, vertical=11),
            )
            pasang_hover(
                baris_sup,
                normal_bd=bd_sup,
                hover_bd=ft.Border.all(1.3, GOOD[0] if is_best else WINE),
                scale_hover=1.007,
                normal_sh=None,
            )
            daftar.append(baris_sup)

        if area_aktif != "Semua":
            lat_c, lon_c = wilayah[area_aktif]
            pusat_peta, zoom_peta = fm.MapLatitudeLongitude(lat_c, lon_c), 10
        else:
            pusat_peta, zoom_peta = fm.MapLatitudeLongitude(-5.26, 104.70), 8

        peta = fm.Map(
            key=f"map-{bahan_aktif}-{area_aktif}-{st['map_rev']}",
            initial_center=pusat_peta,
            initial_zoom=zoom_peta,
            layers=[
                fm.TileLayer(
                    url_template="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    user_agent_package_name="id.demo.auditmargin",
                ),
                fm.MarkerLayer(markers=pins),
                fm.SimpleAttribution(text="OSM"),
            ],
        )
        q = f"supplier {bahan_aktif} {'Lampung' if area_aktif == 'Semua' else area_aktif}".replace(" ", "+")
        kebutuhan_txt, baris, catatan_tbl = tabel_biaya[bahan_aktif]

        harga_valid = [b for b in baris if b[4] > 0]
        if len(harga_valid) >= 2:
            terendah = min(harga_valid, key=lambda x: x[4])
            tertinggi = max(harga_valid, key=lambda x: x[4])
            selisih_hemat = tertinggi[4] - terendah[4]
            box_ringkas_biaya = ft.Container(
                ft.Row(
                    [
                        ikon_kotak(ft.Icons.TRENDING_UP_ROUNDED, GOOD[0], "#FFFFFF", size=34),
                        ft.Column(
                            [
                                teks(f"Opsi terbaik: {terendah[0].split(' (')[0]}", 12, GOOD[0], bold=True),
                                teks(f"Hemat {rp(selisih_hemat)}/bln dibanding {tertinggi[0].split(' (')[0]}", 11.5, INK, medium=True),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        badge(rp(terendah[4]) + "/bln", GOOD),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor=GOOD[1],
                border=ft.Border.all(1, GOOD[2]),
                border_radius=11,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            )
        else:
            box_ringkas_biaya = ft.Container(
                ft.Row(
                    [
                        ikon_kotak(ft.Icons.INFO_OUTLINE, WARN[0], "#FFFFFF", size=34),
                        teks("Tandai kandidat lain di atas untuk mendapatkan pembanding harga.", 12, WARN[0], expand=True),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor=WARN[1],
                border=ft.Border.all(1, WARN[2]),
                border_radius=11,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            )

        bar_filter = card(
            ft.Row(
                [
                    ft.Row([dd_bahan, dd_area], wrap=True, spacing=10, expand=True),
                    tombol("Cari di Google Maps", None, icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url=f"https://www.google.com/maps/search/{q}"),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
            padding=12,
        )


        tinggi_atas = None if hp else 376
        kartu_peta = card(
            header_kartu(
                f"Peta {bahan_aktif}",
                "Sebaran kandidat demo",
                kanan=ft.IconButton(
                    icon=ft.Icons.REFRESH_ROUNDED,
                    tooltip="Reset fokus ke Lampung",
                    icon_color=WINE,
                    on_click=reset_peta,
                ),
                icon=ft.Icons.MAP_OUTLINED,
            ),
            ft.Container(
                peta,
                height=240,
                border_radius=11,
                border=ft.Border.all(1, LINE),
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
            ),
            ft.Row(
                [
                    ft.Row([ft.Icon(ft.Icons.LOCATION_ON, size=14, color=GOOD[0]), teks("Terbaik", 11, MUT)], spacing=3),
                    ft.Row([ft.Icon(ft.Icons.LOCATION_ON, size=14, color=WINE), teks("Kandidat lain", 11, MUT)], spacing=3),
                ],
                spacing=12,
            ),
            col=5,
            padding=18,
            spacing=12,
            height=tinggi_atas,
        )

        kartu_daftar = card(
            header_kartu(f"Kandidat Supplier ({len(found)})", catatan_tbl, icon=ft.Icons.STOREFRONT_OUTLINED),
            ft.Column(
                daftar or [ft.Container(teks("Belum ada kandidat di wilayah ini.", color=MUT), padding=16)],
                spacing=11,
            ),
            col=7,
            padding=18,
            spacing=12,
            height=tinggi_atas,
        )


        tinggi_bawah = None if hp else 392
        kartu_biaya = card(
            header_kartu(
                f"Perbandingan Biaya ({kebutuhan_txt})",
                "Total bulanan sudah termasuk estimasi ongkir",
                icon=ft.Icons.TABLE_CHART_OUTLINED,
            ),
            ft.Column(bar_biaya(baris), spacing=13),
            ft.Container(expand=True),
            box_ringkas_biaya,
            col=6,
            padding=18,
            spacing=14,
            height=tinggi_bawah,
        )

        kartu_simulasi = card(
            header_kartu(
                "Simulasi Bagaimana Jika · Es Kopi Susu",
                "Geser slider untuk cek proyeksi margin",
                kanan=tombol("Tinjau PO", lambda e: pindah(4), True, icon=ft.Icons.ARROW_FORWARD_ROUNDED),
                icon=ft.Icons.CALCULATE_OUTLINED,
            ),
            ft.Row([s_sup]),
            grid(
                ft.Column(
                    [
                        ft.Row([teks("Harga jual/cup", 12, INK, medium=True, expand=True), lbl_jual_val]),
                        s_jual,
                        ft.Row([teks("Rp16rb", 10.5, MUT), teks("Rp22rb", 10.5, MUT)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ],
                    spacing=0,
                    col={"xs": 12, "sm": 6},
                ),
                ft.Column(
                    [
                        ft.Row([teks("Takaran Robusta", 12, INK, medium=True, expand=True), lbl_gram_val]),
                        s_gram,
                        ft.Row([teks("14 g", 10.5, MUT), teks("24 g", 10.5, MUT)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ],
                    spacing=0,
                    col={"xs": 12, "sm": 6},
                ),
                spacing=10,
            ),
            ft.Container(expand=True),
            ft.Container(
                ft.Row(
                    [
                        ft.Column([teks("Proyeksi Margin", 11, MUT, medium=True), hasil_margin], spacing=0),
                        ft.Container(width=1, height=44, bgcolor=LINE),
                        ft.Column([hasil_status_m, hasil_hpp, hasil_laba], spacing=3, expand=True),
                    ],
                    spacing=14,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor="#F9F6F6",
                border=ft.Border.all(1, LINE),
                border_radius=11,
                padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            ),
            col=6,
            padding=18,
            spacing=12,
            height=tinggi_bawah,
        )

        return [bar_filter, grid(kartu_peta, kartu_daftar, spacing=14), grid(kartu_biaya, kartu_simulasi, spacing=14)]

    # Bagian jejak agen
    def jejak():
        hp = (page.width or 1200) < 800
        data = [
            (
                "Deteksi",
                ft.Icons.NOTIFICATIONS_ACTIVE_OUTLINED,
                BAD,
                "45%",
                "Margin turun",
                "Margin Es Kopi Susu 5 poin di bawah target 50%.",
                "Nota 18 Des, harga jual Rp18.000, resep 20 g Robusta",
                "Potensi rugi Rp2.700.000/bulan terdeteksi",
                "Lanjutkan cek riwayat, resep & stok",
            ),
            (
                "Cek data",
                ft.Icons.HISTORY_ROUNDED,
                BIRU,
                "20 g",
                "Takaran tetap",
                "Riwayat, resep, dan stok dicek. Penyebabnya bukan takaran barista.",
                "Riwayat nota 30 hari, kartu resep, & stok gudang",
                "Stok cocok dan takaran tetap 20 g per cup",
                "Dugaan boros disingkirkan; cek harga bahan",
            ),
            (
                "Penyebab",
                ft.Icons.TRENDING_UP_ROUNDED,
                CARAMEL,
                "+37,5%",
                "Robusta naik",
                "Harga Kopi Robusta naik dari Rp120.000 ke Rp165.000 per kg.",
                "Banding harga Robusta, Fresh Milk, Gula Aren & cup",
                "Fresh Milk & Gula Aren stabil; Robusta melonjak",
                "Cari supplier Robusta alternatif",
            ),
            (
                "Cari solusi",
                ft.Icons.SEARCH_ROUNDED,
                TEAL,
                "Roastery B",
                "Total termurah",
                "Harga efektif Rp135.000 per kg termasuk ongkir, minimal pesan 10 kg.",
                "Kandidat roastery Lampung + ongkir + MOQ",
                "Roastery B hemat Rp1.800.000/bulan vs A",
                "Siapkan draf PO-KOPI-001 untuk pemilik",
            ),
            (
                "Verifikasi",
                ft.Icons.CHECK_CIRCLE_OUTLINE,
                GOOD,
                "48,3%",
                "Sudah terbukti" if st["verif"] else "Perkiraan",
                "Margin dicek lagi dari nota berikutnya setelah PO disetujui.",
                "Status PO-KOPI-001 & nota pembelian baru",
                "Margin pulih +3,3 pp menuju target 50%",
                "Menunggu izin pemilik (tidak ada aksi otomatis)",
            ),
        ]

        chips = [ft.Container(col={"xs": 5, "md": 1}, padding=12, border_radius=12, ink=True, animate=ANIM_MED) for _ in data]
        log_rows = [
            ft.Container(padding=ft.Padding.symmetric(horizontal=14, vertical=10), border_radius=10, ink=True, animate=ANIM_FAST)
            for _ in data
        ]
        panel = ft.Container(padding=24, border_radius=16, animate=ANIM_MED)
        jalur = ft.ProgressBar(bar_height=8, border_radius=99, bgcolor="#ECE9E4")

        def isi(n):
            st["step_aktif"] = n
            for i, (chip, d) in enumerate(zip(chips, data), 1):
                aktif = i == n
                w = d[2]
                chip.bgcolor = w[0] if aktif else w[1]
                chip.border = ft.Border.all(1.5 if aktif else 1, w[0] if aktif else w[2])
                chip.shadow = CARD_SHADOW if aktif else None
                fg = "#FFFFFF" if aktif else w[0]
                chip.content = ft.Row(
                    [ft.Icon(d[1], color=fg, size=18), teks(d[0], 13, fg, bold=True)],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )

            for i, (lrow, d) in enumerate(zip(log_rows, data), 1):
                aktif = i == n
                lewat = i < n
                w = d[2]
                lrow.bgcolor = w[1] if aktif else ("#F4FBF6" if lewat else "#FCFBFA")
                lrow.border = ft.Border.all(1.2 if aktif else 1, w[0] if aktif else (GOOD[2] if lewat else LINE))
                lrow.content = ft.Row(
                    [
                        ikon_kotak(ft.Icons.CHECK_ROUNDED if lewat else d[1], GOOD[0] if lewat else w[0], "#FFFFFF", size=30),
                        ft.Column(
                            [teks(f"{i}. {d[0]} — {d[4]}", 13, INK, bold=aktif, medium=not aktif), teks(d[5], 11.5, MUT)],
                            spacing=1,
                            expand=True,
                        ),
                        badge(d[3], w),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )

            nama, ikon, w, angka, label, ket, d_in, d_temuan, d_out = data[n - 1]
            panel.bgcolor = w[1]
            panel.border = ft.Border.all(1, w[2])
            panel.content = grid(
                ft.Column(
                    [
                        ft.Row([ikon_kotak(ikon, "#FFFFFF", w[0], 46), teks(f"Langkah {n} dari 5 · {nama}", 14, w[0], bold=True)], spacing=12),
                        teks(angka, 44, w[0], bold=True),
                        teks(label, 18, INK, bold=True),
                        teks(ket, 13.5, MUT),
                    ],
                    spacing=8,
                    col={"xs": 12, "md": 5},
                ),

                ft.Column(
                    [
                        ft.Container(
                            ft.Column([teks("Data yang dicek", 11.5, MUT, bold=True), teks(d_in, 13, INK)], spacing=2),
                            bgcolor="#FFFFFF",
                            border=ft.Border.all(1, w[2]),
                            border_radius=10,
                            padding=12,
                        ),
                        ft.Container(
                            ft.Column([teks("Temuan agen", 11.5, w[0], bold=True), teks(d_temuan, 13, INK, medium=True)], spacing=2),
                            bgcolor="#FFFFFF",
                            border=ft.Border.all(1, w[2]),
                            border_radius=10,
                            padding=12,
                        ),
                        ft.Container(
                            ft.Column([teks("Langkah berikutnya", 11.5, GOOD[0], bold=True), teks(d_out, 13, GOOD[0], medium=True)], spacing=2),
                            bgcolor="#FFFFFF",
                            border=ft.Border.all(1, GOOD[2]),
                            border_radius=10,
                            padding=12,
                        ),
                    ],
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    col={"xs": 12, "md": 7},
                ),
                spacing=18,
            )
            jalur.value = n / len(data)
            jalur.color = w[0]

        def klik(n):
            st["putar"] = st.get("putar", 0) + 1
            isi(max(1, min(5, n)))
            page.update()

        async def putar(e):
            st["putar"] = nomor = st.get("putar", 0) + 1
            for n in range(1, 6):
                if st.get("putar") != nomor or st["tab"] != 3:
                    return
                isi(n)
                page.update()
                await asyncio.sleep(1.5)

        for i, chip in enumerate(chips, 1):
            chip.on_click = lambda e, n=i: klik(n)
        for i, lrow in enumerate(log_rows, 1):
            lrow.on_click = lambda e, n=i: klik(n)
        isi(st["step_aktif"])

        tinggi_jejak_bawah = None if hp else 452

        return [
            card(
                ft.ResponsiveRow(chips, columns=5, spacing=8, run_spacing=8),
                jalur,
                panel,
                ft.Row(
                    [
                        tombol("Sebelumnya", lambda e: klik(st["step_aktif"] - 1), icon=ft.Icons.ARROW_BACK_ROUNDED),
                        tombol("Putar alur", putar, True, icon=ft.Icons.PLAY_ARROW_ROUNDED),
                        tombol("Berikutnya", lambda e: klik(st["step_aktif"] + 1), icon=ft.Icons.ARROW_FORWARD_ROUNDED),
                        tombol("Tinjau PO", lambda e: pindah(4), icon=ft.Icons.VERIFIED_USER_OUTLINED),
                    ],
                    wrap=True,
                    spacing=10,
                ),
                spacing=14,
            ),
            grid(
                card(
                    header_kartu("Ringkasan 5 Langkah", "Klik baris mana saja untuk melompat ke tahapnya", icon=ft.Icons.LIST_ALT_ROUNDED),
                    ft.Column(log_rows, spacing=9),
                    col=7,
                    spacing=12,
                    height=tinggi_jejak_bawah,
                ),
                card(
                    header_kartu("Dampak Sebelum → Sesudah", icon=ft.Icons.SHIELD_OUTLINED),
                    pill_row("Keputusan akhir: pemilik", WARN),
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row([teks("Harga Robusta/kg", 12.5, MUT, expand=True), teks("Rp165rb → Rp135rb", 13.5, GOOD[0], bold=True)]),
                                ft.Divider(height=1, color=LINE),
                                ft.Row([teks("Margin Es Kopi Susu", 12.5, MUT, expand=True), teks("45% → 48,3%", 13.5, GOOD[0], bold=True)]),
                                ft.Divider(height=1, color=LINE),
                                ft.Row([teks("Estimasi hemat", 12.5, MUT, expand=True), teks("Rp1.800.000/bln", 13.5, WINE, bold=True)]),
                            ],
                            spacing=11,
                        ),
                        bgcolor="#F9F6F6",
                        border=ft.Border.all(1, LINE),
                        border_radius=12,
                        padding=14,
                    ),
                    teks("Agen hanya menyiapkan analisis & draf PO. Tidak ada pesanan dikirim tanpa persetujuan Anda.", 12.5, MUT),
                    ft.Container(expand=True),
                    tombol("Bandingkan Supplier", lambda e: buka_bahan("Kopi Robusta"), True, icon=ft.Icons.COMPARE_ARROWS_ROUNDED),
                    tombol("Buka Persetujuan PO", lambda e: pindah(4), icon=ft.Icons.VERIFIED_USER_OUTLINED),
                    col=5,
                    spacing=12,
                    height=tinggi_jejak_bawah,
                ),
            ),
        ]

    # Bagian persetujuan
    def persetujuan():
        hp = (page.width or 1200) < 800
        selesai = st["po"] != "Menunggu izin"
        status_w = WARN if not selesai else (GOOD if "Terkirim" in st["po"] else BAD)

        qty = gaya_input(
            "Jumlah Kopi Robusta (kg), min 10",
            str(st["qty"]),
            disabled=(selesai or not st["editing_qty"]),
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        kanal = ft.Dropdown(
            label="Kirim via",
            value=st.get("kanal", "Email demo"),
            on_select=lambda e: st.update(kanal=e.control.value),
            disabled=selesai,
            expand=True,
            border_radius=10,
            border_color=LINE,
            focused_border_color=WINE,
            bgcolor="#FCFBFA",
            options=[ft.DropdownOption("Email demo"), ft.DropdownOption("Telegram demo")],
        )
        lbl_subtotal = teks("", 13.5, INK)
        lbl_total = teks("", 22, WINE, bold=True)
        lbl_hemat = teks("", 12.5, GOOD[0], bold=True)
        lbl_err = teks("", 11.5, BAD[0])
        lbl_err.visible = False
        kirim = tombol("Setujui & Kirim PO", lambda e: setujui(), True, icon=ft.Icons.SEND_ROUNDED)

        def cek(e=None):
            v = (qty.value or "").strip()
            ok = v.isascii() and v.isdigit() and int(v) >= 10
            if ok:
                n_kg = int(v)
                st["qty"] = n_kg
                sub = n_kg * HARGA_ROASTERY_B
                tot = sub + ONGKIR_B
                biaya_a = n_kg * 165000
                hemat = biaya_a - tot
                lbl_subtotal.value = rp(sub)
                lbl_total.value = rp(tot)
                lbl_hemat.value = f"Hemat {rp(hemat)} dibanding Roastery A ({rp(biaya_a)})" if hemat > 0 else f"Selisih +{rp(abs(hemat))} vs Roastery A"
                lbl_hemat.color = GOOD[0] if hemat > 0 else BAD[0]
                lbl_err.value = ""
                lbl_err.visible = False
            else:
                lbl_subtotal.value = "—"
                lbl_total.value = "—"
                lbl_hemat.value = "Masukkan jumlah minimal 10 kg untuk menghitung penghematan."
                lbl_hemat.color = MUT
                lbl_err.value = "Minimum order adalah 10 kg (angka bulat)."
                lbl_err.visible = True
            kirim.disabled = selesai or not ok
            if e:
                page.update()

        def putuskan(status):
            if st["po"] != "Menunggu izin":
                return
            st["po"] = status
            st["editing_qty"] = False
            st["log"].insert(
                0,
                [
                    datetime.now().strftime("23 Des %H:%M"),
                    f"PO-KOPI-001 · {st['qty']} kg Robusta",
                    kanal.value,
                    f"Total {rp(st['qty'] * HARGA_ROASTERY_B + ONGKIR_B)}",
                    "Terkirim" if "Terkirim" in status else "Ditolak",
                ],
            )
            st["log_page"] = 0
            render()

        def setujui():
            def ya(e):
                page.pop_dialog()
                putuskan("Terkirim (simulasi)")
                toast("PO terkirim (simulasi)", GOOD)

            page.show_dialog(
                ft.AlertDialog(
                    modal=True,
                    title=ft.Text("Kirim PO-KOPI-001?"),
                    content=ft.Text(f"{st['qty']} kg ke Roastery B via {kanal.value}, total {lbl_total.value}."),
                    actions=[
                        ft.TextButton("Batal", on_click=lambda e: page.pop_dialog()),
                        tombol("Ya, kirim", ya, True),
                    ],
                )
            )

        def ulang(e):
            st.update(po="Menunggu izin", verif=False)
            render()

        def toggle_ubah(e):
            st["editing_qty"] = not st["editing_qty"]
            render()

        def verif(e):
            st["verif"] = True
            st["log"].insert(
                0,
                [
                    datetime.now().strftime("23 Des %H:%M"),
                    "Verifikasi nota Robusta baru",
                    "Sistem",
                    "Margin pulih 45% → 48,3% (+3,3 pp)",
                    "Terkirim",
                ],
            )
            st["log_page"] = 0
            toast("Verifikasi selesai — margin pulih ke 48,3%", GOOD)
            render()

        qty.on_change = cek
        cek()

        meta_po = grid(
            ft.Container(
                ft.Column([teks("Nomor Dokumen", 11, MUT), teks("PO-KOPI-001", 13, INK, bold=True)], spacing=2),
                col={"xs": 6, "sm": 4},
                bgcolor="#F9F6F5",
                border_radius=9,
                padding=10,
            ),
            ft.Container(
                ft.Column([teks("Tanggal Draf", 11, MUT), teks("23 Des 2026", 13, INK, bold=True)], spacing=2),
                col={"xs": 6, "sm": 4},
                bgcolor="#F9F6F5",
                border_radius=9,
                padding=10,
            ),
            ft.Container(
                ft.Column([teks("Estimasi Tiba", 11, MUT), teks("1–2 hari kerja", 13, INK, bold=True)], spacing=2),
                col={"xs": 12, "sm": 4},
                bgcolor="#F9F6F5",
                border_radius=9,
                padding=10,
            ),
            spacing=10,
        )

        terkirim = "Terkirim" in st["po"]
        ditolak = st["po"] == "Ditolak"
        tahap_po = [
            ("Draf PO disiapkan sistem", True, GOOD),
            ("Persetujuan pemilik kedai", terkirim, BAD if ditolak else (GOOD if terkirim else WARN)),
            ("Pengiriman ke Roastery B", terkirim, GOOD if terkirim else INFO),
            ("Verifikasi nota berikutnya", st["verif"], GOOD if st["verif"] else INFO),
        ]
        baris_tahap = [
            ft.Row(
                [
                    ikon_kotak(
                        ft.Icons.CHECK_CIRCLE_OUTLINE if beres else ft.Icons.PENDING_ACTIONS_OUTLINED,
                        w[0] if (beres or w == BAD or w == WARN) else MUT,
                        w[1] if (beres or w == BAD or w == WARN) else "#F4F1F0",
                        size=26,
                    ),
                    teks(lbl, 12.5, INK if beres else MUT, bold=beres, expand=True),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
            for lbl, beres, w in tahap_po
        ]

        semua_log = st["log"] + DUMMY_LOG_20
        fl = st["log_filter"]
        log_filter_data = [
            r for r in semua_log
            if fl == "Semua" or (fl == "Menunggu" and "Menunggu" in r[4]) or r[4] == fl
        ]
        PER_LOG = 7
        max_lp = max(0, (len(log_filter_data) - 1) // PER_LOG)
        st["log_page"] = min(st["log_page"], max_lp)
        potong_log = log_filter_data[st["log_page"] * PER_LOG : (st["log_page"] + 1) * PER_LOG]

        def set_l_filter(val):
            st["log_filter"] = val
            st["log_page"] = 0
            render()

        def l_page(delta):
            st["log_page"] = max(0, min(max_lp, st["log_page"] + delta))
            render()

        def warna_log(st_txt):
            if "Terkirim" in st_txt:
                return GOOD
            if "Ditolak" in st_txt:
                return BAD
            if "Menunggu" in st_txt:
                return WARN
            return INFO

        header_log = ft.Container(
            ft.Row(
                [
                    ft.Container(teks("Waktu", 12, WINE, bold=True), width=116),
                    ft.Container(teks("Dokumen / Aktivitas", 12, WINE, bold=True), expand=3),
                    ft.Container(teks("Kanal / Sumber", 12, WINE, bold=True), width=124),
                    ft.Container(teks("Keterangan", 12, WINE, bold=True), expand=2),
                    ft.Container(teks("Status", 12, WINE, bold=True, text_align=ft.TextAlign.CENTER), width=124),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=SOFT,
            border_radius=ft.BorderRadius.only(top_left=10, top_right=10),
            padding=ft.Padding.symmetric(horizontal=16, vertical=11),
        )

        baris_log = []
        for idx, r in enumerate(potong_log):
            baris_log.append(
                ft.Container(
                    ft.Row(
                        [
                            ft.Container(teks(r[0], 12, MUT), width=116),
                            ft.Container(teks(r[1], 13, INK, bold=True), expand=3),
                            ft.Container(teks(r[2], 12.5, INK), width=124),
                            ft.Container(teks(r[3], 12.5, MUT), expand=2),
                            ft.Container(
                                ft.Row([badge(r[4], warna_log(r[4]))], alignment=ft.MainAxisAlignment.CENTER),
                                width=124,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    bgcolor="#FFFFFF" if idx % 2 == 0 else "#FCFBFA",
                    border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
                    padding=ft.Padding.symmetric(horizontal=16, vertical=11),
                )
            )

        tabel_log_full = ft.Container(
            ft.Column([header_log, *baris_log], spacing=0),
            border=ft.Border.all(1, LINE),
            border_radius=11,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

        tinggi_po = None if hp else 456

        return [
            grid(
                card(
                    header_kartu(
                        "Purchase Order PO-KOPI-001",
                        "Kepada: Roastery B (akun demo) · Bahan: Kopi Robusta Lampung",
                        kanan=badge(st["po"], status_w),
                        icon=ft.Icons.DESCRIPTION_OUTLINED,
                    ),
                    meta_po,

                    grid(
                        ft.Container(
                            ft.Column([qty, lbl_err], spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                            col={"xs": 12, "sm": 6},
                        ),
                        ft.Container(
                            ft.Row([kanal]),
                            col={"xs": 12, "sm": 6},
                        ),
                        spacing=12,
                    ),
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row([teks("Subtotal Kopi Robusta (Rp132.000/kg)", 13, MUT, expand=True), lbl_subtotal]),
                                ft.Row([teks("Ongkir pengiriman", 13, MUT, expand=True), teks(rp(ONGKIR_B), 13.5, INK)]),
                                ft.Divider(height=1, color=LINE),
                                ft.Row([teks("Total PO", 14.5, INK, bold=True, expand=True), lbl_total], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                                ft.Row(
                                    [ft.Icon(ft.Icons.TRENDING_UP_ROUNDED, size=15, color=GOOD[0]), ft.Container(lbl_hemat, expand=True)],
                                    spacing=6,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                            ],
                            spacing=7,
                        ),
                        bgcolor="#F9F6F6",
                        border=ft.Border.all(1, LINE),
                        border_radius=12,
                        padding=14,
                    ),
                    ft.Container(expand=True),

                    ft.Row(
                        [
                            ft.Row(
                                [
                                    kirim,
                                    tombol(
                                        "Selesai ubah" if st["editing_qty"] else "Ubah jumlah",
                                        toggle_ubah,
                                        disabled=selesai,
                                        icon=ft.Icons.CHECK_ROUNDED if st["editing_qty"] else ft.Icons.EDIT_OUTLINED,
                                    ),
                                    *([tombol("Buat PO ulang", ulang, icon=ft.Icons.REFRESH_ROUNDED)] if selesai else []),
                                ],
                                spacing=10,
                                wrap=True,
                            ),
                            tombol("Tolak PO", lambda e: putuskan("Ditolak"), danger=True, disabled=selesai, icon=ft.Icons.CLOSE_ROUNDED),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        wrap=True,
                        spacing=10,
                    ),
                    col=8,
                    spacing=12,
                    height=tinggi_po,
                ),
                card(
                    header_kartu("Verifikasi Pascaaksi", "Alur kontrol sebelum & sesudah PO", icon=ft.Icons.CHECK_CIRCLE_OUTLINE),
                    ft.Column(baris_tahap, spacing=11),
                    ft.Divider(height=1, color=LINE),
                    ft.Container(
                        ft.Column(
                            [
                                pill_row("Selesai diverifikasi" if st["verif"] else "Menunggu nota berikutnya", GOOD if st["verif"] else WARN),
                                teks(
                                    "Nota contoh masuk: Kopi Robusta Rp135.000/kg. Margin Es Kopi Susu pulih ke 48,3% (+3,3 pp), tersisa 1,7 pp menuju target 50%."
                                    if st["verif"]
                                    else "Setelah PO terkirim, simulasikan nota berikutnya untuk mengecek dampak ke margin.",
                                    12.5,
                                    INK if st["verif"] else MUT,
                                ),
                            ],
                            spacing=8,
                        ),
                        bgcolor="#F9F6F6",
                        border=ft.Border.all(1, LINE),
                        border_radius=12,
                        padding=14,
                    ),
                    ft.Container(expand=True),
                    tombol(
                        "Simulasikan nota berikutnya",
                        verif,
                        utama=(terkirim and not st["verif"]),
                        disabled=(st["verif"] or not terkirim),
                        icon=ft.Icons.PLAY_ARROW_ROUNDED,
                    ),
                    col=4,
                    spacing=12,
                    height=tinggi_po,
                ),
            ),
            card(
                header_kartu(
                    f"Audit Log ({len(semua_log)} catatan)",
                    "Riwayat lengkap PO, keputusan pemilik & aktivitas otomatis agen",
                    icon=ft.Icons.HISTORY_ROUNDED,
                ),
                ft.Row(
                    [chip_filter(lbl, fl == lbl, lambda e, v=lbl: set_l_filter(v)) for lbl in ["Semua", "Terkirim", "Menunggu", "Ditolak", "Sistem"]],
                    spacing=8,
                    wrap=True,
                ),
                ft.Row([ft.Container(tabel_log_full, width=820)], scroll=ft.ScrollMode.AUTO) if hp else tabel_log_full,
                footer_paging(st["log_page"], len(log_filter_data), PER_LOG, lambda e: l_page(-1), lambda e: l_page(1), "catatan"),
                spacing=12,
            ),
        ]

    halaman = [ringkasan, nota, supplier, jejak, persetujuan]

    # Bagian kerangka responsif
    HEADER_H = 76

    def hitung_alert():
        alerts = []
        if not st["verif"]:
            alerts.append((
                "Harga Robusta +37,5%",
                "Margin Es Kopi Susu turun ke 45% (target 50%).",
                BAD,
                ft.Icons.TRENDING_UP_ROUNDED,
                lambda: pindah(0),
            ))
        if st["po"] == "Menunggu izin":
            alerts.append((
                "1 PO menunggu persetujuan",
                "PO-KOPI-001 ke Roastery B belum dikirim.",
                WARN,
                ft.Icons.PENDING_ACTIONS_OUTLINED,
                lambda: pindah(4),
            ))
        alerts.append((
            "2 supplier Arabika belum lengkap",
            "Perlu diminta penawaran harga terbaru.",
            BIRU,
            ft.Icons.STOREFRONT_OUTLINED,
            lambda: buka_bahan("Arabika"),
        ))
        return alerts

    def buka_notifikasi(e):
        alerts = hitung_alert()

        def lompat(fn):
            page.pop_dialog()
            fn()

        baris = [
            ft.Container(
                ft.Row(
                    [
                        ikon_kotak(ic, w[0], w[1], size=34),
                        ft.Column([teks(jdl, 13, INK, bold=True), teks(ket, 11.5, MUT)], spacing=2, expand=True),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=18, color=MUT),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor="#FCFBFA",
                border=ft.Border.all(1, LINE),
                border_radius=10,
                padding=12,
                ink=True,
                on_click=lambda ev, f=fn: lompat(f),
            )
            for jdl, ket, w, ic, fn in alerts
        ]

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Row(
                    [ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE_OUTLINED, size=20, color=WINE), teks(f"Perlu Perhatian ({len(alerts)})", 16, INK, bold=True)],
                    spacing=8,
                ),
                content=ft.Container(ft.Column(baris, spacing=8, tight=True), width=380),
                actions=[ft.TextButton("Tutup", on_click=lambda ev: page.pop_dialog())],
            )
        )

    def item_nav(idx, label, ic, sic, pill_txt=None, pill_w=None):
        aktif = st["tab"] == idx
        indikator_kiri = ft.Container(
            width=3.5,
            height=20,
            bgcolor=WINE if aktif else "transparent",
            border_radius=99,
            animate=ANIM_FAST,
        )
        ikon_ctl = ft.Icon(sic if aktif else ic, size=19, color=WINE if aktif else MUT)
        lbl_ctl = teks(label, 13.5, WINE if aktif else INK, bold=aktif, medium=not aktif, expand=True)

        isi = [indikator_kiri, ikon_ctl, lbl_ctl]
        if pill_txt:
            pw = pill_w or INFO
            isi.append(
                ft.Container(
                    teks(pill_txt, 10.5, pw[0], bold=True),
                    bgcolor=pw[1],
                    border=ft.Border.all(1, pw[2]),
                    border_radius=99,
                    padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                )
            )

        ct = ft.Container(
            ft.Row(isi, spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=SOFT if aktif else "transparent",
            border=ft.Border.all(1, "#E8D3D9" if aktif else "transparent"),
            border_radius=10,
            padding=ft.Padding.only(left=6, right=10, top=10, bottom=10),
            ink=True,
            animate=ANIM_FAST,
            on_click=lambda e, i=idx: pindah(i),
        )
        if not aktif:
            def _hover_nav(e, c=ct, ic_c=ikon_ctl, l_c=lbl_ctl):
                on = str(e.data).lower() == "true"
                c.bgcolor = "#F8F4F3" if on else "transparent"
                ic_c.color = WINE if on else MUT
                l_c.color = WINE if on else INK
                try:
                    c.update()
                except Exception:
                    pass

            ct.on_hover = _hover_nav
        return ct

    def bangun_sidebar():

        head = ft.Container(
            ft.Row(
                [
                    ft.Container(
                        ft.Icon(ft.Icons.LOCAL_CAFE_ROUNDED, color="#FFFFFF", size=20),
                        bgcolor=WINE,
                        width=40,
                        height=40,
                        border_radius=11,
                        alignment=ft.Alignment.CENTER,
                        shadow=HERO_SHADOW,
                    ),
                    ft.Column(
                        [teks(JUDUL_APP, 15, INK, bold=True), teks(SUBJUDUL_APP, 11, MUT)],
                        spacing=1,
                        expand=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=11,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            height=HEADER_H,
            padding=ft.Padding.symmetric(horizontal=18),
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        )

        pills = {
            1: (str(len(st["nota_list"]) + len(DUMMY_NOTA_20)), TEAL),
            2: ("5", INFO),
            4: ("1", WARN) if st["po"] == "Menunggu izin" else (("✓", GOOD) if "Terkirim" in st["po"] else ("!", BAD)),
        }
        items_menu = [item_nav(i, lbl, ic, sic, *pills.get(i, (None, None))) for i, (lbl, ic, sic, _) in enumerate(menu)]

        m_txt = "48,3%" if st["verif"] else "45%"
        m_w = GOOD if st["verif"] else BAD
        kartu_status = ft.Container(
            ft.Column(
                [
                    ft.Row(
                        [
                            teks("Es Kopi Susu", 12, INK, bold=True, expand=True),
                            ft.Container(
                                teks(m_txt, 11, m_w[0], bold=True),
                                bgcolor=m_w[1],
                                border=ft.Border.all(1, m_w[2]),
                                border_radius=99,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    teks(
                        "Margin pulih (+3,3 pp) dari target 50%."
                        if st["verif"]
                        else "Turun 5 pp dari target 50%. Cek simulasi supplier.",
                        11,
                        MUT,
                    ),
                    ft.Container(
                        ft.Row(
                            [teks("Buka simulasi", 11.5, WINE, bold=True, expand=True), ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=14, color=WINE)],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.Padding.only(top=2),
                        ink=True,
                        on_click=lambda e: buka_bahan("Kopi Robusta"),
                    ),
                ],
                spacing=6,
            ),
            bgcolor="#F9F6F5",
            border=ft.Border.all(1, LINE),
            border_radius=12,
            padding=13,
        )

        profil = ft.Container(
            ft.Row(
                [
                    ft.Container(
                        ft.Icon(ft.Icons.PERSON_OUTLINE_ROUNDED, size=18, color=WINE),
                        width=34,
                        height=34,
                        bgcolor=SOFT,
                        border_radius=99,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Column([teks("Pemilik Kedai", 12.5, INK, bold=True), teks("Mode Demo · Lokal", 10.5, MUT)], spacing=0, expand=True),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            border=ft.Border.only(top=ft.BorderSide(1, LINE)),
        )

        return ft.Container(
            ft.Column(
                [
                    head,
                    ft.Container(
                        ft.Column(
                            [
                                ft.Container(teks("MENU UTAMA", 10.5, MUT, bold=True), padding=ft.Padding.only(left=12, bottom=6, top=6)),
                                *items_menu,
                            ],
                            spacing=4,
                        ),
                        padding=ft.Padding.symmetric(horizontal=12, vertical=12),
                    ),
                    ft.Container(expand=True),
                    ft.Container(kartu_status, padding=ft.Padding.symmetric(horizontal=14, vertical=12)),
                    profil,
                ],
                spacing=0,
                expand=True,
            ),
            width=252,
            bgcolor=CARD_BG,
            border=ft.Border.only(right=ft.BorderSide(1, LINE)),
        )

    def render(e=None):
        hp = (page.width or 1200) < 800
        if e is not None and e.name == "resize" and st["last_hp"] == hp:
            return
        st["last_hp"] = hp

        judul_hal, _, _, sub_hal = menu[st["tab"]]
        isi_konten = ft.Column(
            [
                ft.Container(
                    ft.Column(halaman[st["tab"]](), spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    padding=16 if hp else 26,
                )
            ],
            key=f"tab-{st['tab']}-{hp}",
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        area_konten = ft.AnimatedSwitcher(
            content=ft.Container(isi_konten, key=f"wrap-{st['tab']}-{hp}", padding=0, expand=True),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=220,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
            expand=True,
        )

        jml_alert = len(hitung_alert())
        tombol_notif = ft.Container(
            ft.Stack(
                [
                    ft.IconButton(
                        icon=ft.Icons.NOTIFICATIONS_OUTLINED,
                        icon_color=INK,
                        icon_size=21,
                        tooltip=f"{jml_alert} notifikasi perlu perhatian",
                        on_click=buka_notifikasi,
                    ),
                    ft.Container(
                        width=8,
                        height=8,
                        bgcolor="#E11D48",
                        border=ft.Border.all(1.5, "#FFFFFF"),
                        border_radius=99,
                        right=9,
                        top=9,
                    )
                    if jml_alert > 0
                    else ft.Container(width=0, height=0),
                ]
            ),
            width=40,
            height=40,
        )

        kanan_atas = []
        if not hp:
            kanan_atas.append(
                ft.Row(
                    [ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, size=14, color=MUT), teks("Des 2026", 12.5, MUT, medium=True)],
                    spacing=5,
                    tight=True,
                )
            )
            kanan_atas.append(ft.Container(width=1, height=20, bgcolor=LINE))
        kanan_atas.append(tombol_notif)
        if st["tab"] != 1:
            kanan_atas.append(tombol("Input Nota", lambda e: pindah(1), True, icon=ft.Icons.ADD_ROUNDED))
        else:
            kanan_atas.append(tombol("Tinjau PO", lambda e: pindah(4), icon=ft.Icons.VERIFIED_USER_OUTLINED))

        kiri_atas = ft.Row(
            ([
                ft.Container(
                    ft.Icon(ft.Icons.LOCAL_CAFE_ROUNDED, color="#FFFFFF", size=17),
                    bgcolor=WINE,
                    width=34,
                    height=34,
                    border_radius=9,
                    alignment=ft.Alignment.CENTER,
                )
            ] if hp else [])
            + [
                ft.Column(
                    [teks(judul_hal, 19 if hp else 20, bold=True), *([] if hp else [teks(sub_hal, 12, MUT)])],
                    spacing=2,
                    alignment=ft.MainAxisAlignment.CENTER,
                )
            ],
            spacing=10,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        atas = ft.Container(
            ft.Row([kiri_atas, *kanan_atas], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            height=HEADER_H,
            bgcolor=CARD_BG,
            padding=ft.Padding.symmetric(horizontal=16 if hp else 28),
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        )

        badan = ft.Column([atas, area_konten], expand=True, spacing=0)

        page.navigation_bar = (
            ft.NavigationBar(
                selected_index=st["tab"],
                on_change=lambda e: pindah(e.control.selected_index),
                bgcolor=CARD_BG,
                indicator_color=SOFT,
                destinations=[
                    ft.NavigationBarDestination(icon=ic, selected_icon=sic, label=lbl)
                    for lbl, ic, sic, _ in menu
                ],
            )
            if hp
            else None
        )

        page.controls = [badan if hp else ft.Row([bangun_sidebar(), badan], expand=True, spacing=0)]
        page.update()

    page.on_resize = render
    render()


if __name__ == "__main__":
    port = os.getenv("PORT")
    if port:
        ft.run(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=int(port))
    else:
        ft.run(main)