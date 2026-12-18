import streamlit as st
import streamlit.components.v1 as components


def tema_uygula() -> None:
    """LFSR Tabanlı Afin Şifreleme uygulaması için modern koyu siber-mavi tasarım sistemi."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap');

        :root {
            --bg-void: #050914;
            --line-subtle: rgba(148, 163, 184, 0.18);
            --cyan: #22D3EE;
            --sky: #38BDF8;
            --indigo: #818CF8;
            --emerald: #34D399;
            --amber: #FBBF24;
            --rose: #FB7185;
            --ink-1: #F8FAFC;
            --ink-2: #CBD5E1;
            --ink-3: #94A3B8;
        }

        @keyframes flowDash {
            to { stroke-dashoffset: -28; }
        }

        html, body, .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
            background: #050914 !important;
            color: var(--ink-1) !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 16px !important;
            -webkit-font-smoothing: antialiased;
        }

        [data-testid="stMain"], section.main {
            background-color: #050914 !important;
            background-image:
                radial-gradient(900px circle at 16% 0%, rgba(14, 165, 233, 0.16), transparent 55%),
                radial-gradient(820px circle at 86% 0%, rgba(99, 102, 241, 0.14), transparent 52%),
                linear-gradient(rgba(56, 189, 248, 0.055) 1px, transparent 1px),
                linear-gradient(90deg, rgba(56, 189, 248, 0.055) 1px, transparent 1px) !important;
            background-size: 100% 700px, 100% 700px, 46px 46px, 46px 46px !important;
            background-repeat: no-repeat, no-repeat, repeat, repeat !important;
        }

        h1, h2, h3, h4, h5, .step-title {
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            color: #FFFFFF !important;
            font-weight: 800 !important;
            letter-spacing: -0.02em !important;
        }

        p, li, span, label, .stMarkdown {
            color: #E2E8F0;
            line-height: 1.6;
        }

        .block-container {
            padding-top: 2.1rem !important;
            padding-bottom: 3.2rem !important;
            max-width: 1380px !important;
        }

        body:not(.lfsr-fs-active) [data-testid="stHeader"] {
            background: rgba(5, 9, 20, 0.72) !important;
            backdrop-filter: blur(14px) !important;
            border-bottom: 1px solid rgba(148, 163, 184, 0.12) !important;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0A1328 0%, #050914 100%) !important;
            border-right: 1px solid rgba(56, 189, 248, 0.22) !important;
        }

        iframe[height="0"] {
            height: 0 !important;
            min-height: 0 !important;
            border: 0 !important;
            display: block !important;
        }

        [data-testid="stElementContainer"]:has(iframe[height="0"]),
        [data-testid="stElementContainer"]:has(.chip-bar-marker) {
            height: 0 !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        .mono, code, pre {
            font-family: 'JetBrains Mono', ui-monospace, monospace !important;
            font-variant-numeric: tabular-nums !important;
        }

        .mono {
            background: rgba(8, 47, 73, 0.65) !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            color: #67E8F9 !important;
            padding: 2px 7px !important;
            border-radius: 6px !important;
            font-size: 0.85em !important;
            font-weight: 700 !important;
        }

        sup, sub {
            font-size: 0.72em;
            line-height: 0;
            position: relative;
            vertical-align: baseline;
            font-weight: 700;
        }
        sup { top: -0.44em; }
        sub { bottom: -0.25em; }

        .stTextInput input, .stTextArea textarea {
            background: #081122 !important;
            border: 1.5px solid rgba(56, 189, 248, 0.34) !important;
            border-radius: 11px !important;
            color: #FFFFFF !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.93rem !important;
        }

        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: #22D3EE !important;
            box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.20) !important;
        }

        .stButton > button, .stDownloadButton > button {
            border-radius: 12px !important;
            font-weight: 700 !important;
            font-size: 0.89rem !important;
            padding: 0.62rem 1rem !important;
            transition: transform 0.16s ease, box-shadow 0.18s ease, border-color 0.18s ease !important;
        }

        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #0284C7 0%, #2563EB 55%, #4F46E5 100%) !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(103, 232, 249, 0.65) !important;
            box-shadow: 0 8px 22px -6px rgba(37, 99, 235, 0.65) !important;
        }

        .stButton > button[kind="primary"]:hover,
        .stButton > button[data-testid="stBaseButton-primary"]:hover {
            transform: translateY(-2px);
            border-color: #A5F3FC !important;
            box-shadow: 0 12px 28px -6px rgba(34, 211, 238, 0.55) !important;
        }

        .stButton > button[kind="secondary"],
        .stButton > button[data-testid="stBaseButton-secondary"],
        .stDownloadButton > button {
            background: linear-gradient(180deg, rgba(19, 31, 58, 0.90), rgba(11, 18, 35, 0.96)) !important;
            border: 1px solid rgba(148, 163, 184, 0.28) !important;
            color: #E2E8F0 !important;
        }

        .stButton > button[kind="secondary"]:hover,
        .stButton > button[data-testid="stBaseButton-secondary"]:hover,
        .stDownloadButton > button:hover {
            transform: translateY(-1.5px);
            border-color: #38BDF8 !important;
            color: #67E8F9 !important;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(160deg, rgba(16, 27, 50, 0.94), rgba(9, 15, 30, 0.96)) !important;
            border: 1px solid rgba(56, 189, 248, 0.24) !important;
            border-top: 2.5px solid #38BDF8 !important;
            border-radius: 14px !important;
            padding: 15px 18px !important;
        }

        [data-testid="stMetricLabel"] p {
            color: #94A3B8 !important;
            font-size: 0.78rem !important;
            font-weight: 800 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.06em !important;
        }

        [data-testid="stMetricValue"] {
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 1.55rem !important;
            font-weight: 800 !important;
            color: #FFFFFF !important;
        }

        .nav-bar-label {
            font-size: 0.76rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #67E8F9;
            margin: 2px 0 8px 2px;
        }

        .nav-divider {
            height: 2px;
            background: linear-gradient(90deg, rgba(34, 211, 238, 0.65), rgba(99, 102, 241, 0.45), transparent);
            border-radius: 999px;
            margin: 10px 0 18px 0;
        }

        .progress-track {
            width: 100%; height: 7px; background: rgba(30, 41, 59, 0.92);
            border-radius: 999px; overflow: hidden; margin: 8px 0 16px 0;
            border: 1px solid rgba(148, 163, 184, 0.2);
        }

        .progress-fill {
            height: 100%; background: linear-gradient(90deg, #06B6D4, #3B82F6, #818CF8);
            border-radius: 999px;
        }

        .step-frame-header {
            display: flex; align-items: center; justify-content: space-between;
            flex-wrap: wrap; gap: 10px;
            background: linear-gradient(95deg, var(--step-bg, rgba(34, 211, 238, 0.16)), rgba(13, 21, 40, 0.95));
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-left: 5px solid var(--step-color, #22D3EE);
            border-radius: 15px; padding: 14px 19px; margin: 12px 0 14px 0;
            box-shadow: 0 14px 30px -18px rgba(0, 0, 0, 0.85);
        }

        .step-badge {
            display: inline-flex; align-items: center;
            background: rgba(3, 7, 18, 0.78);
            color: var(--step-color, #22D3EE);
            border: 1px solid var(--step-color, #22D3EE);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.73rem; font-weight: 800;
            letter-spacing: 0.08em; text-transform: uppercase;
            padding: 4px 10px; border-radius: 999px; margin-right: 10px;
        }

        .step-title { font-size: 1.08rem; font-weight: 800; color: #FFFFFF; }
        .step-sub {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem; color: #CBD5E1; font-weight: 600;
            background: rgba(3, 7, 18, 0.45);
            border: 1px solid rgba(148, 163, 184, 0.16);
            padding: 4px 10px; border-radius: 999px;
        }

        .glass-card {
            background: linear-gradient(165deg, rgba(16, 26, 49, 0.88), rgba(8, 14, 28, 0.95));
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-radius: 16px; padding: 17px 20px; margin: 10px 0 14px 0;
            box-shadow: 0 16px 34px -20px rgba(0, 0, 0, 0.90);
        }

        .formula-callout {
            background: linear-gradient(95deg, rgba(14, 165, 233, 0.15), rgba(79, 70, 229, 0.10));
            border: 1px solid rgba(56, 189, 248, 0.26);
            border-left: 4px solid #22D3EE;
            border-radius: 12px;
            padding: 13px 17px; margin: 10px 0 14px 0;
            font-size: 0.92rem; color: #F1F5F9; line-height: 1.65;
        }

        .zoom-box {
            background: linear-gradient(155deg, #101D38 0%, #091224 100%);
            border: 1.5px solid var(--zc, #22D3EE);
            border-radius: 15px;
            padding: 16px 20px; margin: 10px 0 14px 0;
        }

        .zoom-title { font-size: 0.98rem; font-weight: 800; color: #FFFFFF; margin-bottom: 6px; }
        .zoom-rule { font-size: 0.85rem; color: #CBD5E1; margin-bottom: 10px; }

        .status-box {
            display: flex; align-items: center; gap: 9px;
            padding: 9px 12px; border-radius: 10px;
            font-size: 0.82rem; font-weight: 700; margin-top: 8px;
        }
        .status-ok { background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(52, 211, 153, 0.45); color: #A7F3D0; }
        .status-info { background: rgba(14, 165, 233, 0.14); border: 1px solid rgba(56, 189, 248, 0.45); color: #BAE6FD; }

        .pill {
            display: inline-flex; align-items: center; gap: 5px;
            padding: 4px 10px; border-radius: 999px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem; font-weight: 700; white-space: nowrap;
        }
        .pill-cyan { background: rgba(6, 182, 212, 0.16); color: #67E8F9; border: 1px solid rgba(34, 211, 238, 0.48); }
        .pill-emerald { background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border: 1px solid rgba(52, 211, 153, 0.48); }
        .pill-amber { background: rgba(245, 158, 11, 0.16); color: #FEF08A; border: 1px solid rgba(251, 191, 36, 0.48); }
        .pill-rose { background: rgba(244, 63, 94, 0.16); color: #FDA4AF; border: 1px solid rgba(251, 113, 133, 0.48); }
        .pill-indigo { background: rgba(129, 140, 248, 0.18); color: #E0E7FF; border: 1px solid rgba(129, 140, 248, 0.48); }

        .pro-table-wrap {
            overflow-x: auto; border-radius: 13px;
            border: 1px solid rgba(148, 163, 184, 0.22);
            background: #091224; margin: 10px 0 14px 0;
        }
        .pro-table {
            width: 100%; border-collapse: collapse;
            font-family: 'JetBrains Mono', monospace; font-size: 0.86rem;
        }
        .pro-table th {
            background: #142342; color: #BAE6FD;
            padding: 10px 10px; text-align: center; font-weight: 800;
            font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.06em;
            border-bottom: 1.5px solid rgba(56, 189, 248, 0.30);
        }
        .pro-table td {
            padding: 9px 8px; text-align: center; color: #F1F5F9;
            border-bottom: 1px solid rgba(148, 163, 184, 0.10);
        }
        .pro-table tbody tr:last-child td { border-bottom: none; }
        .pro-table tbody tr:hover td { background: rgba(34, 211, 238, 0.08); }
        .pro-table tr.row-hi td {
            background: rgba(34, 211, 238, 0.20) !important;
            color: #FFFFFF !important; font-weight: 800;
        }

        /* Z_29 Alfabe Kartları */
        .alpha-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(66px, 1fr));
            gap: 7px;
            margin-top: 8px;
        }
        .alpha-tile {
            background: rgba(15, 23, 42, 0.92);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 10px;
            padding: 8px 4px;
            text-align: center;
            font-family: 'JetBrains Mono', monospace;
        }
        .alpha-tile-hi {
            background: linear-gradient(145deg, rgba(8, 145, 178, 0.35), rgba(37, 99, 235, 0.32));
            border: 1.5px solid #22D3EE;
            box-shadow: 0 0 12px -4px rgba(34, 211, 238, 0.65);
        }
        .alpha-ch { font-size: 1.08rem; font-weight: 800; color: #FFFFFF; }
        .alpha-num { font-size: 0.76rem; font-weight: 700; color: #67E8F9; margin-top: 2px; }

        /* Sabit Buton Seçici Şeridi */
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .chip-bar-marker) {
            background: rgba(8, 14, 27, 0.90);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 14px;
            padding: 11px 14px 12px 14px;
            gap: 8px !important;
            margin-bottom: 10px;
        }
        .chip-bar-title {
            display: block; font-size: 0.78rem; font-weight: 800;
            letter-spacing: 0.06em; color: #93C5FD; text-transform: uppercase;
            padding-bottom: 4px;
        }

        .flow-line { stroke-dasharray: 8 6; animation: flowDash 1.1s linear infinite; }

        .arch-legend {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 8px; margin-top: 12px; padding-top: 10px;
            border-top: 1px solid rgba(148, 163, 184, 0.18);
            font-size: 0.82rem; color: #CBD5E1;
        }
        .arch-leg-item {
            background: rgba(8, 14, 27, 0.75);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 9px; padding: 7px 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    components.html(
        r"""
        <script>
        (function () {
            const pWin = window.parent;
            const pDoc = pWin.document;
            if (!pDoc || !pDoc.body) return;

            const ICON_ENTER = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';
            const ICON_EXIT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';

            let st = pDoc.getElementById('lfsr-fs-style');
            if (!st) {
                st = pDoc.createElement('style');
                st.id = 'lfsr-fs-style';
                pDoc.head.appendChild(st);
            }
            st.textContent = `
                #lfsr-fs-btn {
                    position: fixed; top: 62px; right: 14px; z-index: 999999;
                    width: 36px; height: 36px; border-radius: 10px;
                    border: 1px solid rgba(148, 163, 184, 0.30);
                    background: rgba(15, 23, 42, 0.76);
                    color: #CBD5E1; display: flex; align-items: center; justify-content: center;
                    cursor: pointer; padding: 0; opacity: 0.78;
                    transition: all 0.18s ease;
                }
                #lfsr-fs-btn:hover { opacity: 1; color: #67E8F9; border-color: #67E8F9; transform: scale(1.05); }
                body.lfsr-fs-active #lfsr-fs-btn { top: 12px; background: rgba(2, 132, 199, 0.35); color: #FFF; }
                body.lfsr-fs-active [data-testid="stToolbarActions"],
                body.lfsr-fs-active [data-testid="stAppDeployButton"],
                body.lfsr-fs-active [data-testid="stMainMenu"],
                body.lfsr-fs-active [data-testid="stDecoration"],
                body.lfsr-fs-active footer { display: none !important; }
                body.lfsr-fs-active .block-container { padding-top: 2.2rem !important; max-width: 100% !important; }
            `;

            function isNativeFs() {
                return !!(pDoc.fullscreenElement || pDoc.webkitFullscreenElement || pDoc.mozFullScreenElement);
            }
            function syncBtn(btn) {
                const active = isNativeFs() || pDoc.body.classList.contains('lfsr-fs-active');
                btn.innerHTML = active ? ICON_EXIT : ICON_ENTER;
                btn.title = active ? 'Tam ekrandan çık' : 'Tam ekran';
            }

            const oldBtn = pDoc.getElementById('lfsr-fs-btn');
            if (oldBtn) oldBtn.remove();
            const btn = pDoc.createElement('button');
            btn.id = 'lfsr-fs-btn';
            btn.type = 'button';
            pDoc.body.appendChild(btn);

            btn.addEventListener('click', function (e) {
                e.preventDefault();
                const root = pDoc.documentElement;
                const active = isNativeFs() || pDoc.body.classList.contains('lfsr-fs-active');
                if (active) {
                    pDoc.body.classList.remove('lfsr-fs-active');
                    if (isNativeFs() && pDoc.exitFullscreen) {
                        try { pDoc.exitFullscreen(); } catch (err) {}
                    }
                } else {
                    pDoc.body.classList.add('lfsr-fs-active');
                    if (root.requestFullscreen) {
                        try { root.requestFullscreen().catch(function(){}); } catch (err) {}
                    }
                }
                syncBtn(btn);
            });
            syncBtn(btn);
        })();
        </script>
        """,
        height=0,
    )
