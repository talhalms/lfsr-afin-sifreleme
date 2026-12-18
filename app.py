import html
import json
from collections import defaultdict
from typing import Any, Callable, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from lfsr_afin import (
    HARF_TO_NUM,
    LFSRAfin,
    TR_ALFABE,
    VARSAYILAN_TOHUM_HEX,
    mod29_ters_tablosu,
    rastgele_tohum_uret,
    tr_buyut,
)
from tema import tema_uygula

st.set_page_config(
    page_title="LFSR Tabanlı Afin Şifreleme | Z₂₉",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

tema_uygula()


# =============================================================================
# OTURUM DURUMU VE YARDIMCI FONKSİYONLAR
# =============================================================================

DEFAULT_STATE: Dict[str, Any] = {
    "aktif_sayfa": "metin",
    "aktif_asama": 1,
    "key_tohum": VARSAYILAN_TOHUM_HEX,
    "harf_disi_koru": True,
    "enc_plain_in": "TALHA",
    "enc_ct_out": "",
    "enc_last_iz": [],
    "dec_ct_in": "",
    "dec_tohum_in": VARSAYILAN_TOHUM_HEX,
    "dec_plain_out": "",
    "dec_status": "",
    "dec_msg": "",
    "trace_text_val": "TALHA",
    "secili_harf_idx": 0,
}

for _k, _v in DEFAULT_STATE.items():
    st.session_state.setdefault(_k, _v)


def render_html(html_str: str) -> None:
    cleaned = "\n".join(line.strip() for line in html_str.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def hex_grupla4(hx: str) -> str:
    """32 karakterlik Hex dizisini sunumdaki gibi 4'erli bloklara ayırır (A5C3 9E4B ...)."""
    return " ".join(hx[i : i + 4] for i in range(0, len(hx), 4))


def sayfa_sec(sayfa_id: str) -> None:
    st.session_state["aktif_sayfa"] = sayfa_id


def asama_sec(asama_no: int) -> None:
    st.session_state["aktif_asama"] = max(1, min(4, asama_no))


def harf_sec(idx: int) -> None:
    st.session_state["secili_harf_idx"] = idx


def trace_text_degisti() -> None:
    st.session_state["trace_text_val"] = str(st.session_state.get("trace_text_widget", ""))
    st.session_state["secili_harf_idx"] = 0


def rastgele_tohum_yukle() -> None:
    yeni = rastgele_tohum_uret()
    st.session_state["key_tohum"] = yeni
    st.session_state["dec_tohum_in"] = yeni
    st.session_state["secili_harf_idx"] = 0


def sunum_ornegini_yukle() -> None:
    st.session_state["key_tohum"] = VARSAYILAN_TOHUM_HEX
    st.session_state["dec_tohum_in"] = VARSAYILAN_TOHUM_HEX
    st.session_state["enc_plain_in"] = "TALHA"
    st.session_state["trace_text_val"] = "TALHA"
    if "trace_text_widget" in st.session_state:
        st.session_state["trace_text_widget"] = "TALHA"
    st.session_state["secili_harf_idx"] = 0


def render_step_header(rozet: str, baslik: str, alt_bilgi: str, renk: str, bg_rgba: str) -> None:
    baslik_html = f'<span class="step-title">{baslik}</span>' if baslik else ""
    alt_html = f'<span class="step-sub">{alt_bilgi}</span>' if alt_bilgi else ""
    render_html(f"""
    <div class="step-frame-header" style="--step-color:{renk};--step-bg:{bg_rgba};">
    <div>
    <span class="step-badge">{rozet}</span>
    {baslik_html}
    </div>
    {alt_html}
    </div>
    """)


def render_chip_selector(
    baslik: str,
    secenekler: List[Tuple[str, Any]],
    secili_deger: Any,
    on_select: Callable[..., None],
    key_prefix: str,
    per_row: int = 8,
) -> None:
    with st.container():
        render_html('<div class="chip-bar-marker"></div>')
        render_html(f'<div class="chip-bar-title">{baslik}</div>')
        for start in range(0, len(secenekler), per_row):
            grup = secenekler[start : start + per_row]
            cols = st.columns(len(grup), gap="small")
            for idx_in_row, (etiket, deger) in enumerate(grup):
                cols[idx_in_row].button(
                    etiket,
                    key=f"chip_{key_prefix}_{start + idx_in_row}",
                    type="primary" if deger == secili_deger else "secondary",
                    width="stretch",
                    on_click=on_select,
                    args=(deger,),
                )


def render_sistem_semasi() -> None:
    """Sunumdaki 4 adımlı LFSR Tabanlı Dinamik Afin Şifreleme Mimarisi (SVG)."""
    render_html("""
    <div class="glass-card" style="padding:16px 18px 14px 18px;">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
    <span style="font-size:1.02rem;font-weight:800;color:#FFFFFF;">📐 LFSR Tabanlı Dinamik Afin Şifreleme Mimarisi (𝔽<sub>2</sub> + ℤ<sub>29</sub>)</span>
    <span class="pill pill-cyan">f(x) = x<sup>128</sup> + x<sup>7</sup> + x<sup>2</sup> + x + 1</span>
    </div>
    <svg viewBox="0 0 920 230" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family:'Plus Jakarta Sans',sans-serif;">
    <defs>
    <marker id="arrSky" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#38BDF8"/>
    </marker>
    <marker id="arrAmb" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#FBBF24"/>
    </marker>
    <marker id="arrEm" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#34D399"/>
    </marker>
    </defs>

    <!-- ADIM 1: 128-BİT TOHUM -->
    <rect x="18" y="24" width="175" height="66" rx="11" fill="#0F172A" stroke="#FBBF24" stroke-width="2"/>
    <text x="105" y="47" fill="#FEF08A" font-size="10.5" font-weight="800" text-anchor="middle">ADIM 1 · 128-BİT TOHUM</text>
    <text x="105" y="69" fill="#FFFFFF" font-size="13" font-weight="800" text-anchor="middle">Başlangıç Fazı S₀</text>
    <line class="flow-line" x1="193" y1="57" x2="232" y2="57" stroke="#FBBF24" stroke-width="2.2" marker-end="url(#arrAmb)"/>

    <!-- ADIM 2: XOR KAYDIRMA -->
    <rect x="238" y="24" width="215" height="66" rx="11" fill="#172554" stroke="#38BDF8" stroke-width="2"/>
    <text x="345" y="47" fill="#7DD3FC" font-size="10.5" font-weight="800" text-anchor="middle">ADIM 2 · XOR KAYDIRMA</text>
    <text x="345" y="69" fill="#FFFFFF" font-size="12.5" font-weight="800" text-anchor="middle">1 ⊕ 2 ⊕ 3 ⊕ 8 (Periyot 2¹²⁸−1)</text>
    <line class="flow-line" x1="453" y1="57" x2="492" y2="57" stroke="#38BDF8" stroke-width="2.2" marker-end="url(#arrSky)"/>

    <!-- ADIM 3: 10-BİT PAKET -->
    <rect x="498" y="24" width="205" height="66" rx="11" fill="#2E1065" stroke="#A78BFA" stroke-width="2"/>
    <text x="600" y="47" fill="#DDD6FE" font-size="10.5" font-weight="800" text-anchor="middle">ADIM 3 · 10-BİT PAKET</text>
    <text x="600" y="69" fill="#FFFFFF" font-size="12.5" font-weight="800" text-anchor="middle">5 Bit uᵢ | 5 Bit vᵢ → (aᵢ, bᵢ)</text>

    <!-- ANAHTAR AKIŞI AŞAĞIYA -->
    <line class="flow-line" x1="600" y1="90" x2="600" y2="140" stroke="#A78BFA" stroke-width="2.2" marker-end="url(#arrSky)"/>

    <!-- ALT HAT: AÇIK HARF -> DİNAMİK AFİN -> ŞİFRELİ HARF -->
    <rect x="18" y="146" width="205" height="64" rx="11" fill="#0F172A" stroke="#38BDF8" stroke-width="2"/>
    <text x="120" y="170" fill="#BAE6FD" font-size="10.5" font-weight="800" text-anchor="middle">TÜRK ALFABESİ (ℤ₂₉)</text>
    <text x="120" y="192" fill="#FFFFFF" font-size="13" font-weight="800" text-anchor="middle">Açık Harf pᵢ ∈ {0..28}</text>
    <line class="flow-line" x1="223" y1="178" x2="474" y2="178" stroke="#38BDF8" stroke-width="2.2" marker-end="url(#arrSky)"/>

    <rect x="480" y="146" width="240" height="64" rx="11" fill="#064E3B" stroke="#34D399" stroke-width="2.2"/>
    <text x="600" y="169" fill="#A7F3D0" font-size="10.5" font-weight="800" text-anchor="middle">ADIM 4 · DİNAMİK AFİN</text>
    <text x="600" y="192" fill="#FFFFFF" font-size="13.5" font-weight="800" text-anchor="middle">cᵢ ≡ aᵢ · pᵢ + bᵢ (mod 29)</text>
    <line class="flow-line" x1="720" y1="178" x2="758" y2="178" stroke="#34D399" stroke-width="2.4" marker-end="url(#arrEm)"/>

    <rect x="764" y="146" width="138" height="64" rx="11" fill="#064E3B" stroke="#34D399" stroke-width="2.2"/>
    <text x="833" y="169" fill="#A7F3D0" font-size="10.5" font-weight="800" text-anchor="middle">ŞİFRELİ HARF</text>
    <text x="833" y="192" fill="#FFFFFF" font-size="13.5" font-weight="800" text-anchor="middle">cᵢ ∈ {0..28}</text>
    </svg>

    <div class="arch-legend">
    <div class="arch-leg-item"><b style="color:#FEF08A;">Geri Besleme:</b> z<sub>t+128</sub> = z<sub>t</sub> ⊕ z<sub>t+1</sub> ⊕ z<sub>t+2</sub> ⊕ z<sub>t+7</sub></div>
    <div class="arch-leg-item"><b style="color:#DDD6FE;">Anahtar Dönüşümü:</b> a<sub>i</sub> = 1 + (u<sub>i</sub> mod 28), b<sub>i</sub> = v<sub>i</sub> mod 29</div>
    <div class="arch-leg-item"><b style="color:#6EE7B7;">Deşifreleme:</b> p<sub>i</sub> ≡ a<sub>i</sub><sup>−1</sup> · (c<sub>i</sub> − b<sub>i</sub>) (mod 29)</div>
    </div>
    </div>
    """)


def render_lfsr_animasyon(iz_kayit: Dict[str, Any]) -> None:
    """Seçili harfin 10 saat darbelik 128-bit LFSR geri besleme animasyonu (HTML/SVG)."""
    onceki_hex = str(iz_kayit["onceki_hex"])
    bit_izleri = iz_kayit["bit_izleri"]

    # Başlangıç + 10 saat darbesinin her biri için ilk 12 kutu ve üretilen bit akışı
    init_bin = f"{int(onceki_hex, 16):0128b}"
    steps: List[Dict[str, Any]] = [{
        "step": 0,
        "head12": init_bin[:12],
        "tail4": init_bin[-4:],
        "b1": int(init_bin[0]),
        "b2": int(init_bin[1]),
        "b3": int(init_bin[2]),
        "b8": int(init_bin[7]),
        "fb": int(init_bin[0]) ^ int(init_bin[1]) ^ int(init_bin[2]) ^ int(init_bin[7]),
        "u_acc": "",
        "v_acc": "",
    }]
    acc = ""
    for idx, b in enumerate(bit_izleri, 1):
        acc += str(b["yeni_bit"])
        st_bin = f"{int(b['durum_hex'], 16):0128b}"
        steps.append({
            "step": idx,
            "head12": st_bin[:12],
            "tail4": st_bin[-4:],
            "b1": b["b1"],
            "b2": b["b2"],
            "b3": b["b3"],
            "b8": b["b8"],
            "fb": b["yeni_bit"],
            "u_acc": acc[:5],
            "v_acc": acc[5:],
        })

    payload = {
        "harf": f"{iz_kayit['sira']}. Harf: {iz_kayit['acik_harf']} ({iz_kayit['p_i']})",
        "uBits": iz_kayit["u_bits"],
        "vBits": iz_kayit["v_bits"],
        "aVal": iz_kayit["a_i"],
        "bVal": iz_kayit["b_i"],
        "steps": steps,
    }
    payload_json = json.dumps(payload)

    template = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8"/>
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800&family=JetBrains+Mono:wght@600;700;800&display=swap');
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: transparent; font-family: 'Plus Jakarta Sans', sans-serif; color: #F8FAFC; overflow: hidden; }
.wrap {
    background: linear-gradient(165deg, rgba(11,19,38,0.98), rgba(7,12,24,0.98));
    border: 1px solid rgba(56,189,248,0.34);
    border-radius: 16px;
    padding: 13px 16px;
}
.top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.tgrp { display: flex; align-items: center; gap: 10px; }
.ttl { font-size: 0.88rem; font-weight: 800; color: #E0F2FE; }
.badge {
    display: inline-block; width: 185px; text-align: center;
    font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 800;
    padding: 4px 8px; border-radius: 999px;
    background: rgba(251,191,36,0.16); border: 1px solid rgba(251,191,36,0.5); color: #FEF08A;
}
.cgrp { display: flex; align-items: center; gap: 6px; }
.btn {
    font-family: 'JetBrains Mono', monospace; font-size: 0.73rem; font-weight: 800;
    padding: 6px 10px; border-radius: 9px;
    border: 1px solid rgba(148,163,184,0.35); background: #13203A; color: #E2E8F0; cursor: pointer;
}
.btn:hover { border-color: #38BDF8; color: #FFF; background: #1B2F55; }
.btn.active { background: linear-gradient(135deg, #0284C7, #2563EB); border-color: #67E8F9; color: #FFF; }
.svg-box { width: 100%; overflow-x: auto; }
svg { width: 100%; min-width: 720px; height: auto; display: block; }
.wire { stroke-dasharray: 7 5; animation: runDash 0.85s linear infinite; }
@keyframes runDash { to { stroke-dashoffset: -24; } }
.sbar {
    margin-top: 8px; min-height: 38px;
    background: rgba(15,23,42,0.92); border: 1px solid rgba(56,189,248,0.26);
    border-radius: 10px; padding: 8px 12px;
    font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: #E2E8F0;
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;
}
.g { color: #6EE7B7; font-weight: 800; }
.a { color: #FEF08A; font-weight: 800; }
.c { color: #67E8F9; font-weight: 800; }
.p { color: #DDD6FE; font-weight: 800; }
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div class="tgrp">
      <span class="ttl">⚙️ 128-Bit LFSR Yazmacı (1 ⊕ 2 ⊕ 3 ⊕ 8)</span>
      <span class="badge" id="badge">DARBE: 0 / 10</span>
    </div>
    <div class="cgrp">
      <button class="btn active" id="btnPlay">⏸ Durdur</button>
      <button class="btn" id="btnStep">⏱️ +1 Bit Darbe</button>
      <button class="btn" id="btnFinal">⚡ 10. Darbe (Sonuç)</button>
      <button class="btn" id="btnReset">↺ Sıfırla</button>
    </div>
  </div>
  <div class="svg-box">
    <svg viewBox="0 0 940 218" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="arrA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#FBBF24"/>
        </marker>
        <marker id="arrG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#34D399"/>
        </marker>
      </defs>

      <!-- GERİ BESLEME HATLARI: KUTU 1, 2, 3 ve 8 -->
      <polyline points="52,96 52,36 420,36" fill="none" stroke="#FBBF24" stroke-width="2.2" class="wire"/>
      <line x1="104" y1="96" x2="104" y2="36" stroke="#FBBF24" stroke-width="2.2" class="wire"/>
      <line x1="156" y1="96" x2="156" y2="36" stroke="#FBBF24" stroke-width="2.2" class="wire"/>
      <line x1="416" y1="96" x2="416" y2="52" stroke="#FBBF24" stroke-width="2.2" class="wire"/>
      <polyline points="436,36 914,36 914,126 882,126" fill="none" stroke="#FBBF24" stroke-width="2.4" class="wire" marker-end="url(#arrA)"/>

      <circle cx="420" cy="36" r="16" fill="#1E1B4B" stroke="#FBBF24" stroke-width="2.4"/>
      <text x="420" y="43" fill="#FEF08A" font-size="20" font-weight="800" text-anchor="middle">⊕</text>

      <rect x="464" y="10" width="356" height="22" rx="6" fill="#0F172A" stroke="rgba(251,191,36,0.48)"/>
      <text x="642" y="25" fill="#FEF08A" font-size="10.5" font-weight="800" text-anchor="middle" font-family="JetBrains Mono, monospace">z(t+128) = Kutu1 ⊕ Kutu2 ⊕ Kutu3 ⊕ Kutu8</text>

      <!-- YAZMAÇ ÇERÇEVESİ -->
      <rect x="24" y="96" width="854" height="60" rx="10" fill="#060B16" stroke="rgba(148,163,184,0.34)" stroke-width="1.4"/>
      <g id="cellsLayer"></g>

      <!-- 10-BİT PAKET GÖSTERGESİ -->
      <text x="451" y="196" id="pktText" fill="#93C5FD" font-size="11.5" font-weight="800" text-anchor="middle" font-family="JetBrains Mono, monospace"></text>
    </svg>
  </div>
  <div class="sbar" id="sbar"></div>
</div>

<script>
const DATA = __PAYLOAD__;
const SVG_NS = 'http://www.w3.org/2000/svg';
const cellsLayer = document.getElementById('cellsLayer');
const badge = document.getElementById('badge');
const sbar = document.getElementById('sbar');
const pktText = document.getElementById('pktText');
const btnPlay = document.getElementById('btnPlay');
const btnStep = document.getElementById('btnStep');
const btnFinal = document.getElementById('btnFinal');
const btnReset = document.getElementById('btnReset');

function el(tag, attrs) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, String(v));
  return n;
}

let cur = 0;
let playing = true;
let timer = null;

function drawStep(idx) {
  cur = idx;
  const st = DATA.steps[idx];
  cellsLayer.innerHTML = '';

  // İlk 10 kutu (1..10) + "..." + Son 4 kutu (125..128)
  const tapSet = new Set([0, 1, 2, 7]);
  for (let i = 0; i < 10; i++) {
    const x = 30 + i * 52;
    const isTap = tapSet.has(i);
    const fill = isTap ? 'rgba(251,191,36,0.22)' : 'rgba(15,23,42,0.92)';
    const stroke = isTap ? '#FBBF24' : '#38BDF8';
    cellsLayer.appendChild(el('rect', { x: x, y: 102, width: 46, height: 48, rx: 7, fill: fill, stroke: stroke, 'stroke-width': isTap ? 2 : 1.2 }));
    const tLbl = el('text', { x: x + 23, y: 116, fill: isTap ? '#FEF08A' : '#94A3B8', 'font-size': 8.5, 'font-weight': 800, 'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace' });
    tLbl.textContent = 'K' + (i + 1);
    const tVal = el('text', { x: x + 23, y: 139, fill: '#FFFFFF', 'font-size': 15.5, 'font-weight': 800, 'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace' });
    tVal.textContent = st.head12[i];
    cellsLayer.appendChild(tLbl);
    cellsLayer.appendChild(tVal);
  }

  // Orta ellipsis kutusu (K11..K124)
  cellsLayer.appendChild(el('rect', { x: 552, y: 102, width: 104, height: 48, rx: 7, fill: 'rgba(30,41,59,0.55)', stroke: 'rgba(148,163,184,0.35)', 'stroke-dasharray': '4 3' }));
  const tMid = el('text', { x: 604, y: 131, fill: '#94A3B8', 'font-size': 11, 'font-weight': 800, 'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace' });
  tMid.textContent = '… 114 bit …';
  cellsLayer.appendChild(tMid);

  // Son 4 kutu (K125..K128)
  for (let j = 0; j < 4; j++) {
    const x = 664 + j * 52;
    const isLast = (j === 3);
    const fill = isLast && idx > 0 ? 'rgba(16,185,129,0.30)' : 'rgba(15,23,42,0.92)';
    const stroke = isLast ? '#34D399' : '#818CF8';
    cellsLayer.appendChild(el('rect', { x: x, y: 102, width: 46, height: 48, rx: 7, fill: fill, stroke: stroke, 'stroke-width': isLast ? 2 : 1.2 }));
    const tLbl = el('text', { x: x + 23, y: 116, fill: isLast ? '#6EE7B7' : '#C7D2FE', 'font-size': 8.2, 'font-weight': 800, 'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace' });
    tLbl.textContent = 'K' + (125 + j);
    const tVal = el('text', { x: x + 23, y: 139, fill: '#FFFFFF', 'font-size': 15.5, 'font-weight': 800, 'text-anchor': 'middle', 'font-family': 'JetBrains Mono, monospace' });
    tVal.textContent = st.tail4[j];
    cellsLayer.appendChild(tLbl);
    cellsLayer.appendChild(tVal);
  }

  badge.textContent = 'DARBE: ' + idx + ' / 10';
  const uShow = st.u_acc.padEnd(5, '·');
  const vShow = st.v_acc.padEnd(5, '·');
  pktText.textContent = '10-Bit Paket →  uᵢ = [' + uShow + ']   |   vᵢ = [' + vShow + ']   ' + (idx === 10 ? '✓ (aᵢ=' + DATA.aVal + ', bᵢ=' + DATA.bVal + ')' : '');

  if (idx === 0) {
    sbar.innerHTML = '<span><span class="c">' + DATA.harf + '</span> için başlangıç durumu yüklü · İlk darbe: <span class="a">' + st.b1 + '⊕' + st.b2 + '⊕' + st.b3 + '⊕' + st.b8 + ' = ' + st.fb + '</span></span><span>10 bitlik paket bekleniyor</span>';
  } else {
    sbar.innerHTML = '<span>Darbe <span class="a">' + idx + '/10</span>: ' + st.b1 + ' ⊕ ' + st.b2 + ' ⊕ ' + st.b3 + ' ⊕ ' + st.b8 + ' = <span class="g">' + st.fb + '</span> (K128’e girdi)</span><span>uᵢ: <span class="c">' + uShow + '</span> | vᵢ: <span class="p">' + vShow + '</span></span>';
  }
}

function stopLoop() {
  if (timer) { clearTimeout(timer); timer = null; }
}
function runLoop() {
  stopLoop();
  if (!playing) return;
  const delay = cur === 10 ? 2200 : 750;
  timer = setTimeout(() => {
    if (!playing) return;
    drawStep(cur === 10 ? 0 : cur + 1);
    runLoop();
  }, delay);
}

btnPlay.addEventListener('click', () => {
  playing = !playing;
  btnPlay.textContent = playing ? '⏸ Durdur' : '▶ Oynat';
  btnPlay.classList.toggle('active', playing);
  if (playing) runLoop(); else stopLoop();
});
btnStep.addEventListener('click', () => {
  playing = false;
  stopLoop();
  btnPlay.textContent = '▶ Oynat';
  btnPlay.classList.remove('active');
  drawStep(cur === 10 ? 1 : cur + 1);
});
btnFinal.addEventListener('click', () => {
  playing = false;
  stopLoop();
  btnPlay.textContent = '▶ Oynat';
  btnPlay.classList.remove('active');
  drawStep(10);
});
btnReset.addEventListener('click', () => {
  stopLoop();
  drawStep(0);
  if (playing) runLoop();
});

drawStep(0);
runLoop();
</script>
</body>
</html>
"""
    components.html(template.replace("__PAYLOAD__", payload_json), height=325, scrolling=False)


# =============================================================================
# YAN MENÜ (KONTROL PANELİ)
# =============================================================================

with st.sidebar:
    render_html("""
    <div style="padding:4px 2px 14px 2px;border-bottom:1px solid rgba(56,189,248,0.24);margin-bottom:14px;">
    <div style="font-size:1.15rem;font-weight:800;color:#67E8F9;letter-spacing:0.02em;">🔐 LFSR TABANLI AFİN</div>
    <div style="font-size:0.82rem;color:#CBD5E1;margin-top:3px;">Kriptolojiye Giriş Dönem Projesi<br/><b>Selami Talha ELMAS</b> · 20223403015</div>
    </div>
    """)

    st.markdown("#### 1. 128-Bit Başlangıç Fazı ($S_0$)")
    tohum_giris = st.text_input("32 Hex karakter (128 bit)", max_chars=40, key="key_tohum") or ""

    c_sb1, c_sb2 = st.columns(2, gap="small")
    c_sb1.button("⚡ Rastgele S₀", width="stretch", on_click=rastgele_tohum_yukle, key="btn_rand_s0")
    c_sb2.button("🔄 TALHA", width="stretch", on_click=sunum_ornegini_yukle, key="btn_demo_talha")

    st.divider()
    st.markdown("#### 2. Metin İşleme Seçeneği")
    harf_disi_koru = st.checkbox(
        "Boşluk ve noktalama işaretlerini koru",
        key="harf_disi_koru",
        help="İşaretliyse 29 Türk harfi dışındaki karakterler aynen kalır ve LFSR'den bit tüketmez.",
    )

    st.divider()
    render_html("""
    <div class="status-box status-info" style="display:block;line-height:1.55;">
    <div style="color:#FEF08A;font-weight:800;margin-bottom:4px;">📌 Sistem Parametreleri</div>
    • Alfabe: <b>ℤ<sub>29</sub></b> (29 Türk Harfi)<br/>
    • Polinom: <b>x<sup>128</sup> + x<sup>7</sup> + x<sup>2</sup> + x + 1</b><br/>
    • Geri Besleme: <b>1 ⊕ 2 ⊕ 3 ⊕ 8</b><br/>
    • Paket: <b>10 bit/harf</b> (5 bit u<sub>i</sub> + 5 bit v<sub>i</sub>)<br/>
    • Periyot: <b>2<sup>128</sup> − 1</b>
    </div>
    """)

# Motoru doğrula
try:
    motor = LFSRAfin(tohum_giris)
except ValueError as err:
    st.error(f"Başlangıç Fazı Hatası: {err}")
    st.stop()


# =============================================================================
# ÜST 3-SEKMELİ GEZİNME ÇUBUĞU
# =============================================================================

render_html('<div class="nav-bar-label">Çalışma Alanı Seçimi</div>')
NAV_ITEMS = [
    ("metin", "🔐  Şifreleme & Deşifreleme"),
    ("adim", "🔍  Adım Adım Anlatım"),
    ("test", "📊  Kriptanaliz & Güvenlik"),
]
nav_cols = st.columns(3, gap="medium")
for col, (nav_id, nav_label) in zip(nav_cols, NAV_ITEMS):
    col.button(
        nav_label,
        type="primary" if st.session_state["aktif_sayfa"] == nav_id else "secondary",
        width="stretch",
        on_click=sayfa_sec,
        args=(nav_id,),
        key=f"nav_{nav_id}",
    )
render_html('<div class="nav-divider"></div>')

aktif_sayfa = st.session_state["aktif_sayfa"]


# =============================================================================
# SAYFA 1: CANLI ŞİFRELEME & DEŞİFRELEME
# =============================================================================

if aktif_sayfa == "metin":
    render_sistem_semasi()

    col_s, col_c = st.columns(2, gap="large")

    with col_s:
        render_step_header(
            "ŞİFRELEME",
            "Açık Metinden Şifreli Metne",
            "cᵢ ≡ aᵢ · pᵢ + bᵢ (mod 29)",
            "#22D3EE",
            "rgba(34,211,238,0.14)",
        )
        metin_in = st.text_area(
            "Açık Metin (29 Türk harfi desteklenir)",
            height=120,
            max_chars=5000,
            key="enc_plain_in",
        ) or ""

        if st.button("🚀 Metni Şifrele", type="primary", width="stretch", key="btn_enc"):
            if not metin_in.strip():
                st.warning("Lütfen şifrelenecek bir metin girin.")
            else:
                sifreli, izler = motor.sifrele(metin_in, harf_disi_koru=harf_disi_koru)
                st.session_state["enc_ct_out"] = sifreli
                st.session_state["enc_last_iz"] = izler
                st.session_state["dec_ct_in"] = sifreli
                st.session_state["dec_tohum_in"] = motor.tohum_hex
                st.session_state["dec_status"] = ""
                st.session_state["dec_msg"] = ""

        if st.session_state["enc_ct_out"]:
            st.text_area("Şifreli Metin", height=105, key="enc_ct_out")
            izler_son = st.session_state.get("enc_last_iz", [])
            if izler_son:
                # Poli-alfabetik tekrar özeti (ör: TALHA'da A -> C ve A -> H)
                tekrar_map: Dict[str, List[Tuple[int, str]]] = defaultdict(list)
                for z in izler_son:
                    tekrar_map[z["acik_harf"]].append((z["sira"], z["sifreli_harf"]))
                tekrar_notlar = []
                for h, liste in tekrar_map.items():
                    if len(liste) >= 2:
                        detay = ", ".join(f"{s}. harf → <b>{c}</b>" for s, c in liste[:4])
                        tekrar_notlar.append(f"<b>{h}</b> ({detay})")
                poli_html = (
                    f"<br/>• <b>Poli-Alfabetik Ayrım:</b> {' · '.join(tekrar_notlar[:3])}"
                    if tekrar_notlar
                    else ""
                )
                render_html(f"""
                <div class="formula-callout" style="margin-top:8px;">
                • <b>İşlenen Harf:</b> <span class="mono">{len(izler_son)} harf</span> ·
                <b>Tüketilen LFSR Biti:</b> <span class="mono">{len(izler_son) * 10} bit</span>{poli_html}
                </div>
                """)

    with col_c:
        render_step_header(
            "DEŞİFRELEME",
            "Şifreli Metinden Açık Metne",
            "pᵢ ≡ aᵢ⁻¹ · (cᵢ − bᵢ) (mod 29)",
            "#34D399",
            "rgba(52,211,153,0.14)",
        )
        dec_tohum = st.text_input(
            "Deşifreleme 128-Bit Başlangıç Fazı (S₀)",
            max_chars=40,
            key="dec_tohum_in",
        ) or ""
        ct_in = st.text_area("Şifreli Metin", height=105, max_chars=5000, key="dec_ct_in") or ""

        if st.button("🔓 Şifreyi Çöz", type="primary", width="stretch", key="btn_dec"):
            if not ct_in.strip():
                st.session_state["dec_status"] = "warn"
                st.session_state["dec_msg"] = "Önce sol taraftan bir metin şifreleyin veya şifreli metin girin."
            else:
                try:
                    cozucu = LFSRAfin(dec_tohum)
                    cozulmus, _ = cozucu.coz(ct_in, harf_disi_koru=harf_disi_koru)
                    st.session_state["dec_plain_out"] = cozulmus
                    st.session_state["dec_status"] = "ok"
                    st.session_state["dec_msg"] = "✓ Deşifreleme tamamlandı!"
                except ValueError as exc:
                    st.session_state["dec_plain_out"] = ""
                    st.session_state["dec_status"] = "err"
                    st.session_state["dec_msg"] = f"✗ Hata: {exc}"

        if st.session_state["dec_status"] == "ok":
            st.success(st.session_state["dec_msg"])
            st.code(st.session_state["dec_plain_out"], language=None)
        elif st.session_state["dec_status"] == "err":
            st.error(st.session_state["dec_msg"])
        elif st.session_state["dec_status"] == "warn":
            st.warning(st.session_state["dec_msg"])


# =============================================================================
# SAYFA 2: ADIM ADIM ANLATIM (4 AŞAMALI SUNUM MODU)
# =============================================================================

elif aktif_sayfa == "adim":
    ASAMALAR = [
        (1, "1️⃣  ℤ₂₉ Alfabe Eşlemesi"),
        (2, "2️⃣  128-Bit LFSR & 10 Bit"),
        (3, "3️⃣  Dinamik Afin Şifreleme"),
        (4, "4️⃣  Mod 29 Deşifreleme"),
    ]
    st_cols = st.columns(4, gap="small")
    aktif_asama = int(st.session_state["aktif_asama"])
    for col, (a_no, a_lbl) in zip(st_cols, ASAMALAR):
        col.button(
            a_lbl,
            type="primary" if aktif_asama == a_no else "secondary",
            width="stretch",
            on_click=asama_sec,
            args=(a_no,),
            key=f"stage_btn_{a_no}",
        )

    render_html(f"""
    <div class="progress-track">
    <div class="progress-fill" style="width:{aktif_asama * 25}%;"></div>
    </div>
    """)

    if aktif_asama == 1:
        girilen = st.text_input(
            "Adım Adım İncelenecek Açık Metin (maks. 40 karakter — Sunum örneği: TALHA)",
            value=str(st.session_state["trace_text_val"]),
            max_chars=40,
            key="trace_text_widget",
            on_change=trace_text_degisti,
        )
        st.session_state["trace_text_val"] = str(girilen or "")

    iz_metin = str(st.session_state["trace_text_val"])
    sifreli_iz_metin, enc_iz = motor.sifrele(iz_metin, harf_disi_koru=False)

    if not enc_iz:
        st.warning("Adımları incelemek için 1. aşamada en az 1 Türkçe harf içeren bir metin girin.")
    else:
        cozulen_iz_metin, dec_iz = motor.coz(sifreli_iz_metin, harf_disi_koru=False)
        if int(st.session_state["secili_harf_idx"]) >= len(enc_iz):
            st.session_state["secili_harf_idx"] = 0
        h_idx = int(st.session_state["secili_harf_idx"])
        secili_enc = enc_iz[h_idx]
        secili_dec = dec_iz[h_idx]

        # ---------------------------------------------------------------------
        # AŞAMA 1: Z_29 TÜRK ALFABESİ SAYISAL EŞLEMESİ
        # ---------------------------------------------------------------------
        if aktif_asama == 1:
            render_step_header(
                "AŞAMA 1 / 4",
                "29 Harfli Türk Alfabesi Sayısal Eşlemesi (ℤ₂₉ Asal Cismi)",
                "29 asal olduğu için her 1 ≤ aᵢ ≤ 28 sayısının mod 29 tersi vardır",
                "#38BDF8",
                "rgba(56,189,248,0.16)",
            )

            kullanilan = {z["acik_harf"] for z in enc_iz}
            tiles = "".join(
                f'<div class="alpha-tile {"alpha-tile-hi" if ch in kullanilan else ""}">'
                f'<div class="alpha-ch">{ch}</div><div class="alpha-num">{i}</div></div>'
                for i, ch in enumerate(TR_ALFABE)
            )
            render_html(f"""
            <div class="glass-card">
            <div style="font-size:0.86rem;font-weight:800;color:#93C5FD;margin-bottom:6px;">
            ℤ<sub>29</sub> Alfabe Tablosu (Metninizde geçen harfler vurgulanmıştır)
            </div>
            <div class="alpha-grid">{tiles}</div>
            </div>
            """)

            satirlar = "".join(
                f"<tr><td>{z['sira']}</td>"
                f"<td style='font-size:1.05rem;font-weight:800;color:#FFFFFF;'>{z['acik_harf']}</td>"
                f"<td><span class='pill pill-cyan'>p<sub>{z['sira']}</sub> = {z['p_i']}</span></td>"
                f"<td>{z['sira'] * 10 - 9} – {z['sira'] * 10}. LFSR bitleri (10 bit)</td></tr>"
                for z in enc_iz
            )
            render_html(f"""
            <div class="pro-table-wrap">
            <table class="pro-table">
            <thead><tr><th>Sıra (i)</th><th>Açık Harf</th><th>Sayısal Değer (p<sub>i</sub>)</th><th>Çekilecek LFSR Bit Aralığı</th></tr></thead>
            <tbody>{satirlar}</tbody>
            </table>
            </div>
            <div class="formula-callout">
            • <b>Toplam Harf:</b> <span class="mono">{len(enc_iz)} harf</span> →
            Her harf için 10 bit (5 bit <span class="mono">u<sub>i</sub></span> + 5 bit <span class="mono">v<sub>i</sub></span>) çekileceğinden
            toplam <span class="mono">{len(enc_iz) * 10} bit</span> üretilir.
            </div>
            """)

        # ---------------------------------------------------------------------
        # AŞAMA 2: 128-BİT LFSR VE 10-BİT ANAHTAR PAKETİ
        # ---------------------------------------------------------------------
        elif aktif_asama == 2:
            render_step_header(
                "AŞAMA 2 / 4",
                "128-Bit İlkel Polinomlu LFSR ve (aᵢ, bᵢ) Anahtar Üretimi",
                "f(x) = x<sup>128</sup> + x<sup>7</sup> + x<sup>2</sup> + x + 1 · Periyot: 2<sup>128</sup> − 1",
                "#FBBF24",
                "rgba(251,191,36,0.16)",
            )

            render_html(f"""
            <div class="glass-card" style="border-top:3px solid #FBBF24;">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:10px;">
            <div style="background:rgba(15,23,42,0.9);border:1.5px solid #FBBF24;border-radius:11px;padding:10px 12px;">
              <div style="font-size:0.74rem;font-weight:800;color:#FEF08A;text-transform:uppercase;">İlkel Polinom &amp; Geri Besleme</div>
              <div class="mono" style="display:inline-block;margin-top:5px;color:#FEF08A !important;">f(x) = x<sup>128</sup> + x<sup>7</sup> + x<sup>2</sup> + x + 1</div>
              <div style="font-size:0.8rem;color:#CBD5E1;margin-top:5px;">z<sub>t+128</sub> = z<sub>t</sub> ⊕ z<sub>t+1</sub> ⊕ z<sub>t+2</sub> ⊕ z<sub>t+7</sub> (1 ⊕ 2 ⊕ 3 ⊕ 8)</div>
            </div>
            <div style="background:rgba(15,23,42,0.9);border:1.5px solid #38BDF8;border-radius:11px;padding:10px 12px;">
              <div style="font-size:0.74rem;font-weight:800;color:#7DD3FC;text-transform:uppercase;">Başlangıç Fazı (S<sub>0</sub>)</div>
              <div style="font-family:'JetBrains Mono',monospace;font-size:0.82rem;font-weight:800;color:#FFFFFF;margin-top:6px;">0x{hex_grupla4(motor.tohum_hex)}</div>
              <div style="font-size:0.78rem;color:#94A3B8;margin-top:4px;">{len(enc_iz)} harf = {len(enc_iz) * 10} bit akışı</div>
            </div>
            </div>
            </div>
            """)

            render_chip_selector(
                baslik="LFSR Animasyonunu İzlemek İstediğin Harfi Seç",
                secenekler=[(f"{z['sira']}. {z['acik_harf']} ({z['p_i']})", i) for i, z in enumerate(enc_iz)],
                secili_deger=h_idx,
                on_select=harf_sec,
                key_prefix="lfsr_h",
                per_row=8,
            )

            render_lfsr_animasyon(secili_enc)

            sifir_not = (
                " <span class='pill pill-amber'>+1 Kuralı u mod 28 = 0 olmasını önledi!</span>"
                if (secili_enc["u_val"] % 28 == 0)
                else ""
            )
            render_html(f"""
            <div class="zoom-box" style="--zc:#FBBF24;">
            <div class="zoom-title">🔎 {secili_enc['sira']}. Harf ({secili_enc['acik_harf']}) İçin 10-Bit Paket → (a<sub>{secili_enc['sira']}</sub>, b<sub>{secili_enc['sira']}</sub>) Dönüşümü</div>
            <div class="formula-callout" style="margin:6px 0 0 0;">
            • <b>İlk 5 Bit (u<sub>{secili_enc['sira']}</sub>):</b> <span class="mono">{secili_enc['u_bits']}</span> = <b>{secili_enc['u_val']}</b>
              → a<sub>{secili_enc['sira']}</sub> = 1 + ({secili_enc['u_val']} mod 28) = 1 + {secili_enc['u_val'] % 28} = <span class="mono">{secili_enc['a_i']}</span>{sifir_not}<br/>
            • <b>Son 5 Bit (v<sub>{secili_enc['sira']}</sub>):</b> <span class="mono">{secili_enc['v_bits']}</span> = <b>{secili_enc['v_val']}</b>
              → b<sub>{secili_enc['sira']}</sub> = {secili_enc['v_val']} mod 29 = <span class="mono">{secili_enc['b_i']}</span>
            </div>
            </div>
            """)

            with st.expander(f"📋 {secili_enc['sira']}. Harf ({secili_enc['acik_harf']}) İçin 10 Saat Darbesinin Tam Bit Tablosu", expanded=False):
                b_rows = "".join(
                    f"<tr><td>{idx}</td>"
                    f"<td>{'u (ilk 5 bit)' if idx <= 5 else 'v (son 5 bit)'}</td>"
                    f"<td>{b['b1']} ⊕ {b['b2']} ⊕ {b['b3']} ⊕ {b['b8']}</td>"
                    f"<td style='color:#6EE7B7;font-weight:800;'>{b['yeni_bit']}</td>"
                    f"<td style='font-size:0.78rem;color:#93C5FD;'>{b['durum_hex'][:12]}…{b['durum_hex'][-8:]}</td></tr>"
                    for idx, b in enumerate(secili_enc["bit_izleri"], 1)
                )
                render_html(f"""
                <div class="pro-table-wrap">
                <table class="pro-table">
                <thead><tr><th>Darbe</th><th>Paket</th><th>1 ⊕ 2 ⊕ 3 ⊕ 8</th><th>Üretilen Bit</th><th>Yeni 128-Bit Durum (Hex)</th></tr></thead>
                <tbody>{b_rows}</tbody>
                </table>
                </div>
                """)

        # ---------------------------------------------------------------------
        # AŞAMA 3: DİNAMİK AFİN ŞİFRELEME (SLAYT 4)
        # ---------------------------------------------------------------------
        elif aktif_asama == 3:
            acik_saf = "".join(z["acik_harf"] for z in enc_iz)
            render_step_header(
                "AŞAMA 3 / 4",
                f'Dinamik Afin Şifreleme: "{acik_saf}" → "{sifreli_iz_metin}"',
                "cᵢ ≡ aᵢ · pᵢ + bᵢ (mod 29)",
                "#22D3EE",
                "rgba(34,211,238,0.16)",
            )

            render_chip_selector(
                baslik="Açık Hesabını İncelemek İstediğin Harfi Seç",
                secenekler=[(f"{z['sira']}. {z['acik_harf']} → {z['sifreli_harf']}", i) for i, z in enumerate(enc_iz)],
                secili_deger=h_idx,
                on_select=harf_sec,
                key_prefix="enc_h",
                per_row=8,
            )

            render_html(f"""
            <div class="zoom-box" style="--zc:#22D3EE;">
            <div class="zoom-title">🔎 {secili_enc['sira']}. Harf Şifreleme Hesabı: {secili_enc['acik_harf']} ({secili_enc['p_i']}) → {secili_enc['sifreli_harf']} ({secili_enc['c_i']})</div>
            <div class="formula-callout" style="margin:6px 0 0 0;">
            • <b>LFSR 10 Bit:</b> <span class="mono">{secili_enc['paket_10bit']}</span> → <b>(a<sub>{secili_enc['sira']}</sub>, b<sub>{secili_enc['sira']}</sub>) = ({secili_enc['a_i']}, {secili_enc['b_i']})</b><br/>
            • <b>Afin İşlemi:</b> c<sub>{secili_enc['sira']}</sub> ≡ {secili_enc['a_i']} · {secili_enc['p_i']} + {secili_enc['b_i']} = <b>{secili_enc['ham_sonuc']}</b> ≡ <span class="mono">{secili_enc['c_i']}</span> (mod 29) → <span class="pill pill-emerald">{secili_enc['sifreli_harf']} ({secili_enc['c_i']})</span>
            </div>
            </div>
            """)

            enc_rows = "".join(
                f"<tr class='{'row-hi' if i == h_idx else ''}'>"
                f"<td><b>{z['acik_harf']} ({z['p_i']})</b></td>"
                f"<td>{z['paket_10bit']}</td>"
                f"<td style='color:#FEF08A;font-weight:800;'>({z['a_i']}, {z['b_i']})</td>"
                f"<td>{z['a_i']}·{z['p_i']} + {z['b_i']} = {z['ham_sonuc']} ≡ {z['c_i']}</td>"
                f"<td style='color:#6EE7B7;font-weight:800;'>{z['sifreli_harf']} ({z['c_i']})</td></tr>"
                for i, z in enumerate(enc_iz)
            )
            render_html(f"""
            <div class="pro-table-wrap">
            <table class="pro-table">
            <thead>
            <tr><th>Harf (p<sub>i</sub>)</th><th>LFSR 10 Bit (u<sub>i</sub> | v<sub>i</sub>)</th><th>(a<sub>i</sub>, b<sub>i</sub>)</th><th>İşlem (mod 29)</th><th>Şifreli (c<sub>i</sub>)</th></tr>
            </thead>
            <tbody>{enc_rows}</tbody>
            </table>
            </div>
            """)

            st.success(f"✓ Şifreleme Tamamlandı: **{acik_saf}** → **{sifreli_iz_metin}** ({len(enc_iz)} Harf = {len(enc_iz) * 10} Bit)")

        # ---------------------------------------------------------------------
        # AŞAMA 4: MOD 29 ÇARPIMSAL TERS VE DEŞİFRELEME (SLAYT 5 & 6)
        # ---------------------------------------------------------------------
        elif aktif_asama == 4:
            render_step_header(
                "AŞAMA 4 / 4",
                f'Şifre Çözümü: "{sifreli_iz_metin}" → "{cozulen_iz_metin}"',
                "pᵢ ≡ aᵢ⁻¹ · (cᵢ − bᵢ) (mod 29)",
                "#34D399",
                "rgba(52,211,153,0.16)",
            )

            render_chip_selector(
                baslik="Çözüm Hesabını İncelemek İstediğin Harfi Seç",
                secenekler=[(f"{z['sira']}. {z['sifreli_harf']} → {z['cozulen_harf']}", i) for i, z in enumerate(dec_iz)],
                secili_deger=h_idx,
                on_select=harf_sec,
                key_prefix="dec_h",
                per_row=8,
            )

            carpim_kontrol = secili_dec["a_i"] * secili_dec["a_ters"]
            render_html(f"""
            <div class="zoom-box" style="--zc:#34D399;">
            <div class="zoom-title">🔎 {secili_dec['sira']}. Harf Deşifreleme Hesabı: {secili_dec['sifreli_harf']} ({secili_dec['c_i']}) → {secili_dec['cozulen_harf']} ({secili_dec['p_i']})</div>
            <div class="formula-callout" style="margin:6px 0 0 0;">
            • <b>Mod 29 Çarpımsal Ters:</b> a<sub>{secili_dec['sira']}</sub> = {secili_dec['a_i']} için
              <span class="mono">{secili_dec['a_i']}<sup>−1</sup> ≡ {secili_dec['a_ters']} (mod 29)</span>
              (Kontrol: {secili_dec['a_i']} · {secili_dec['a_ters']} = {carpim_kontrol} ≡ 1 mod 29)<br/>
            • <b>Geri Dönüşüm:</b> p<sub>{secili_dec['sira']}</sub> ≡ {secili_dec['a_ters']} · ({secili_dec['c_i']} − {secili_dec['b_i']})
              = {secili_dec['a_ters']} · ({secili_dec['fark']}) = <b>{secili_dec['ham_carpim']}</b> ≡ <span class="mono">{secili_dec['p_i']}</span> (mod 29)
              → <span class="pill pill-emerald">{secili_dec['cozulen_harf']} ({secili_dec['p_i']})</span>
            </div>
            </div>
            """)

            dec_rows = "".join(
                f"<tr class='{'row-hi' if i == h_idx else ''}'>"
                f"<td><b>{z['sifreli_harf']} ({z['c_i']})</b></td>"
                f"<td style='color:#FEF08A;'>({z['a_i']}, {z['b_i']})</td>"
                f"<td style='color:#67E8F9;font-weight:800;'>{z['a_i']}<sup>−1</sup> ≡ {z['a_ters']}</td>"
                f"<td>{z['a_ters']}·({z['c_i']} − {z['b_i']}) = {z['ham_carpim']} ≡ {z['p_i']}</td>"
                f"<td style='color:#6EE7B7;font-weight:800;'>{z['cozulen_harf']} ({z['p_i']})</td></tr>"
                for i, z in enumerate(dec_iz)
            )
            render_html(f"""
            <div class="pro-table-wrap">
            <table class="pro-table">
            <thead>
            <tr><th>Şifreli (c<sub>i</sub>)</th><th>(a<sub>i</sub>, b<sub>i</sub>)</th><th>a<sub>i</sub><sup>−1</sup> (mod 29)</th><th>Çözüm İşlemi (mod 29)</th><th>Açık Harf (p<sub>i</sub>)</th></tr>
            </thead>
            <tbody>{dec_rows}</tbody>
            </table>
            </div>
            """)

            with st.expander("📋 ℤ₂₉ Asal Cismi Tam Çarpımsal Ters Tablosu (1..28)", expanded=False):
                inv_chips = "".join(
                    f'<span class="pill pill-cyan" style="margin:3px;">{item["a"]}<sup>−1</sup> ≡ {item["a_ters"]}</span>'
                    for item in mod29_ters_tablosu()
                )
                render_html(f'<div style="display:flex;flex-wrap:wrap;gap:4px;padding:6px 0;">{inv_chips}</div>')

            acik_saf = "".join(z["acik_harf"] for z in enc_iz)
            if cozulen_iz_metin == acik_saf:
                st.success(f"✓ Doğrulanan Dönüşüm Zinciri (%100 Hatasız): **{acik_saf}** → **{sifreli_iz_metin}** → **{cozulen_iz_metin}**")

        # Alt aşama geçiş butonları
        st.divider()
        prev_c, mid_c, next_c = st.columns([1.4, 2.2, 1.4])
        if aktif_asama > 1:
            prev_c.button(
                f"◀ Önceki Aşama ({aktif_asama - 1}/4)",
                width="stretch",
                on_click=asama_sec,
                args=(aktif_asama - 1,),
                key="btn_prev_stage",
            )
        mid_c.markdown(
            f"<div style='text-align:center;padding-top:10px;color:#94A3B8;font-weight:700;'>Aşama {aktif_asama} / 4</div>",
            unsafe_allow_html=True,
        )
        if aktif_asama < 4:
            next_c.button(
                f"Sonraki Aşama ({aktif_asama + 1}/4) ▶",
                type="primary",
                width="stretch",
                on_click=asama_sec,
                args=(aktif_asama + 1,),
                key="btn_next_stage",
            )


# =============================================================================
# SAYFA 3: KRİPTANALİZ & GÜVENLİK TESTLERİ
# =============================================================================

elif aktif_sayfa == "test":
    from kriptanaliz import kriptanaliz_sayfasini_ciz
    kriptanaliz_sayfasini_ciz(motor)
