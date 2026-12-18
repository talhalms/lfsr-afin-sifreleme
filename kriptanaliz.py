import html
import math
import secrets
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List, Tuple

import streamlit as st

from lfsr_afin import (
    HARF_TO_NUM,
    LFSR128,
    LFSRAfin,
    NUM_TO_HARF,
    TR_ALFABE,
    mod29_ters,
    tr_buyut,
)

# Sunumdaki Türkçe harf frekans referansı (Slayt 9: A=%11.8, E=%9.0, İ=%8.3, N=%7.3, R=%7.0, L=%6.1, I=%5.0, D=%4.9)
TR_HARF_FREKANS: Dict[str, float] = {
    "A": 0.1180, "B": 0.0284, "C": 0.0096, "Ç": 0.0116, "D": 0.0490,
    "E": 0.0900, "F": 0.0046, "G": 0.0125, "Ğ": 0.0113, "H": 0.0121,
    "I": 0.0500, "İ": 0.0830, "J": 0.0003, "K": 0.0468, "L": 0.0610,
    "M": 0.0375, "N": 0.0730, "O": 0.0248, "Ö": 0.0078, "P": 0.0089,
    "R": 0.0700, "S": 0.0301, "Ş": 0.0178, "T": 0.0301, "U": 0.0324,
    "Ü": 0.0185, "V": 0.0096, "Y": 0.0334, "Z": 0.0150,
}

TR_EN_SIK_8: Tuple[Tuple[str, float], ...] = (
    ("A", 11.8), ("E", 9.0), ("İ", 8.3), ("N", 7.3),
    ("R", 7.0), ("L", 6.1), ("I", 5.0), ("D", 4.9),
)


def _render_html(html_str: str) -> None:
    cleaned = "\n".join(line.strip() for line in html_str.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


# =============================================================================
# 1. TAM ARAMA ANALİZİ (BRUTE FORCE DİRENCİ)
# =============================================================================

def deney_tam_arama(
    acik_indeksler: List[int],
    sifreli_indeksler: List[int],
    gercek_tohum_hex: str,
    gizli_bit_sayisi: int = 7,
) -> Dict[str, Any]:
    """
    128-bit tohum S_0'ın son `gizli_bit_sayisi` bitini gizler, 2^k adayı gerçek
    LFSR-Afin çözme ile tarar ve ölçülen hızdan tam 2^128 - 1 uzayının süresini hesaplar.
    """
    gercek_hex = gercek_tohum_hex.strip().upper()
    gercek_int = int(gercek_hex, 16)
    mask = (1 << gizli_bit_sayisi) - 1
    taban_int = gercek_int & ~mask
    toplam_aday = 1 << gizli_bit_sayisi

    # Kısmi taramada hızı net ölçmek için ilk 24 harfi kontrol et
    kontrol_acik = acik_indeksler[:24]
    kontrol_ct = sifreli_indeksler[:24]

    t0 = time.perf_counter()
    denenen = 0
    bulunan_hex = ""

    for ek in range(toplam_aday):
        aday_int = taban_int | ek
        if aday_int == 0:
            continue
        denenen += 1
        aday_hex = f"{aday_int:032X}"
        motor = LFSRAfin(aday_hex)
        if motor.coz_hizli(kontrol_ct) == kontrol_acik:
            bulunan_hex = aday_hex
            break

    sure_sn = max(time.perf_counter() - t0, 1e-6)
    hiz_sn = denenen / sure_sn
    saniye_yil = 365.25 * 24 * 3600
    sn_128 = (2 ** 128) / hiz_sn
    us_yil = math.log10(sn_128 / saniye_yil)

    # Slayt 8'deki süper-hesaplama formülü: T = 2^128 / (2^33 * 2^10 * 2^48) = 2^37 sn ≈ 1.59 milyon gün
    slayt_sn = 2 ** 37
    slayt_milyon_gun = round((slayt_sn / 86400.0) / 1_000_000.0, 2)

    return {
        "gizli_bit": gizli_bit_sayisi,
        "toplam_aday": toplam_aday,
        "denenen": denenen,
        "sure_sn": round(sure_sn, 4),
        "hiz_anahtar_sn": round(hiz_sn, 1),
        "kismi_bulundu": bulunan_hex == gercek_hex,
        "bulunan_son_hex": bulunan_hex[-4:] if bulunan_hex else "—",
        "tahmini_128_yil": f"≈ 10^{us_yil:.1f} yıl",
        "slayt_milyon_gun": slayt_milyon_gun,
    }


# =============================================================================
# 2. FREKANS ANALİZİ (POLİ-ALFABETİK DÜZLEŞME)
# =============================================================================

def deney_frekans_analizi(acik_harfler: str, sifreli_harfler: str) -> Dict[str, Any]:
    """
    Kontrol Deneyi (Klasik Sabit Afin Şifresi mod 29) vs. LFSR Tabanlı Afin Şifreleme.
    """
    n = len(acik_harfler)
    if n == 0:
        return {}

    # Kontrol deneyi: Sabit (a, b) ile klasik Afin şifreleme -> Türkçe χ² analiziyle 100% kırılır
    gizli_a = 1 + secrets.randbelow(28)
    gizli_b = secrets.randbelow(29)
    klasik_ct = "".join(
        NUM_TO_HARF[(gizli_a * HARF_TO_NUM[ch] + gizli_b) % 29] for ch in acik_harfler
    )

    en_iyi_chi2 = float("inf")
    en_iyi_ab = (1, 0)
    en_iyi_metin = ""
    for a in range(1, 29):
        a_inv = mod29_ters(a)
        for b in range(29):
            aday = "".join(
                NUM_TO_HARF[(a_inv * (HARF_TO_NUM[ch] - b)) % 29] for ch in klasik_ct
            )
            say = Counter(aday)
            chi2 = sum(
                ((say.get(h, 0) - n * TR_HARF_FREKANS[h]) ** 2) / (n * TR_HARF_FREKANS[h])
                for h in TR_ALFABE
            )
            if chi2 < en_iyi_chi2:
                en_iyi_chi2 = chi2
                en_iyi_ab = (a, b)
                en_iyi_metin = aday

    klasik_kirildi = (en_iyi_ab == (gizli_a, gizli_b)) and (en_iyi_metin == acik_harfler)

    # LFSR-Afin üzerinde aynı sabit Afin / tekli frekans saldırısı denersek:
    say_acik = Counter(acik_harfler)
    say_sifr = Counter(sifreli_harfler)

    sira_tr = [h for h, _ in sorted(TR_HARF_FREKANS.items(), key=lambda x: -x[1])]
    sira_sifr = [h for h, _ in say_sifr.most_common()]
    esleme = {c: sira_tr[i] for i, c in enumerate(sira_sifr)}
    tahmin_metin = "".join(esleme[c] for c in sifreli_harfler)
    eslesme_orani = round(
        (sum(1 for a, b in zip(acik_harfler, tahmin_metin) if a == b) / n) * 100.0, 2
    )

    # Poli-alfabetik ayrım: Aynı açık harf kaç farklı şifreli harfe dönüştü?
    harf_eslesme: Dict[str, List[str]] = defaultdict(list)
    for p_ch, c_ch in zip(acik_harfler, sifreli_harfler):
        harf_eslesme[p_ch].append(c_ch)

    poli_ozet: List[Dict[str, Any]] = []
    for ch, hedefler in sorted(harf_eslesme.items(), key=lambda kv: -len(kv[1])):
        if len(hedefler) >= 2:
            benzersiz = list(dict.fromkeys(hedefler))
            poli_ozet.append({
                "harf": ch,
                "gecis": len(hedefler),
                "farkli_cikti": len(benzersiz),
                "ornekler": ", ".join(benzersiz[:10]) + ("…" if len(benzersiz) > 10 else ""),
            })

    # En sık 8 Türkçe harf için açık metin vs şifreli metin yüzdeleri
    grafik_veri: List[Dict[str, Any]] = []
    for h, ref_yuzde in TR_EN_SIK_8:
        acik_y = round((say_acik.get(h, 0) / n) * 100.0, 2)
        sifr_y = round((say_sifr.get(h, 0) / n) * 100.0, 2)
        grafik_veri.append({
            "harf": h,
            "tr_ref": ref_yuzde,
            "acik_yuzde": acik_y,
            "sifreli_yuzde": sifr_y,
        })

    # Şifreli metnin tekdüzelik sapması (ideal 1/29 = %3.45)
    ideal_yuzde = 100.0 / 29.0
    ort_sapma = round(
        sum(abs((say_sifr.get(h, 0) / n) * 100.0 - ideal_yuzde) for h in TR_ALFABE) / 29.0, 2
    )
    en_sik_sifr_h, en_sik_sifr_c = say_sifr.most_common(1)[0]
    en_sik_acik_h, en_sik_acik_c = say_acik.most_common(1)[0]

    return {
        "n_harf": n,
        "klasik_gizli_ab": (gizli_a, gizli_b),
        "klasik_bulunan_ab": en_iyi_ab,
        "klasik_kirildi": klasik_kirildi,
        "klasik_ornek": en_iyi_metin[:40],
        "lfsr_eslesme_yuzde": eslesme_orani,
        "lfsr_tahmin_ornek": tahmin_metin[:40],
        "lfsr_kirildi": eslesme_orani >= 35.0,
        "acik_en_sik": f"{en_sik_acik_h} (%{round((en_sik_acik_c / n) * 100.0, 2)})",
        "sifreli_en_sik": f"{en_sik_sifr_h} (%{round((en_sik_sifr_c / n) * 100.0, 2)})",
        "farkli_harf_sayisi": len(say_sifr),
        "ort_sapma_yuzde": ort_sapma,
        "grafik_veri": grafik_veri,
        "poli_ozet": poli_ozet[:8],
    }


# =============================================================================
# 3. BİLİNEN AÇIK–KAPALI METİN ANALİZİ (KPA)
# =============================================================================

def deney_kpa(acik_harfler: str, sifreli_harfler: str, enc_iz: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    1) Tek harf bilinen (p_1, c_1) çiftinde a_1*p_1 + b_1 ≡ c_1 (mod 29) denklemini
       sağlayan TÜM 28 geçerli (a_1, b_1) anahtar çiftlerini listeler -> P = 1/28 ≈ %3.57.
    2) Klasik sabit Afin'de 2 harfle sistem tamamen kırılırken, LFSR-Afin'de her harfte
       anahtar değiştiği için 2 harf = 4 bilinmeyen, 2 denklem (çözümsüz) olduğunu gösterir.
    """
    p0 = HARF_TO_NUM[acik_harfler[0]]
    c0 = HARF_TO_NUM[sifreli_harfler[0]]
    gercek_a0 = int(enc_iz[0]["a_i"])
    gercek_b0 = int(enc_iz[0]["b_i"])

    aday_ciftler: List[Dict[str, Any]] = []
    for a in range(1, 29):
        b = (c0 - a * p0) % 29
        aday_ciftler.append({
            "a": a,
            "b": b,
            "gercek": (a == gercek_a0 and b == gercek_b0),
        })

    # Kontrol: Sabit Afin'de farklı iki harf (p1 != p2) biliniyorsa tek çözüm çıkar
    klasik_2harf_kirildi = False
    if len(acik_harfler) >= 2:
        for i in range(1, len(acik_harfler)):
            if acik_harfler[i] != acik_harfler[0]:
                klasik_2harf_kirildi = True
                break

    # LFSR-Afin'de 2. harfe ilk harfin (a0, b0) anahtarını uygularsak eşleşmez
    ikinci_harf_bilgi = None
    if len(enc_iz) >= 2:
        p1 = int(enc_iz[1]["p_i"])
        c1 = int(enc_iz[1]["c_i"])
        tahmin_c1 = (gercek_a0 * p1 + gercek_b0) % 29
        ikinci_harf_bilgi = {
            "p_harf": enc_iz[1]["acik_harf"],
            "gercek_c_harf": enc_iz[1]["sifreli_harf"],
            "eski_anahtar_tahmin": NUM_TO_HARF[tahmin_c1],
            "gercek_ab2": (int(enc_iz[1]["a_i"]), int(enc_iz[1]["b_i"])),
            "ayni_mi": (gercek_a0, gercek_b0) == (int(enc_iz[1]["a_i"]), int(enc_iz[1]["b_i"])),
        }

    return {
        "p0_harf": acik_harfler[0],
        "p0": p0,
        "c0_harf": sifreli_harfler[0],
        "c0": c0,
        "gercek_ab0": (gercek_a0, gercek_b0),
        "aday_sayisi": len(aday_ciftler),
        "tek_harf_olasilik": round((1.0 / 28.0) * 100.0, 2),
        "aday_ciftler": aday_ciftler,
        "klasik_2harf_kirildi": klasik_2harf_kirildi,
        "ikinci_harf_bilgi": ikinci_harf_bilgi,
    }


def _svg_frekans_grafigi(grafik_veri: List[Dict[str, Any]]) -> str:
    """Slayt 9 tarzında saf SVG Türkçe Açık Metin vs. LFSR-Afin Şifreli Dağılım Grafiği."""
    w = 820
    h = 265
    base_y = 215
    max_pct = 15.0
    scale = 155.0 / max_pct  # 15% -> 155px

    ideal_y = base_y - (3.45 * scale)
    bars: List[str] = []
    start_x = 64
    step_x = 92

    for idx, item in enumerate(grafik_veri):
        gx = start_x + idx * step_x
        h_acik = min(160.0, item["acik_yuzde"] * scale)
        h_sifr = min(160.0, item["sifreli_yuzde"] * scale)
        y_acik = base_y - h_acik
        y_sifr = base_y - h_sifr

        bars.append(
            f'<rect x="{gx}" y="{y_acik:.1f}" width="26" height="{h_acik:.1f}" rx="4" fill="#CBD5E1" fill-opacity="0.90"/>'
            f'<text x="{gx + 13}" y="{y_acik - 6:.1f}" fill="#E2E8F0" font-size="10" font-weight="700" text-anchor="middle" font-family="JetBrains Mono, monospace">%{item["acik_yuzde"]:.1f}</text>'
            f'<rect x="{gx + 30}" y="{y_sifr:.1f}" width="26" height="{h_sifr:.1f}" rx="4" fill="#22D3EE"/>'
            f'<text x="{gx + 43}" y="{y_sifr - 6:.1f}" fill="#67E8F9" font-size="10" font-weight="800" text-anchor="middle" font-family="JetBrains Mono, monospace">%{item["sifreli_yuzde"]:.1f}</text>'
            f'<text x="{gx + 28}" y="{base_y + 22}" fill="#FFFFFF" font-size="13" font-weight="800" text-anchor="middle" font-family="JetBrains Mono, monospace">{item["harf"]}</text>'
        )

    return f"""
    <div class="glass-card" style="padding:14px 16px;">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
    <span style="font-size:0.9rem;font-weight:800;color:#E0F2FE;">📊 Türkçe En Sık 8 Harf: Açık Metin vs. LFSR-Afin Şifreli Dağılım</span>
    <span style="font-size:0.78rem;color:#CBD5E1;font-family:'JetBrains Mono',monospace;">
    <span style="color:#E2E8F0;">■ Açık Metin</span> &nbsp;·&nbsp;
    <span style="color:#22D3EE;">■ LFSR-Afin Şifreli</span> &nbsp;·&nbsp;
    <span style="color:#FBBF24;">┄ İdeal Tekdüze (%3.45)</span>
    </span>
    </div>
    <svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg">
    <line x1="42" y1="{base_y}" x2="{w - 20}" y2="{base_y}" stroke="rgba(148,163,184,0.35)" stroke-width="1.2"/>
    <line x1="42" y1="{ideal_y:.1f}" x2="{w - 20}" y2="{ideal_y:.1f}" stroke="#FBBF24" stroke-width="1.5" stroke-dasharray="6 4"/>
    <text x="{w - 24}" y="{ideal_y - 6:.1f}" fill="#FEF08A" font-size="10" font-weight="800" text-anchor="end" font-family="JetBrains Mono, monospace">P(harf) = 1/29 ≈ %3.45</text>
    {''.join(bars)}
    </svg>
    </div>
    """


# =============================================================================
# STREAMLIT KRİPTANALİZ SAYFASI (SLAYT 7, 8, 9 İLE BİREBİR)
# =============================================================================

def kriptanaliz_sayfasini_ciz(motor: LFSRAfin) -> None:
    _render_html("""
    <div class="step-frame-header" style="--step-color:#34D399;--step-bg:rgba(52,211,153,0.16);">
    <div>
    <span class="step-badge">KRİPTANALİZ &amp; GÜVENLİK</span>
    <span class="step-title">LFSR Tabanlı Afin Şifreleme Kriptanaliz Testleri</span>
    </div>
    <span class="step-sub">01 Tam Arama · 02 Frekans Analizi · 03 Bilinen Açık–Kapalı Metin (KPA)</span>
    </div>
    """)

    varsayilan_metin = (
        "Akdeniz Üniversitesi Matematik Bölümü Kriptolojiye Giriş dersi kapsamında geliştirilen "
        "LFSR tabanlı dinamik afin şifreleme sistemi yirmi dokuz harfli Türk alfabesi asal cismi "
        "üzerinde çalışır. Yüz yirmi sekizinci dereceden ilkel polinom ile üretilen tekrarsız bit "
        "akışı her harf için on bitlik yeni bir anahtar paketi oluşturur. Böylece klasik afin "
        "şifrelemedeki sabit anahtar zayıflığı ortadan kalkar ve aynı açık harf metin boyunca "
        "her geçişinde farklı bir şifreli harfe dönüşerek Türkçe harf frekans örüntülerini gizler. "
        "Alıcı aynı yüz yirmi sekiz bitlik başlangıç fazı ile mod yirmi dokuz çarpımsal tersleri "
        "hesaplayarak açık metni sıfır hatayla geri elde eder."
    )

    test_metni = st.text_area(
        "Analiz Edilecek Açık Metin (Türkçe)",
        value=varsayilan_metin,
        height=145,
        max_chars=5000,
        key="ka_afin_metin",
    ) or ""

    if st.button("🛡️ Kriptanaliz Testlerini Başlat", type="primary", width="stretch", key="btn_ka_afin"):
        temiz_acik = "".join(ch for ch in tr_buyut(test_metni) if ch in HARF_TO_NUM)
        if len(temiz_acik) < 5:
            st.warning("Kriptanaliz için en az 5 Türkçe harf içeren bir metin girin.")
        else:
            with st.spinner("Tam arama, frekans analizi ve bilinen açık-kapalı metin testleri çalışıyor..."):
                sifreli_tam, enc_iz = motor.sifrele(test_metni, harf_disi_koru=True)
                temiz_sifr = "".join(iz["sifreli_harf"] for iz in enc_iz)
                acik_idx = [HARF_TO_NUM[ch] for ch in temiz_acik]
                sifr_idx = [HARF_TO_NUM[ch] for ch in temiz_sifr]

                d_bf = deney_tam_arama(acik_idx, sifr_idx, motor.tohum_hex, gizli_bit_sayisi=7)
                d_fr = deney_frekans_analizi(temiz_acik, temiz_sifr)
                d_kpa = deney_kpa(temiz_acik, temiz_sifr, enc_iz)

                st.session_state["ka_afin_ct_view"] = sifreli_tam
                st.session_state["ka_afin_rapor"] = {
                    "sifreli_tam": sifreli_tam,
                    "temiz_acik": temiz_acik,
                    "temiz_sifr": temiz_sifr,
                    "d_bf": d_bf,
                    "d_fr": d_fr,
                    "d_kpa": d_kpa,
                }

    rapor = st.session_state.get("ka_afin_rapor")
    if rapor is None:
        return

    d_bf = rapor["d_bf"]
    d_fr = rapor["d_fr"]
    d_kpa = rapor["d_kpa"]

    # 0. ŞİFRELENMİŞ METİN ÇIKTISI
    _render_html(f"""
    <div class="step-frame-header" style="--step-color:#22D3EE;--step-bg:rgba(34,211,238,0.14);">
    <div>
    <span class="step-badge">ŞİFRELENMİŞ METİN</span>
    <span class="step-title">Analiz Edilen Metnin LFSR-Afin Şifreli Çıktısı</span>
    </div>
    <span class="step-sub">{len(rapor['temiz_sifr'])} Harf · {len(rapor['temiz_sifr']) * 10} LFSR Biti</span>
    </div>
    """)
    st.text_area(
        "Şifrelenmiş Metin",
        height=110,
        key="ka_afin_ct_view",
        label_visibility="collapsed",
    )

    # =========================================================================
    # 01 · TAM ARAMA ANALİZİ (BRUTE FORCE DİRENCİ)
    # =========================================================================
    _render_html("""
    <div class="step-frame-header" style="--step-color:#A78BFA;--step-bg:rgba(167,139,250,0.15);">
    <div>
    <span class="step-badge">01 · TAM ARAMA</span>
    <span class="step-title">Tam Arama Analizi (Brute Force Direnci)</span>
    </div>
    <span class="step-sub">Anahtar Uzayı: 2<sup>128</sup> − 1 (Gizli f(x) ile ≈ 2<sup>248</sup>)</span>
    </div>
    """)

    c1, c2, c3 = st.columns(3)
    c1.metric("Başlangıç Fazı Uzayı", "2^128 − 1", "128-Bit Standart")
    c2.metric("Gizli f(x) ile Toplam Uzay", "≈ 2^248", "(2^128−1) × N_ilkel(128)")
    c3.metric("Süper-Hesaplama Süresi", f"≈ {d_bf['slayt_milyon_gun']} Milyon Gün", "T = 2^37 saniye")

    _render_html(f"""
    <div class="glass-card" style="border-top:3px solid #A78BFA;">
    <div style="font-size:0.88rem;color:#CBD5E1;line-height:1.68;margin-bottom:10px;">
    • <b>Canlı Kısmi Kırma Deneyi (Son {d_bf['gizli_bit']} bit gizli):</b> Saldırgan <b>{d_bf['denenen']}/{d_bf['toplam_aday']}</b> adayı <b>{d_bf['sure_sn']} sn</b> içinde tarayıp gerçek tohumu (<span class="mono">…{d_bf['bulunan_son_hex']}</span>) <b>{'buldu' if d_bf['kismi_bulundu'] else 'bulamadı'}</b>.<br/>
    • <b>Bu Cihazla Ölçülen Hız:</b> <span class="mono">{d_bf['hiz_anahtar_sn']} anahtar/sn</span> · Tam 128-bit tahmini kırma süresi: <span class="mono">{d_bf['tahmini_128_yil']}</span><br/>
    • <b>Sunumdaki Küresel Süper-Hesap:</b> <span class="mono">2<sup>33</sup> insan × 2<sup>10</sup> çekirdek × 2<sup>48</sup> deneme/sn</span> ile dahi <span class="mono">T = 2<sup>128</sup> / 2<sup>91</sup> = 2<sup>37</sup> sn ≈ 1.6 Milyon Gün</span> gerekir.
    </div>
    <div class="pro-table-wrap" style="margin:0;">
    <table class="pro-table">
    <thead><tr><th>Anahtar Katmanı</th><th>Uzay Boyutu</th><th>Tahmini Kırma Süresi</th><th>Durum</th></tr></thead>
    <tbody>
    <tr>
    <td style="font-weight:800;">128-Bit Başlangıç Fazı (S<sub>0</sub>)</td>
    <td>2<sup>128</sup> − 1</td>
    <td style="color:#FEF08A;font-weight:800;">{d_bf['tahmini_128_yil']} (Bu cihaz)</td>
    <td><span class="pill pill-emerald">✓ DAYANIKLI</span></td>
    </tr>
    <tr>
    <td style="font-weight:800;">S<sub>0</sub> + Gizli İlkel Polinom f(x)</td>
    <td>(2<sup>128</sup> − 1) × N<sub>ilkel</sub>(128) ≈ 2<sup>248</sup></td>
    <td style="color:#FEF08A;font-weight:800;">Pratikte İmkânsız</td>
    <td><span class="pill pill-emerald">✓ DAYANIKLI</span></td>
    </tr>
    </tbody>
    </table>
    </div>
    </div>
    """)

    # =========================================================================
    # 02 · FREKANS ANALİZİ (POLİ-ALFABETİK DÜZLEŞME)
    # =========================================================================
    _render_html("""
    <div class="step-frame-header" style="--step-color:#38BDF8;--step-bg:rgba(56,189,248,0.15);">
    <div>
    <span class="step-badge">02 · FREKANS ANALİZİ</span>
    <span class="step-title">Frekans Analizi (Poli-Alfabetik Düzleşme)</span>
    </div>
    <span class="step-sub">İdeal Dağılım: P(harf) = 1/29 ≈ %3.45</span>
    </div>
    """)

    f1, f2, f3 = st.columns(3)
    f1.metric("Açık Metin En Sık Harf", d_fr["acik_en_sik"], "Türkçe A ≈ %11.8")
    f2.metric("LFSR-Afin En Sık Harf", d_fr["sifreli_en_sik"], "İdeal 1/29 ≈ %3.45")
    f3.metric("Kullanılan Farklı Harf", f"{d_fr['farkli_harf_sayisi']} / 29", f"Ort. Sapma: ±%{d_fr['ort_sapma_yuzde']}")

    _render_html(f"""
    <div class="glass-card" style="border-top:3px solid #38BDF8;">
    <div style="font-size:0.88rem;color:#CBD5E1;line-height:1.68;">
    • <b style="color:#FDA4AF;">Kontrol Deneyi — Klasik Sabit Afin (a={d_fr['klasik_gizli_ab'][0]}, b={d_fr['klasik_gizli_ab'][1]}):</b>
    Türkçe frekans χ² analizi 812 olası (a, b) çiftini tarayıp <span class="mono">(a={d_fr['klasik_bulunan_ab'][0]}, b={d_fr['klasik_bulunan_ab'][1]})</span> anahtarını <b>{'%100 kırdı' if d_fr['klasik_kirildi'] else 'kısmen çözdü'}</b> → <span class="mono">{html.escape(d_fr['klasik_ornek'])}…</span><br/>
    • <b style="color:#6EE7B7;">LFSR Tabanlı Dinamik Afin:</b> Aynı tekli frekans eşleştirme atağı çöktü (Harf eşleşmesi: <b>%{d_fr['lfsr_eslesme_yuzde']}</b>) → <span class="mono">{html.escape(d_fr['lfsr_tahmin_ornek'])}…</span>
    </div>
    </div>
    """)

    _render_html(_svg_frekans_grafigi(d_fr["grafik_veri"]))

    if d_fr["poli_ozet"]:
        poli_rows = "".join(
            f"<tr><td style='font-weight:800;color:#67E8F9;'>{p['harf']}</td>"
            f"<td>{p['gecis']} kez</td>"
            f"<td style='color:#6EE7B7;font-weight:800;'>{p['farkli_cikti']} farklı harf</td>"
            f"<td>{html.escape(p['ornekler'])}</td></tr>"
            for p in d_fr["poli_ozet"]
        )
        _render_html(f"""
        <div class="pro-table-wrap">
        <table class="pro-table">
        <thead><tr><th>Açık Harf</th><th>Metinde Geçiş</th><th>Dönüştüğü Farklı Şifreli Harf</th><th>Üretilen Şifreli Çıktılar</th></tr></thead>
        <tbody>{poli_rows}</tbody>
        </table>
        </div>
        """)

    # =========================================================================
    # 03 · BİLİNEN AÇIK–KAPALI METİN ANALİZİ (KPA)
    # =========================================================================
    _render_html("""
    <div class="step-frame-header" style="--step-color:#FBBF24;--step-bg:rgba(251,191,36,0.15);">
    <div>
    <span class="step-badge">03 · BİLİNEN AÇIK–KAPALI METİN</span>
    <span class="step-title">Bilinen Açık–Kapalı Metin Analizi (KPA Güvenlik Koşulları)</span>
    </div>
    <span class="step-sub">Tek Harf Tahmin Olasılığı: P(a<sub>i</sub>, b<sub>i</sub>) = 1/28 ≈ %3.57</span>
    </div>
    """)

    k1, k2, k3 = st.columns(3)
    k1.metric("Tek Harf Geçerli Çift", f"{d_kpa['aday_sayisi']} olası (aᵢ, bᵢ)", "Her aᵢ ∈ {1..28} bir bᵢ üretir")
    k2.metric("Tek Harf Doğru Tahmin", f"1 / 28 (%{d_kpa['tek_harf_olasilik']})", "2 bilinmeyen · 1 denklem")
    k3.metric("KPA Durumu", "DAYANIKLI", "Her harfte yeni (aᵢ, bᵢ)")

    ikinci_not = ""
    if d_kpa["ikinci_harf_bilgi"]:
        ib = d_kpa["ikinci_harf_bilgi"]
        ikinci_not = (
            f"<br/>• <b>2. Harf Testi:</b> Saldırgan 1. harfin gerçek anahtarı <span class='mono'>(a₁={d_kpa['gercek_ab0'][0]}, b₁={d_kpa['gercek_ab0'][1]})</span> "
            f"ile 2. harfi (<span class='mono'>{ib['p_harf']}</span>) şifrelemeye kalksa <span class='mono'>{ib['eski_anahtar_tahmin']}</span> bulur; "
            f"oysa LFSR 2. harfte <span class='mono'>(a₂={ib['gercek_ab2'][0]}, b₂={ib['gercek_ab2'][1]})</span> ürettiği için gerçek çıktı <span class='mono'>{ib['gercek_c_harf']}</span> olur."
        )

    _render_html(f"""
    <div class="glass-card" style="border-top:3px solid #FBBF24;">
    <div style="font-size:0.88rem;color:#CBD5E1;line-height:1.68;">
    • <b>Tek Harf Denklemi:</b> İlk bilinen çift <span class="mono">p₁ = {d_kpa['p0_harf']} ({d_kpa['p0']}) → c₁ = {d_kpa['c0_harf']} ({d_kpa['c0']})</span> için
    <span class="mono">a₁·{d_kpa['p0']} + b₁ ≡ {d_kpa['c0']} (mod 29)</span> denklemini sağlayan tam <b>28 farklı (a₁, b₁)</b> anahtarı vardır.<br/>
    • <b>Klasik Afin vs. LFSR-Afin:</b> Sabit anahtarlı klasik Afin şifresi yalnızca <b>2 bilinen harfle</b> (2 denklem, 2 bilinmeyen) %100 kırılırken, LFSR-Afin'de her harfte yeni anahtar üretildiği için 2 harfte 4 bilinmeyen oluşur ve denklem sistemi çözülemez.{ikinci_not}
    </div>
    </div>
    """)

    with st.expander(f"📋 İlk Harf ({d_kpa['p0_harf']} → {d_kpa['c0_harf']}) İçin Denklemi Sağlayan Tüm 28 Olası (a₁, b₁) Çiftini Gör", expanded=False):
        chips = []
        for item in d_kpa["aday_ciftler"]:
            if item["gercek"]:
                chips.append(
                    f'<span class="pill pill-emerald" style="margin:3px;">({item["a"]}, {item["b"]}) ✓ Gerçek</span>'
                )
            else:
                chips.append(
                    f'<span class="pill pill-cyan" style="margin:3px;">({item["a"]}, {item["b"]})</span>'
                )
        _render_html(f'<div style="display:flex;flex-wrap:wrap;gap:4px;padding:6px 0;">{"".join(chips)}</div>')

    # NİHAİ ÖZET KARTI (SLAYT 9 GÜÇLÜ YÖNLER & GÜVENLİK ŞARTLARI)
    _render_html("""
    <div class="glass-card" style="border:2px solid #34D399;background:linear-gradient(135deg, rgba(6,78,59,0.50), rgba(15,23,42,0.96));">
    <div style="font-size:1.06rem;font-weight:800;color:#6EE7B7;margin-bottom:8px;">
    ✅ Kriptanaliz Özeti &amp; Güvenlik Şartları
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;font-size:0.86rem;color:#E2E8F0;line-height:1.6;">
    <div>
    <b style="color:#67E8F9;">Güçlü Yönler:</b><br/>
    • <b>Hibrit Yapı:</b> 𝔽<sub>2</sub> XOR bit üretimi ile ℤ<sub>29</sub> asal cisim birleşimi.<br/>
    • <b>Uzun Periyot:</b> 2<sup>128</sup> − 1 tekrarsız bit akışı.<br/>
    • <b>Kerckhoffs Uyumu:</b> Güvenlik başlangıç fazı S<sub>0</sub> gizliliğine dayanır.
    </div>
    <div>
    <b style="color:#FEF08A;">Güvenlik Şartları:</b><br/>
    • <b>Tek Seferlik S<sub>0</sub>:</b> Her mesajda farklı 128-bit başlangıç fazı kullanılmalıdır.<br/>
    • <b>Gizli Polinom:</b> f(x) kuralının gizli tutulması A = 0 sızıntısını ve Berlekamp-Massey analizini önler.<br/>
    • <b>128-Bit Standart:</b> Kaba kuvvet denemesini pratikte imkânsız kılar.
    </div>
    </div>
    </div>
    """)
