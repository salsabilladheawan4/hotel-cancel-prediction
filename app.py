"""Aplikasi web prediksi risiko pembatalan pemesanan hotel (alat bantu keputusan).
Jalankan:  streamlit run app.py
Hanya memakai: streamlit, pandas, altair (sudah menjadi dependensi Streamlit).
"""
import datetime as dt
import json
import textwrap

import altair as alt
import pandas as pd
import streamlit as st

import inti

st.set_page_config(
    page_title='HotelGuard AI · Prediksi Pembatalan Hotel',
    page_icon='🏨',
    layout='wide',
    initial_sidebar_state='collapsed',
)

INK, SUB, MUTED = '#161616', '#686868', '#A19F9F'
BLUSH, TAUPE, TERRA, ESPRESSO = '#C7ACA1', '#A28778', '#986B54', '#593C28'
RISIKO = {
    'Rendah': dict(bg='#EEF6F1', fg='#245C3E', bar='#5E9C7B', border='#CBE3D4'),
    'Sedang': dict(bg='#FAF4E8', fg='#8A5A12', bar='#D1A24A', border='#EDE0C4'),
    'Tinggi': dict(bg='#FBF0EE', fg='#9B2C2C', bar='#C9605A', border='#F0CFCB'),
}

FONT_IMPORT = "@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');"

CSS = f"""
<style>
{FONT_IMPORT}

html, body, [class*="css"], .stApp {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: {INK};
}}
.stApp {{
    background:
        radial-gradient(680px circle at 6% 4%, rgba(199, 172, 161, 0.30), transparent 58%),
        radial-gradient(580px circle at 94% 16%, rgba(152, 107, 84, 0.18), transparent 60%),
        radial-gradient(520px circle at 50% 88%, rgba(162, 135, 120, 0.14), transparent 62%),
        #F4F4F5;
    background-size: 130% 130%;
    animation: ambientDrift 16s ease-in-out infinite alternate;
}}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 1.15rem; padding-bottom: 4rem; max-width: 1180px; }}
h1, h2, h3, h4 {{ letter-spacing: -0.025em; color: {INK}; }}

/* Hilangkan efek redup saat fragment/form berjalan */
[data-stale="true"] {{ opacity: 1 !important; transition: none !important; }}

@keyframes ambientDrift {{
    0%   {{ background-position: 0% 0%; }}
    100% {{ background-position: 100% 60%; }}
}}
@keyframes riseIn {{
    from {{ opacity: 0; transform: translateY(16px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes heroPop {{
    from {{ opacity: 0; transform: translateY(20px) scale(0.985); }}
    to   {{ opacity: 1; transform: translateY(0) scale(1); }}
}}
@keyframes barExpand {{
    from {{ transform: scaleX(0); }}
    to   {{ transform: scaleX(1); }}
}}
@keyframes pulseDot {{
    0%   {{ box-shadow: 0 0 0 0 rgba(36, 92, 62, 0.45); }}
    70%  {{ box-shadow: 0 0 0 8px rgba(36, 92, 62, 0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(36, 92, 62, 0); }}
}}
@keyframes stepPulse {{
    0%, 100% {{ transform: scale(1); box-shadow: 0 0 0 0 rgba(152, 107, 84, 0); }}
    35%      {{ transform: scale(1.08); box-shadow: 0 0 0 8px rgba(152, 107, 84, 0.24); }}
}}
@keyframes flowConnector {{
    0%   {{ background-position: 0% 50%; }}
    100% {{ background-position: 200% 50%; }}
}}
@keyframes tickerMove {{
    0%   {{ transform: translateX(0); }}
    100% {{ transform: translateX(-50%); }}
}}
@keyframes underlineSweep {{
    from {{ transform: scaleX(0); }}
    to   {{ transform: scaleX(1); }}
}}
@keyframes orbFloat {{
    0%, 100% {{ transform: translate(0px, 0px) scale(1); }}
    50%      {{ transform: translate(-14px, 10px) scale(1.08); }}
}}
@keyframes sheenLoop {{
    0%, 65% {{ transform: translateX(-140%) skewX(-20deg); }}
    100%    {{ transform: translateX(240%) skewX(-20deg); }}
}}

.rise {{ animation: riseIn 0.52s cubic-bezier(0.22, 1, 0.36, 1) both; }}
.hero-anim {{ animation: heroPop 0.65s cubic-bezier(0.22, 1, 0.36, 1) both; }}
.d1 {{ animation-delay: 0.08s; }}
.d2 {{ animation-delay: 0.16s; }}
.d3 {{ animation-delay: 0.24s; }}

/* Scroll-reveal terarah (aktif saat JS menambahkan .sr-ready pada body) */
.sr-ready .reveal-item {{
    opacity: 0;
    transform: translateY(34px) scale(0.96);
    transition: opacity 0.65s cubic-bezier(0.22, 1, 0.36, 1), transform 0.65s cubic-bezier(0.22, 1, 0.36, 1);
    will-change: opacity, transform;
}}
.sr-ready .reveal-left {{
    opacity: 0;
    transform: translateX(-44px) translateY(14px) scale(0.96);
}}
.sr-ready .reveal-right {{
    opacity: 0;
    transform: translateX(44px) translateY(14px) scale(0.96);
}}
.sr-ready .reveal-pop {{
    opacity: 0;
    transform: translateY(36px) scale(0.92);
}}
.sr-ready .reveal-item.is-visible,
.sr-ready .reveal-left.is-visible,
.sr-ready .reveal-right.is-visible,
.sr-ready .reveal-pop.is-visible {{
    opacity: 1;
    transform: translate3d(0, 0, 0) scale(1);
}}
.sr-ready .stagger-1 {{ transition-delay: 0.05s; }}
.sr-ready .stagger-2 {{ transition-delay: 0.14s; }}
.sr-ready .stagger-3 {{ transition-delay: 0.23s; }}
.sr-ready .stagger-4 {{ transition-delay: 0.32s; }}

/* Top Scroll Progress Indicator */
.scroll-progress-bar {{
    position: fixed;
    top: 0;
    left: 0;
    height: 3.5px;
    width: 0%;
    background: linear-gradient(90deg, {BLUSH}, {TERRA}, {ESPRESSO});
    z-index: 9999;
    transition: width 0.08s linear;
    pointer-events: none;
}}

/* Header Brand Bar */
.topbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 0.75rem;
}}
.nav-brand {{ display: flex; align-items: center; gap: 0.7rem; }}
.nav-logo {{
    width: 38px;
    height: 38px;
    border-radius: 12px;
    background: linear-gradient(135deg, {INK} 0%, {ESPRESSO} 100%);
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.95rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8px 18px -6px rgba(22, 22, 22, 0.35);
    transition: transform 0.25s ease;
}}
.nav-brand:hover .nav-logo {{ transform: rotate(-4deg) scale(1.04); }}
.nav-name {{ font-weight: 800; font-size: 1.05rem; color: {INK}; line-height: 1.1; }}
.nav-sub  {{ font-size: 0.74rem; color: {SUB}; }}
.status-pill {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 999px;
    padding: 0.34rem 0.88rem;
    font-size: 0.74rem;
    font-weight: 600;
    color: {INK};
    white-space: nowrap;
}}
.status-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #245C3E;
    animation: pulseDot 2.2s infinite;
    flex-shrink: 0;
}}

/* Tabs navigasi utama (0ms client-side switch) */
div[data-testid="stTabs"] [role="tablist"] {{
    background: #E7E7E8;
    border-radius: 999px;
    padding: 5px;
    gap: 6px;
    width: fit-content;
    border: 1px solid #DCDCE0;
    margin-bottom: 0.4rem;
}}
div[data-testid="stTabs"] [role="tab"] {{
    border-radius: 999px !important;
    padding: 0.5rem 1.25rem !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    color: {SUB} !important;
    height: auto !important;
    transition: background 0.16s ease, color 0.16s ease, box-shadow 0.16s ease !important;
}}
div[data-testid="stTabs"] [role="tab"]:hover {{
    color: {INK} !important;
    background: rgba(255, 255, 255, 0.65) !important;
}}
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{
    background: {INK} !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(22, 22, 22, 0.18) !important;
}}
div[data-testid="stTabs"] [data-baseweb="tab-highlight"],
div[data-testid="stTabs"] [data-baseweb="tab-border"] {{
    display: none !important;
}}

/* Tombol HTML navigasi tab 0ms */
.hg-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; padding: 4px 0; }}
.hg-btn-p {{
    background: {INK}; color: #FFFFFF; border: 1px solid {INK}; border-radius: 999px;
    padding: 10px 22px; font-weight: 700; font-size: 14px; font-family: inherit;
    cursor: pointer; position: relative; overflow: hidden; transition: all 0.18s ease;
}}
.hg-btn-p::after {{
    content: ""; position: absolute; top: 0; left: 0; width: 45%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.24), transparent);
    animation: sheenLoop 3.6s ease-in-out infinite;
}}
.hg-btn-p:hover {{ background: {ESPRESSO}; border-color: {ESPRESSO}; transform: translateY(-2px); box-shadow: 0 10px 20px -8px rgba(89,60,40,0.45); }}
.hg-btn-s {{
    background: #FFFFFF; color: {INK}; border: 1px solid #DCDCE0; border-radius: 999px;
    padding: 10px 20px; font-weight: 600; font-size: 14px; font-family: inherit;
    cursor: pointer; transition: all 0.18s ease;
}}
.hg-btn-s:hover {{ background: #F8F3F0; border-color: {TAUPE}; color: {ESPRESSO}; transform: translateY(-1px); }}
.espresso-cta {{
    background: linear-gradient(135deg, #161616 0%, #3A261A 58%, #593C28 100%);
    border-radius: 26px; padding: 38px 32px; color: #FFFFFF; text-align: center;
    position: relative; overflow: hidden; box-shadow: 0 24px 48px -24px rgba(22,22,22,0.5);
    margin-top: 1.2rem;
}}
.espresso-cta::before {{
    content: ""; position: absolute; top: -45%; right: -8%; width: 340px; height: 340px;
    background: radial-gradient(circle, rgba(199,172,161,0.28), transparent 70%);
    animation: orbFloat 8s ease-in-out infinite;
    pointer-events: none;
}}
.espresso-cta h2 {{ color: #FFFFFF; font-size: 30px; font-weight: 800; margin: 12px 0 8px; letter-spacing: -0.025em; }}
.espresso-cta p {{ color: #D8CFCB; max-width: 560px; margin: 0 auto 20px; font-size: 15px; line-height: 1.6; }}
.espresso-pill {{
    display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: 0.12em; color: #F3E8E2;
    border: 1px solid rgba(199,172,161,0.45); background: rgba(255,255,255,0.08);
    padding: 4px 14px; border-radius: 999px;
}}
.btn-light {{
    background: #FFFFFF; color: {INK}; border: 1px solid #FFFFFF; border-radius: 999px;
    padding: 10px 24px; font-weight: 700; font-size: 14px; font-family: inherit; cursor: pointer;
    position: relative; overflow: hidden; transition: all 0.2s ease;
}}
.btn-light::after {{
    content: ""; position: absolute; top: 0; left: 0; width: 45%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(152,107,84,0.22), transparent);
    animation: sheenLoop 3.8s ease-in-out infinite;
}}
.btn-light:hover {{ background: #F4ECE8; transform: translateY(-2px); box-shadow: 0 10px 24px -8px rgba(0,0,0,0.4); }}
.btn-ghost {{
    background: rgba(255,255,255,0.1); color: #FFFFFF; border: 1px solid rgba(255,255,255,0.34); border-radius: 999px;
    padding: 10px 22px; font-weight: 600; font-size: 14px; font-family: inherit; cursor: pointer; transition: all 0.2s ease;
}}
.btn-ghost:hover {{ background: rgba(255,255,255,0.2); transform: translateY(-2px); }}

/* Tombol Streamlit Form & Download */
div[data-testid="stFormSubmitButton"] button,
div[data-testid="stDownloadButton"] button {{
    background: {INK};
    color: #FFFFFF;
    border: 1px solid {INK};
    border-radius: 999px;
    padding: 0.58rem 1.35rem;
    font-weight: 700;
    font-size: 0.88rem;
    transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
}}
div[data-testid="stFormSubmitButton"] button:hover,
div[data-testid="stDownloadButton"] button:hover {{
    background: {ESPRESSO};
    border-color: {ESPRESSO};
    color: #FFFFFF;
    transform: translateY(-2px);
    box-shadow: 0 12px 24px -10px rgba(89, 60, 40, 0.48);
}}
div[data-testid="stFormSubmitButton"] button p,
div[data-testid="stDownloadButton"] button p {{
    color: #FFFFFF;
}}

/* Split Editorial Hero */
.eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.71rem;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: {ESPRESSO};
    background: #F1E9E5;
    border: 1px solid {BLUSH};
    padding: 0.34rem 0.85rem;
    border-radius: 999px;
}}
.eyebrow-dot {{ width: 6px; height: 6px; border-radius: 50%; background: {TERRA}; }}
.split-title {{
    font-size: 2.85rem;
    font-weight: 800;
    line-height: 1.07;
    letter-spacing: -0.03em;
    margin: 0.9rem 0 0.75rem;
    color: {INK};
}}
.split-title em {{
    font-family: 'Instrument Serif', Georgia, serif;
    font-style: italic;
    font-weight: 400;
    font-size: 3.15rem;
    color: {TERRA};
    position: relative;
    display: inline-block;
}}
.split-title em::after {{
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    bottom: 4px;
    height: 3px;
    border-radius: 999px;
    background: linear-gradient(90deg, {BLUSH}, {TERRA});
    transform-origin: left;
    animation: underlineSweep 0.9s cubic-bezier(0.22, 1, 0.36, 1) 0.25s both;
}}
/* Editorial Ticker Strip */
.ticker-wrap {{
    margin: 1.3rem 0 0.2rem;
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 999px;
    padding: 0.58rem 0;
    overflow: hidden;
    position: relative;
}}
.ticker-wrap::before, .ticker-wrap::after {{
    content: "";
    position: absolute;
    top: 0; bottom: 0; width: 56px; z-index: 2; pointer-events: none;
}}
.ticker-wrap::before {{ left: 0; background: linear-gradient(90deg, #FFFFFF, transparent); }}
.ticker-wrap::after  {{ right: 0; background: linear-gradient(270deg, #FFFFFF, transparent); }}
.ticker-track {{
    display: flex;
    width: max-content;
    animation: tickerMove 26s linear infinite;
}}
.ticker-wrap:hover .ticker-track {{ animation-play-state: paused; }}
.ticker-item {{
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.11em;
    color: {SUB};
    padding: 0 1.25rem;
    white-space: nowrap;
}}
.ticker-item b {{ color: {TERRA}; }}
.split-sub {{
    font-size: 1rem;
    color: {SUB};
    line-height: 1.65;
    max-width: 560px;
    margin: 0 0 0.65rem;
}}
.trust-strip {{ display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.35rem; }}
.trust-chip {{
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 12px;
    padding: 0.45rem 0.85rem;
    font-size: 0.8rem;
    color: {SUB};
    font-weight: 600;
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.22s ease, box-shadow 0.22s ease;
}}
.trust-chip:hover {{
    transform: translateY(-4px) scale(1.04);
    border-color: {TERRA};
    box-shadow: 0 12px 24px -14px rgba(89, 60, 40, 0.3);
}}
.trust-chip b {{ color: {INK}; font-variant-numeric: tabular-nums; }}

/* Section Headers */
.sec-head {{
    margin: 2.3rem 0 1.15rem;
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 0.75rem;
}}
.sec-head h2 {{ font-size: 1.78rem; font-weight: 800; margin: 0.35rem 0 0; }}
.sec-head p  {{ color: {SUB}; font-size: 0.92rem; margin: 0; max-width: 460px; }}

/* Cards, 3D Hover Pop-Out & Cursor Spotlight */
.card {{
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 20px;
    padding: 1.4rem 1.5rem;
    box-shadow: 0 1px 2px rgba(22,22,22,0.04), 0 12px 28px -22px rgba(22,22,22,0.16);
    height: 100%;
    min-height: 138px;
    position: relative;
    overflow: hidden;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.28s ease, border-color 0.28s ease;
}}
.card::before {{
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(340px circle at var(--mx, 50%) var(--my, 50%), rgba(199, 172, 161, 0.26), transparent 65%);
    opacity: 0;
    transition: opacity 0.25s ease;
    pointer-events: none;
}}
.card:hover {{
    transform: translateY(-9px) scale(1.022);
    border-color: {TERRA};
    box-shadow: 0 26px 50px -18px rgba(89, 60, 40, 0.3), 0 0 0 1px rgba(152, 107, 84, 0.22);
}}
.card:hover::before {{ opacity: 1; }}
.card:hover .step-badge {{
    transform: scale(1.18) rotate(-8deg);
    background: {TERRA};
    box-shadow: 0 8px 18px -4px rgba(152, 107, 84, 0.5);
}}
.sig-row {{
    margin-bottom: 0.85rem;
    padding: 0.35rem 0.5rem;
    border-radius: 10px;
    transition: background 0.2s ease, transform 0.2s ease;
}}
.sig-row:hover {{ background: #FAF6F3; transform: translateX(5px); }}
.sig-row:hover .sig-val {{ transform: scale(1.08); display: inline-block; }}
.sig-row:last-child {{ margin-bottom: 0; }}
.sig-top {{
    display: flex;
    justify-content: space-between;
    font-size: 0.84rem;
    font-weight: 600;
    margin-bottom: 0.32rem;
    color: {INK};
}}
.sig-val {{ font-variant-numeric: tabular-nums; color: {TERRA}; font-weight: 700; transition: transform 0.2s ease; }}
.sig-track {{ height: 8px; background: #F0EFEF; border-radius: 999px; overflow: hidden; }}
.sig-fill {{
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, {BLUSH} 0%, {TERRA} 60%, {ESPRESSO} 100%);
    transform-origin: left;
    animation: barExpand 1s cubic-bezier(0.22, 1, 0.36, 1) both;
}}
.sr-ready .card:not(.is-visible) .sig-fill {{
    transform: scaleX(0);
    animation: none;
}}
.sr-ready .card.is-visible .sig-fill {{
    animation: barExpand 1.05s cubic-bezier(0.22, 1, 0.36, 1) both;
}}

.insight-card {{
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-left: 4px solid {TERRA};
    border-radius: 16px;
    padding: 1.05rem 1.2rem;
    margin-bottom: 0.75rem;
    position: relative;
    overflow: hidden;
    transition: transform 0.26s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.26s ease, border-color 0.26s ease;
}}
.insight-card::before {{
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(280px circle at var(--mx, 50%) var(--my, 50%), rgba(199, 172, 161, 0.22), transparent 65%);
    opacity: 0;
    transition: opacity 0.22s ease;
    pointer-events: none;
}}
.insight-card:hover {{
    transform: translateX(10px) translateY(-4px) scale(1.022);
    border-color: {BLUSH};
    border-left: 6px solid {INK};
    box-shadow: 0 20px 38px -18px rgba(89, 60, 40, 0.26);
}}
.insight-card:hover::before {{ opacity: 1; }}
.insight-card:last-child {{ margin-bottom: 0; }}
.insight-t {{ font-weight: 700; font-size: 0.96rem; color: {INK}; margin-bottom: 0.2rem; }}
.insight-d {{ font-size: 0.85rem; color: {SUB}; line-height: 1.5; margin: 0; }}

/* Wave stagger untuk kartu pipeline di desktop agar tidak flat lurus */
@media (min-width: 900px) {{
    .pipe-wave-even {{ margin-top: 16px; }}
}}

/* Flow Stepper Connector */
.flow-line {{
    height: 4px;
    border-radius: 999px;
    background: linear-gradient(90deg, {BLUSH}, {TERRA}, {ESPRESSO}, {BLUSH});
    background-size: 200% 100%;
    animation: flowConnector 4s linear infinite;
    margin: 0.5rem 0 1rem;
}}
.step-badge {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: {INK};
    color: #FFFFFF;
    font-size: 0.78rem;
    font-weight: 700;
    margin-bottom: 0.7rem;
    animation: stepPulse 3.6s ease-in-out infinite;
}}
.step-b1 {{ animation-delay: 0s; }}
.step-b2 {{ animation-delay: 0.9s; }}
.step-b3 {{ animation-delay: 1.8s; }}
.step-b4 {{ animation-delay: 2.7s; }}

/* Bordered chart card wrapper */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-marker),
div[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .chart-card-marker),
div[data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .chart-card-marker) {{
    background: #FFFFFF !important;
    border: 1px solid #E2E2E4 !important;
    border-radius: 20px !important;
    padding: 1.15rem 1.3rem 0.7rem !important;
    box-shadow: 0 1px 2px rgba(22,22,22,0.04), 0 12px 28px -22px rgba(22,22,22,0.16) !important;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.28s ease, border-color 0.28s ease !important;
}}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-marker):hover,
div[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .chart-card-marker):hover,
div[data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .chart-card-marker):hover {{
    transform: translateY(-7px) scale(1.012) !important;
    border-color: {TERRA} !important;
    box-shadow: 0 24px 44px -18px rgba(89, 60, 40, 0.24) !important;
}}

.lp-footer {{
    border-top: 1px solid #E2E2E4;
    margin-top: 2rem;
    padding-top: 1.3rem;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0.8rem;
    font-size: 0.82rem;
    color: {SUB};
}}

/* Sub-page Hero & Diagnostic Widgets */
.hero {{
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 22px;
    padding: 1.85rem 2.2rem;
    box-shadow: 0 1px 2px rgba(22,22,22,.04), 0 12px 32px -18px rgba(22,22,22,.12);
    margin: 0.35rem 0 1.4rem;
}}
.hero h1 {{ font-size: 2.15rem; font-weight: 800; line-height: 1.15; margin: 0.85rem 0 0.5rem; }}
.hero p {{ color: {SUB}; font-size: 0.96rem; max-width: 720px; line-height: 1.6; margin: 0; }}
.sec {{ display: flex; align-items: center; gap: .6rem; margin: 1.1rem 0 .4rem; }}
.sec .n {{ width: 26px; height: 26px; border-radius: 50%; background: {INK}; color: #fff; font-size: .78rem;
          font-weight: 700; display: inline-flex; align-items: center; justify-content: center; }}
.sec .t {{ font-weight: 700; font-size: 1.02rem; }}
.sec .d {{ color: {MUTED}; font-size: .82rem; margin-left: auto; }}
.label {{ font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: {MUTED}; }}
.kpi {{ font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; line-height: 1.15; margin-top: .35rem; }}
.kpi-sub {{ color: {SUB}; font-size: .82rem; margin-top: .3rem; line-height: 1.4; }}
.step-n {{ font-size: .75rem; font-weight: 700; color: {TERRA}; letter-spacing: .1em; }}
.step-t {{ font-weight: 700; font-size: 1.05rem; margin: .3rem 0; }}

div[data-testid="stForm"] {{
    background: #FFFFFF;
    border: 1px solid #E2E2E4;
    border-radius: 20px;
    padding: 1.6rem 1.8rem;
    box-shadow: 0 1px 2px rgba(22,22,22,.04), 0 12px 32px -20px rgba(22,22,22,.14);
}}
div[data-testid="stExpander"] {{ border: 1px solid #E2E2E4; border-radius: 14px; background: #FAFAFA; }}
div[data-testid="stExpander"] summary {{ font-weight: 600; }}

.score {{ font-size: 4.1rem; font-weight: 800; letter-spacing: -0.04em; line-height: 1; font-variant-numeric: tabular-nums; }}
.badge {{ display: inline-block; font-weight: 700; font-size: .85rem; padding: .35rem .95rem; border-radius: 999px; }}
.track {{ height: 10px; background: #EDEDEE; border-radius: 999px; overflow: hidden; margin: 1.1rem 0 .4rem; }}
.fill {{ height: 100%; border-radius: 999px; animation: barExpand .65s cubic-bezier(.22,1,.36,1) both; transform-origin: left; }}
.scale {{ display: flex; justify-content: space-between; color: {MUTED}; font-size: .72rem; font-weight: 600; }}
.tip {{ display: flex; gap: .8rem; padding: .75rem 0; border-bottom: 1px solid #EFEFF0; font-size: .92rem; line-height: 1.5; }}
.tip:last-child {{ border-bottom: none; }}
.tip .dot {{ flex: 0 0 22px; height: 22px; border-radius: 50%; background: #F1E9E5; color: {ESPRESSO}; font-size: .72rem;
            font-weight: 700; display: flex; align-items: center; justify-content: center; margin-top: 2px; }}
.note {{ background: #F8F3F0; border: 1px solid #E9DCD5; border-left: 3px solid {TERRA}; border-radius: 12px;
        padding: .75rem 1rem; font-size: .86rem; color: {ESPRESSO}; margin-top: .6rem; line-height: 1.5; }}
.disc {{ color: {MUTED}; font-size: .78rem; margin-top: 1rem; line-height: 1.5; }}
.lim {{ display: flex; gap: .7rem; padding: .6rem 0; font-size: .9rem; color: {INK}; line-height: 1.5; }}
.lim span.b {{ color: {TERRA}; font-weight: 800; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

NAMA_FITUR_ID = {
    'lead_time': 'Jarak pesan ke datang (lead_time)',
    'country_group_PRT': 'Asal negara: Portugal (PRT)',
    'required_car_parking_spaces': 'Kebutuhan parkir mobil',
    'total_of_special_requests': 'Jumlah permintaan khusus',
    'market_segment_Online TA': 'Segmen: Online TA',
    'adr': 'Tarif per malam (ADR)',
}


@st.cache_resource
def muat():
    model_loaded, meta_loaded = inti.muat_model()
    if hasattr(model_loaded, 'named_steps') and 'rf' in model_loaded.named_steps:
        model_loaded.named_steps['rf'].n_jobs = 1
    return model_loaded, meta_loaded


model, meta = muat()
mu = meta['metrik_uji']


def rp(x):
    return '{:,}'.format(int(x)).replace(',', '.')


def desimal(x, n=2):
    return ('{:.%df}' % n).format(x).replace('.', ',')


def kartu_kpi(label, nilai, sub='', delay=''):
    return ('<div class="card rise {}"><div class="label">{}</div><div class="kpi">{}</div>'
            '<div class="kpi-sub">{}</div></div>').format(delay, label, nilai, sub)


def seksi(no, judul, ket=''):
    st.markdown('<div class="sec"><span class="n">{}</span><span class="t">{}</span>'
                '<span class="d">{}</span></div>'.format(no, judul, ket), unsafe_allow_html=True)


def tema_altair(ch):
    return (ch.configure(background='#FFFFFF')
              .configure_view(strokeWidth=0, fill='#FFFFFF')
              .configure_axis(labelColor=SUB, titleColor=SUB, gridColor='#EDEDEE', domainColor='#E2E2E4',
                              labelFont='Plus Jakarta Sans', titleFont='Plus Jakarta Sans')
              .configure_legend(labelColor=SUB, titleColor=SUB))


def tab_switcher_component(buttons_html):
    """Tombol navigasi tab 0ms langsung di DOM utama via st.html."""
    st.html(
        f'<div class="hg-row">{buttons_html}</div>'
        '<script>'
        '(function(){'
        '  document.querySelectorAll(".js-hg-tab").forEach(function(btn){'
        '    if(btn.dataset.hgBound) return;'
        '    btn.dataset.hgBound="1";'
        '    btn.addEventListener("click",function(){'
        '      var idx=parseInt(btn.getAttribute("data-tab"),10);'
        '      var tabs=document.querySelectorAll("div[data-testid=\'stTabs\'] [role=\'tab\']");'
        '      if(tabs[idx]){tabs[idx].click();window.scrollTo({top:0,behavior:"smooth"});}'
        '    });'
        '  });'
        '})();'
        '</script>',
        unsafe_allow_javascript=True,
    )


@st.cache_data
def buat_chart_kalibrasi_lp(kalibrasi_detail):
    kal_df = pd.DataFrame(kalibrasi_detail)
    kal_df['kisaran'] = kal_df['dari'].map('{:.1f}'.format) + '–' + kal_df['sampai'].map('{:.1f}'.format)
    kal_df['ideal'] = (kal_df['dari'] + kal_df['sampai']) / 2 * 100
    dasar_lp = alt.Chart(kal_df).encode(x=alt.X('kisaran:N', sort=None, title='Kisaran skor model', axis=alt.Axis(labelAngle=-30)))
    area_lp = dasar_lp.mark_area(
        line={'color': TERRA, 'strokeWidth': 3},
        color=alt.Gradient(
            gradient='linear',
            stops=[alt.GradientStop(color='rgba(152,107,84,0.34)', offset=0),
                   alt.GradientStop(color='rgba(152,107,84,0.03)', offset=1)],
            x1=1, x2=1, y1=1, y2=0,
        ),
        point=alt.OverlayMarkDef(color=ESPRESSO, filled=True, size=55),
    ).encode(
        y=alt.Y('persen_batal:Q', title='Batal aktual (%)', scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip('kisaran:N', title='Skor'), alt.Tooltip('persen_batal:Q', format='.1f', title='% batal'), alt.Tooltip('jumlah:Q', title='Sampel')],
    )
    ideal_lp = dasar_lp.mark_line(color=INK, strokeDash=[5, 4]).encode(y='ideal:Q')
    return tema_altair((area_lp + ideal_lp).properties(height=285))


@st.cache_data
def buat_charts_tentang_model(kalibrasi_detail, fitur_penting):
    kal_df = pd.DataFrame(kalibrasi_detail)
    kal_df['kisaran'] = kal_df['dari'].map('{:.1f}'.format) + '–' + kal_df['sampai'].map('{:.1f}'.format)
    kal_df['ideal'] = (kal_df['dari'] + kal_df['sampai']) / 2 * 100
    dasar_cal = alt.Chart(kal_df).encode(x=alt.X('kisaran:N', sort=None, title='Kisaran skor model', axis=alt.Axis(labelAngle=-40)))
    batang = dasar_cal.mark_bar(color=TERRA, cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
        y=alt.Y('persen_batal:Q', title='Batal sebenarnya (%)', scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip('kisaran:N', title='Skor'), alt.Tooltip('persen_batal:Q', format='.1f', title='% batal'), alt.Tooltip('jumlah:Q', title='Jumlah')],
    )
    garis = dasar_cal.mark_line(color=INK, strokeDash=[5, 4], point=alt.OverlayMarkDef(color=INK)).encode(y='ideal:Q')
    chart_cal = tema_altair((batang + garis).properties(height=340))

    fp = pd.DataFrame(fitur_penting)
    fp['persen'] = fp['nilai'] * 100
    dasar_fp = alt.Chart(fp).encode(y=alt.Y('fitur:N', sort='-x', title=None, axis=alt.Axis(labelLimit=260, labelOverlap=False)))
    bar_fp = dasar_fp.mark_bar(color=TAUPE, cornerRadiusTopRight=5, cornerRadiusBottomRight=5).encode(
        x=alt.X('persen:Q', scale=alt.Scale(domain=[0, 18]), title='Kepentingan relatif (%)'),
        tooltip=['fitur', alt.Tooltip('persen:Q', format='.2f')],
    )
    teks_fp = dasar_fp.mark_text(align='left', dx=4, color=INK, fontSize=11).encode(
        x='persen:Q', text=alt.Text('persen:Q', format='.1f'),
    )
    chart_fp = tema_altair((bar_fp + teks_fp).properties(height=420))
    return chart_cal, chart_fp


# ------------------------------------------------------------------ TOP BRAND BAR + TABS
st.markdown(
    '<div class="topbar">'
    '<div class="nav-brand">'
    '<div class="nav-logo">HG</div>'
    '<div><div class="nav-name">HotelGuard AI</div>'
    '<div class="nav-sub">Hospitality Risk Concierge</div></div>'
    '</div>'
    '<div class="status-pill"><span class="status-dot"></span><span>Random Forest Aktif</span></div>'
    '</div>',
    unsafe_allow_html=True,
)

pesan_versi = inti.peringatan_versi(meta)
if pesan_versi:
    st.warning(pesan_versi)

tab_beranda, tab_prediksi, tab_csv, tab_model = st.tabs([
    'Beranda',
    'Prediksi',
    'Prediksi CSV',
    'Tentang Model',
])


# ================================================================== TAB 1: BERANDA (0ms CLIENT-SIDE INTERACTIONS)
with tab_beranda:
    kal_map = {k['label']: k for k in meta['kalibrasi']}

    skenario_json = json.dumps({
        'Rendah': {
            'pct': 12, 'label': 'Rendah', 'kal': round(kal_map['Rendah']['persen_batal']),
            'hotel': 'Resort Hotel · Direct', 'meta': 'Lead 5 hr · 2 Mlm · Tamu Tetap',
            'tags': ['Lead time singkat', 'Ada parkir mobil', '2 permintaan khusus'],
            'bg': RISIKO['Rendah']['bg'], 'fg': RISIKO['Rendah']['fg'],
            'bar': RISIKO['Rendah']['bar'], 'border': RISIKO['Rendah']['border'],
        },
        'Sedang': {
            'pct': 51, 'label': 'Sedang', 'kal': round(kal_map['Sedang']['persen_batal']),
            'hotel': 'Resort Hotel · Online TA', 'meta': 'Lead 30 hr · 3 Mlm · €120/mlm',
            'tags': ['Lead time menengah', 'Tanpa parkir', '1 permintaan khusus'],
            'bg': RISIKO['Sedang']['bg'], 'fg': RISIKO['Sedang']['fg'],
            'bar': RISIKO['Sedang']['bar'], 'border': RISIKO['Sedang']['border'],
        },
        'Tinggi': {
            'pct': 88, 'label': 'Tinggi', 'kal': round(kal_map['Tinggi']['persen_batal']),
            'hotel': 'City Hotel · Online TA', 'meta': 'Lead 180 hr · 4 Mlm · Riwayat Batal',
            'tags': ['Lead time 180 hari', 'Riwayat pembatalan', '0 permintaan khusus'],
            'bg': RISIKO['Tinggi']['bg'], 'fg': RISIKO['Tinggi']['fg'],
            'bar': RISIKO['Tinggi']['bar'], 'border': RISIKO['Tinggi']['border'],
        },
    }, ensure_ascii=False)

    playbook_json = json.dumps({
        'Rendah': {
            'title': 'Peluang Kehadiran Tinggi',
            'desc': 'Tamu pada kelompok skor ini cenderung stabil dan memiliki sinyal komitmen yang baik.',
            'rate': f"{desimal(kal_map['Rendah']['persen_batal'], 1)}%",
            'count': f"Dari {rp(kal_map['Rendah']['jumlah'])} pemesanan uji",
            'saran': inti.saran('Rendah'),
            'bg': RISIKO['Rendah']['bg'], 'fg': RISIKO['Rendah']['fg'],
            'bar': RISIKO['Rendah']['bar'], 'border': RISIKO['Rendah']['border'],
        },
        'Sedang': {
            'title': 'Zona Pemantauan Aktif',
            'desc': 'Sebagian pemesanan tetap berpotensi berubah rencana mendekati tanggal kedatangan.',
            'rate': f"{desimal(kal_map['Sedang']['persen_batal'], 1)}%",
            'count': f"Dari {rp(kal_map['Sedang']['jumlah'])} pemesanan uji",
            'saran': inti.saran('Sedang'),
            'bg': RISIKO['Sedang']['bg'], 'fg': RISIKO['Sedang']['fg'],
            'bar': RISIKO['Sedang']['bar'], 'border': RISIKO['Sedang']['border'],
        },
        'Tinggi': {
            'title': 'Prioritas Konfirmasi Ulang',
            'desc': 'Kelompok ini menyumbang tingkat pembatalan aktual tertinggi pada data uji.',
            'rate': f"{desimal(kal_map['Tinggi']['persen_batal'], 1)}%",
            'count': f"Dari {rp(kal_map['Tinggi']['jumlah'])} pemesanan uji",
            'saran': inti.saran('Tinggi'),
            'bg': RISIKO['Tinggi']['bg'], 'fg': RISIKO['Tinggi']['fg'],
            'bar': RISIKO['Tinggi']['bar'], 'border': RISIKO['Tinggi']['border'],
        },
    }, ensure_ascii=False)

    # 1. Split Hero + Instant Client-Side Interactive Gauge Component
    hero_left, hero_right = st.columns([1.22, 1.0], gap='large', vertical_alignment='center')
    with hero_left:
        st.markdown(textwrap.dedent(f"""
<div class="hero-anim">
  <span class="eyebrow"><span class="eyebrow-dot"></span>HOSPITALITY RISK INTELLIGENCE</span>
  <h1 class="split-title">Antisipasi <em>Pembatalan</em><br>Sebelum Okupansi Terganggu.</h1>
  <p class="split-sub">
    Sistem pendukung keputusan berbasis Random Forest yang dilatih pada <b>{rp(meta['jumlah_data'])}</b> pemesanan bersih
    (Portugal, 2015–2017) untuk membantu tim reservasi memprioritaskan konfirmasi tamu secara terukur.
  </p>
</div>
""").strip(), unsafe_allow_html=True)

        tab_switcher_component(
            '<button type="button" class="hg-btn-p js-hg-tab" data-tab="1">Mulai Simulasi →</button>'
            '<button type="button" class="hg-btn-s js-hg-tab" data-tab="3">Evaluasi Model ›</button>'
        )

        st.markdown(textwrap.dedent(f"""
<div class="trust-strip">
  <div class="trust-chip">ROC-AUC <b>{desimal(mu['ROC-AUC'], 3)}</b></div>
  <div class="trust-chip">Recall Batal <b>{mu['Recall']*100:.1f}%</b></div>
  <div class="trust-chip">Data Uji <b>{rp(meta['jumlah_uji'])}</b></div>
</div>
""").strip(), unsafe_allow_html=True)

    with hero_right:
        w_init = RISIKO['Tinggi']
        init_kal = round(kal_map['Tinggi']['persen_batal'])
        offset_init = 251.327 * (1.0 - 0.88)
        hero_widget_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{FONT_IMPORT}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: transparent; font-family: 'Plus Jakarta Sans', sans-serif; color: {INK}; padding: 8px 4px 4px; overflow: hidden; }}
@keyframes gentleFloat {{ 0%,100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-5px); }} }}
@keyframes sweepIn {{ from {{ stroke-dashoffset: 251.327; }} to {{ stroke-dashoffset: {offset_init:.2f}; }} }}
@keyframes pulseRisk {{
    0% {{ box-shadow: 0 0 0 0 rgba(201,96,90,0.4); }}
    70% {{ box-shadow: 0 0 0 8px rgba(201,96,90,0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(201,96,90,0); }}
}}
.preview-card {{
    background: linear-gradient(165deg, #FFFFFF 0%, #FAF7F5 100%);
    border: 1px solid #E2E2E4; border-radius: 24px; padding: 20px 22px;
    box-shadow: 0 18px 38px -22px rgba(22,22,22,0.22), 0 1px 3px rgba(22,22,22,0.05);
    animation: gentleFloat 6s ease-in-out infinite;
    transition: transform 0.25s cubic-bezier(0.22,1,0.36,1), box-shadow 0.25s ease, border-color 0.25s ease;
    position: relative; overflow: hidden;
}}
.preview-card:hover {{
    animation-play-state: paused;
    transform: translateY(-6px) scale(1.018);
    border-color: {TERRA};
    box-shadow: 0 26px 48px -18px rgba(89,60,40,0.3);
}}
.preview-head {{
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding-bottom: 12px; border-bottom: 1px solid #EFECEB; margin-bottom: 14px;
}}
.preview-hotel {{ font-weight: 800; font-size: 15.5px; color: {INK}; white-space: nowrap; }}
.preview-meta  {{ font-size: 12px; color: {SUB}; margin-top: 3px; white-space: nowrap; }}
.preview-tag {{
    font-size: 11.5px; font-weight: 700; padding: 4px 11px; border-radius: 999px;
    white-space: nowrap; animation: pulseRisk 2.2s infinite;
}}
.gauge-svg {{ width: 185px; height: auto; display: block; margin: 0 auto; }}
.gauge-arc {{ transition: stroke-dashoffset 0.45s cubic-bezier(0.22,1,0.36,1), stroke 0.25s ease; animation: sweepIn 0.8s cubic-bezier(0.22,1,0.36,1); }}
.signal-pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }}
.signal-tag {{
    font-size: 11.5px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
    background: #F4EFEA; color: {ESPRESSO}; border: 1px solid #E7DAD3;
}}
.seg-switch {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 12px; }}
.seg-btn {{
    border-radius: 999px; padding: 8px 10px; font-weight: 600; font-size: 13px; font-family: inherit;
    cursor: pointer; border: 1px solid #DCDCE0; background: #FFFFFF; color: {INK}; transition: all 0.15s ease;
}}
.seg-btn:hover {{ background: #F8F3F0; border-color: {TAUPE}; color: {ESPRESSO}; }}
.seg-btn.active {{ background: {INK}; color: #FFFFFF; border-color: {INK}; box-shadow: 0 8px 16px -8px rgba(22,22,22,0.45); }}
</style></head>
<body>
<div class="preview-card">
  <div class="preview-head">
    <div>
      <div class="preview-hotel" id="p-hotel">City Hotel · Online TA</div>
      <div class="preview-meta" id="p-meta">Lead 180 hr · 4 Mlm · Riwayat Batal</div>
    </div>
    <span class="preview-tag" id="p-badge" style="background:{w_init['bg']};color:{w_init['fg']};border:1px solid {w_init['border']};">Risiko Tinggi</span>
  </div>
  <svg viewBox="0 0 200 116" class="gauge-svg">
    <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="#EDEAE8" stroke-width="15" stroke-linecap="round"/>
    <path id="p-arc" d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="{w_init['bar']}" stroke-width="15" stroke-linecap="round"
          class="gauge-arc" stroke-dasharray="251.327" stroke-dashoffset="{offset_init:.2f}"/>
    <text id="p-pct" x="100" y="84" text-anchor="middle" font-size="31" font-weight="800" fill="{INK}" font-family="Plus Jakarta Sans, sans-serif">88%</text>
    <text id="p-kal" x="100" y="103" text-anchor="middle" font-size="10.5" font-weight="600" fill="{SUB}" font-family="Plus Jakarta Sans, sans-serif">Kalibrasi uji: {init_kal}% batal</text>
  </svg>
  <div class="signal-pill-row" id="p-tags">
    <span class="signal-tag">Lead time 180 hari</span>
    <span class="signal-tag">Riwayat pembatalan</span>
    <span class="signal-tag">0 permintaan khusus</span>
  </div>
</div>
<div class="seg-switch">
  <button type="button" class="seg-btn" data-tier="Rendah">Rendah</button>
  <button type="button" class="seg-btn" data-tier="Sedang">Sedang</button>
  <button type="button" class="seg-btn active" data-tier="Tinggi">Tinggi</button>
</div>
<script>
var SKENARIO = {skenario_json};
var ARC_LEN = 251.327;
var currentPct = 88;
var animFrame = null;

function animateGaugeCount(targetPct) {{
    if (animFrame) cancelAnimationFrame(animFrame);
    var startPct = currentPct;
    var startTs = null;
    var dur = 420;
    var el = document.getElementById('p-pct');
    function step(ts) {{
        if (!startTs) startTs = ts;
        var p = Math.min((ts - startTs) / dur, 1);
        var eased = 1 - Math.pow(1 - p, 3);
        var val = Math.round(startPct + (targetPct - startPct) * eased);
        el.textContent = val + '%';
        if (p < 1) {{
            animFrame = requestAnimationFrame(step);
        }} else {{
            currentPct = targetPct;
        }}
    }}
    animFrame = requestAnimationFrame(step);
}}

document.querySelectorAll('.seg-btn').forEach(function(btn) {{
    btn.addEventListener('click', function() {{
        var key = btn.getAttribute('data-tier');
        var d = SKENARIO[key];
        if (!d) return;
        document.querySelectorAll('.seg-btn').forEach(function(b) {{ b.classList.remove('active'); }});
        btn.classList.add('active');
        document.getElementById('p-hotel').textContent = d.hotel;
        document.getElementById('p-meta').textContent = d.meta;
        var badge = document.getElementById('p-badge');
        badge.textContent = 'Risiko ' + d.label;
        badge.style.background = d.bg;
        badge.style.color = d.fg;
        badge.style.borderColor = d.border;
        var arc = document.getElementById('p-arc');
        arc.style.animation = 'none';
        arc.style.stroke = d.bar;
        arc.setAttribute('stroke-dashoffset', (ARC_LEN * (1 - d.pct / 100)).toFixed(2));
        animateGaugeCount(d.pct);
        document.getElementById('p-kal').textContent = 'Kalibrasi uji: ' + d.kal + '% batal';
        document.getElementById('p-tags').innerHTML = d.tags.map(function(t) {{
            return '<span class="signal-tag">' + t + '</span>';
        }}).join('');
    }});
}});
</script>
</body></html>"""
        st.iframe(hero_widget_html, height=372)

    # Ticker Strip bergerak halus di bawah Hero
    ticker_items = (
        f'<span class="ticker-item"><b>{rp(meta["jumlah_data"])}</b> DATA BERSIH ·</span>'
        f'<span class="ticker-item">ROC-AUC <b>{desimal(mu["ROC-AUC"], 3)}</b> ·</span>'
        f'<span class="ticker-item">RECALL BATAL <b>{mu["Recall"]*100:.1f}%</b> ·</span>'
        '<span class="ticker-item">RANDOM FOREST <b>200 POHON</b> ·</span>'
        f'<span class="ticker-item">KALIBRASI <b>{rp(meta["jumlah_uji"])}</b> DATA UJI ·</span>'
        '<span class="ticker-item">HOTEL BOOKING DEMAND <b>2015–2017</b> ·</span>'
    )
    st.markdown(f'<div class="ticker-wrap"><div class="ticker-track">{ticker_items}{ticker_items}</div></div>', unsafe_allow_html=True)

    # 2. Signal Bars & Insights (Directional Scroll Reveal)
    st.markdown(textwrap.dedent("""
<div class="sec-head reveal-item reveal-left">
  <div>
    <span class="eyebrow"><span class="eyebrow-dot"></span>SINYAL DATA HISTORIS</span>
    <h2>Faktor Utama Penentu Risiko Pembatalan</h2>
  </div>
  <p>Kontribusi relatif fitur teratas pada pipeline Random Forest beserta konteks operasionalnya.</p>
</div>
""").strip(), unsafe_allow_html=True)

    sig_left, sig_right = st.columns([1.15, 1], gap='large')
    with sig_left:
        top6 = meta['fitur_penting'][:6]
        max_v = max(f['nilai'] for f in top6)
        bars_html = []
        for idx, f in enumerate(top6):
            pct_val = f['nilai'] * 100
            width_pct = (f['nilai'] / max_v) * 100
            nama = NAMA_FITUR_ID.get(f['fitur'], f['fitur'])
            bars_html.append(
                f'<div class="sig-row">'
                f'<div class="sig-top"><span>{nama}</span><span class="sig-val">{pct_val:.1f}%</span></div>'
                f'<div class="sig-track"><div class="sig-fill" style="width:{width_pct:.1f}%;animation-delay:{0.08*idx:.2f}s;"></div></div>'
                f'</div>'
            )
        st.markdown('<div class="card reveal-item reveal-left"><div class="label" style="margin-bottom:0.85rem;">Top 6 Fitur Paling Sering Dipakai Model</div>' + ''.join(bars_html) + '</div>', unsafe_allow_html=True)

    with sig_right:
        st.markdown(textwrap.dedent("""
<div>
  <div class="insight-card reveal-item reveal-right stagger-1">
    <div class="insight-t">1. Efek Jarak Pemesanan (Lead Time)</div>
    <p class="insight-d">Pemesanan yang dibuat jauh hari sebelum kedatangan memberi peluang perubahan rencana lebih besar dibanding pemesanan mendekati hari-H.</p>
  </div>
  <div class="insight-card reveal-item reveal-right stagger-2">
    <div class="insight-t">2. Sinyal Komitmen Tamu</div>
    <p class="insight-d">Tamu yang meminta tempat parkir atau permintaan khusus cenderung memiliki niat menginap yang lebih pasti.</p>
  </div>
  <div class="insight-card reveal-item reveal-right stagger-3">
    <div class="insight-t">3. Peringatan Anomali Non-Refund</div>
    <p class="insight-d">Pada dataset Portugal 2015–2017, hampir seluruh baris berstatus Non Refund tercatat batal; aplikasi memberi peringatan khusus saat opsi ini dipilih.</p>
  </div>
</div>
""").strip(), unsafe_allow_html=True)

    # 3. Interactive Risk Playbook (0ms Instant Client-Side Switch via components.html)
    st.markdown(textwrap.dedent("""
<div class="sec-head reveal-item reveal-pop">
  <div>
    <span class="eyebrow"><span class="eyebrow-dot"></span>PLAYBOOK OPERASIONAL</span>
    <h2>Tindakan Tim Reservasi per Kategori Risiko</h2>
  </div>
  <p>Pilih kategori untuk melihat tingkat batal nyata pada data uji dan prosedur tindak lanjut yang disarankan.</p>
</div>
""").strip(), unsafe_allow_html=True)

    r_pct = int(meta['ambang']['rendah'] * 100)
    t_pct = int(meta['ambang']['tinggi'] * 100)
    pb_init = RISIKO['Tinggi']
    pb_saran_init = ''.join(f'<li>{s}</li>' for s in inti.saran('Tinggi'))
    playbook_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{FONT_IMPORT}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: transparent; font-family: 'Plus Jakarta Sans', sans-serif; color: {INK}; padding: 8px 6px 16px; overflow: hidden; }}
.pb-tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }}
.pb-btn {{
    border-radius: 999px; padding: 8px 18px; font-weight: 600; font-size: 13.5px; font-family: inherit;
    cursor: pointer; border: 1px solid #DCDCE0; background: #FFFFFF; color: {INK}; transition: all 0.15s ease;
}}
.pb-btn:hover {{ background: #F8F3F0; border-color: {TAUPE}; color: {ESPRESSO}; transform: translateY(-2px); }}
.pb-btn.active {{ background: {INK}; color: #FFFFFF; border-color: {INK}; box-shadow: 0 8px 18px -8px rgba(22,22,22,0.45); }}
.playbook-box {{
    background: #FFFFFF; border: 1px solid #E2E2E4; border-radius: 22px; padding: 24px 28px;
    box-shadow: 0 12px 28px -22px rgba(22,22,22,0.16);
    position: relative; overflow: hidden;
    transition: border-color 0.25s ease, transform 0.25s cubic-bezier(0.22,1,0.36,1), box-shadow 0.25s ease;
}}
.playbook-box::before {{
    content: ""; position: absolute; inset: 0;
    background: radial-gradient(360px circle at var(--mx, 50%) var(--my, 50%), rgba(199,172,161,0.22), transparent 65%);
    opacity: 0; transition: opacity 0.22s ease; pointer-events: none;
}}
.playbook-box:hover {{
    transform: translateY(-6px) scale(1.008);
    box-shadow: 0 24px 44px -18px rgba(89,60,40,0.25);
}}
.playbook-box:hover::before {{ opacity: 1; }}
.row {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 24px; }}
.tag {{ display: inline-block; font-size: 11px; font-weight: 700; padding: 4px 12px; border-radius: 999px; letter-spacing: 0.05em; }}
.label {{ font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: {MUTED}; }}
h3 {{ margin: 10px 0 5px; font-size: 21px; font-weight: 800; color: {INK}; letter-spacing: -0.02em; }}
p.desc {{ color: {SUB}; font-size: 14px; line-height: 1.55; }}
ul {{ margin: 8px 0 0; padding-left: 18px; font-size: 13.5px; color: {SUB}; line-height: 1.68; }}
.stat-box {{ min-width: 230px; border-radius: 18px; padding: 20px 22px; text-align: center; }}
.rate {{ font-size: 44px; font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; line-height: 1.08; margin: 6px 0; }}
.cnt {{ font-size: 12.5px; font-weight: 600; }}
</style></head>
<body>
<div class="pb-tabs">
  <button type="button" class="pb-btn" data-pb="Rendah">Rendah (&lt;{r_pct}%)</button>
  <button type="button" class="pb-btn" data-pb="Sedang">Sedang ({r_pct}–{t_pct}%)</button>
  <button type="button" class="pb-btn active" data-pb="Tinggi">Tinggi (≥{t_pct}%)</button>
</div>
<div class="playbook-box" id="pb-box" style="border-left: 5px solid {pb_init['bar']};">
  <div class="row">
    <div style="flex:1;min-width:260px;">
      <span class="tag" id="pb-badge" style="background:{pb_init['bg']};color:{pb_init['fg']};">RISIKO TINGGI</span>
      <h3 id="pb-title">Prioritas Konfirmasi Ulang</h3>
      <p class="desc" id="pb-desc">Kelompok ini menyumbang tingkat pembatalan aktual tertinggi pada data uji.</p>
      <div style="margin-top:14px;">
        <div class="label">Saran Tindak Lanjut (inti.saran)</div>
        <ul id="pb-list">{pb_saran_init}</ul>
      </div>
    </div>
    <div class="stat-box" id="pb-stat" style="background:{pb_init['bg']};border:1px solid {pb_init['border']};">
      <div class="label" id="pb-stat-lbl" style="color:{pb_init['fg']};">Batal Aktual Data Uji</div>
      <div class="rate" id="pb-rate" style="color:{pb_init['fg']};">{desimal(kal_map['Tinggi']['persen_batal'], 1)}%</div>
      <div class="cnt" id="pb-count" style="color:{pb_init['fg']};">Dari {rp(kal_map['Tinggi']['jumlah'])} pemesanan uji</div>
    </div>
  </div>
</div>
<script>
var PLAYBOOK = {playbook_json};
var pbBox = document.getElementById('pb-box');
if (pbBox) {{
    pbBox.addEventListener('mousemove', function(ev) {{
        var r = pbBox.getBoundingClientRect();
        pbBox.style.setProperty('--mx', (ev.clientX - r.left) + 'px');
        pbBox.style.setProperty('--my', (ev.clientY - r.top) + 'px');
    }});
}}
document.querySelectorAll('.pb-btn').forEach(function(btn) {{
    btn.addEventListener('click', function() {{
        var key = btn.getAttribute('data-pb');
        var d = PLAYBOOK[key];
        if (!d) return;
        document.querySelectorAll('.pb-btn').forEach(function(b) {{ b.classList.remove('active'); }});
        btn.classList.add('active');
        document.getElementById('pb-box').style.borderLeftColor = d.bar;
        var badge = document.getElementById('pb-badge');
        badge.textContent = 'RISIKO ' + key.toUpperCase();
        badge.style.background = d.bg;
        badge.style.color = d.fg;
        document.getElementById('pb-title').textContent = d.title;
        document.getElementById('pb-desc').textContent = d.desc;
        document.getElementById('pb-list').innerHTML = d.saran.map(function(s) {{ return '<li>' + s + '</li>'; }}).join('');
        var stat = document.getElementById('pb-stat');
        stat.style.background = d.bg;
        stat.style.borderColor = d.border;
        document.getElementById('pb-stat-lbl').style.color = d.fg;
        var rate = document.getElementById('pb-rate');
        rate.textContent = d.rate;
        rate.style.color = d.fg;
        var cnt = document.getElementById('pb-count');
        cnt.textContent = d.count;
        cnt.style.color = d.fg;
    }});
}});
</script>
</body></html>"""
    st.iframe(playbook_html, height=348)

    # 4. Modules + Calibration Curve
    st.markdown(textwrap.dedent("""
<div class="sec-head reveal-item reveal-left">
  <div>
    <span class="eyebrow"><span class="eyebrow-dot"></span>MODUL &amp; KALIBRASI</span>
    <h2>Siap untuk Simulasi Satuan maupun Massal</h2>
  </div>
  <p>Kalibrasi data uji membantu tim membaca peluang batal nyata, bukan sekadar skor mentah.</p>
</div>
""").strip(), unsafe_allow_html=True)

    mod_col, cal_col = st.columns([1, 1.35], gap='large')
    with mod_col:
        st.markdown(textwrap.dedent("""
<div class="card reveal-item reveal-left stagger-1" style="min-height:auto;margin-bottom:0.5rem;">
  <div class="label">Modul 01 · Simulasi Tunggal</div>
  <div style="font-size:1.1rem;font-weight:800;margin:0.3rem 0;">Prediksi Satu Pemesanan</div>
  <p style="font-size:0.86rem;color:#686868;margin:0;line-height:1.5;">
    Validasi jadwal &amp; jumlah tamu otomatis, skor probabilitas, kalibrasi uji, serta saran tindak lanjut.
  </p>
</div>
""").strip(), unsafe_allow_html=True)
        tab_switcher_component('<button type="button" class="hg-btn-p js-hg-tab" style="width:100%;" data-tab="1">Buka Prediksi Tunggal →</button>')

        st.markdown(textwrap.dedent("""
<div class="card reveal-item reveal-left stagger-2" style="min-height:auto;margin-bottom:0.5rem;">
  <div class="label">Modul 02 · Pengolahan Batch</div>
  <div style="font-size:1.1rem;font-weight:800;margin:0.3rem 0;">Prediksi Banyak (CSV)</div>
  <p style="font-size:0.86rem;color:#686868;margin:0;line-height:1.5;">
    Unduh templat standar, unggah daftar pemesanan, lihat ringkasan KPI 3 kategori, lalu unduh hasilnya.
  </p>
</div>
""").strip(), unsafe_allow_html=True)
        tab_switcher_component('<button type="button" class="hg-btn-s js-hg-tab" style="width:100%;" data-tab="2">Buka Prediksi CSV →</button>')

    with cal_col:
        with st.container(border=True):
            st.markdown('<div class="label chart-card-marker reveal-item reveal-right" style="margin-bottom:0.4rem;">Kurva Kalibrasi Data Uji (17.029 Pemesanan)</div>', unsafe_allow_html=True)
            st.altair_chart(buat_chart_kalibrasi_lp(meta['kalibrasi_detail']), width='stretch')
            st.caption('Garis putus-putus menandai kalibrasi ideal; area terracotta menunjukkan persentase pembatalan aktual.')

    # 5. Horizontal 4-Step Pipeline Stepper
    st.markdown(textwrap.dedent("""
<div class="sec-head reveal-item reveal-pop">
  <div>
    <span class="eyebrow"><span class="eyebrow-dot"></span>ARSITEKTUR PIPELINE</span>
    <h2>Alur Data hingga Keputusan</h2>
  </div>
  <p>Seluruh pembersihan dan rekayasa fitur dijamin identik antara pelatihan dan prediksi.</p>
</div>
<div class="flow-line reveal-item reveal-pop"></div>
""").strip(), unsafe_allow_html=True)

    st1, st2, st3, st4 = st.columns(4, gap='medium')
    steps_data = [
        ('01', 'Pembersihan Data', 'fitur.bersihkan_data', 'Buang 4 kolom bocor target, isi nilai kosong, dan batasi outlier ADR dengan IQR.'),
        ('02', 'Rekayasa 6 Fitur', 'fitur.tambah_fitur', 'Bentuk total malam, total tamu, indikator anak, hari kedatangan, dan grup negara.'),
        ('03', 'Random Forest', 'latih_model.py', 'Pipeline OneHotEncoder + 200 pohon bobot seimbang.'),
        ('04', 'Kalibrasi & Saran', 'inti.py + app.py', 'Ubah skor menjadi kategori risiko dan saran tindak lanjut.'),
    ]
    for idx_s, (col, (no, jdl, mod, ket)) in enumerate(zip((st1, st2, st3, st4), steps_data), 1):
        dir_cls = 'reveal-left' if idx_s <= 2 else 'reveal-right'
        wave_cls = 'pipe-wave-even' if idx_s % 2 == 0 else ''
        with col:
            st.markdown(
                f'<div class="card reveal-item {dir_cls} stagger-{idx_s} {wave_cls}" style="min-height:228px;"><span class="step-badge step-b{idx_s}">{no}</span>'
                f'<div style="font-weight:800;font-size:1rem;">{jdl}</div>'
                f'<div style="font-size:0.75rem;color:{TERRA};font-weight:700;margin:0.15rem 0 0.45rem;">{mod}</div>'
                f'<p style="font-size:0.83rem;color:{SUB};margin:0;line-height:1.5;">{ket}</p></div>',
                unsafe_allow_html=True,
            )

    # 6. Dark Espresso CTA Banner + Working 0ms Tab Buttons + Scroll/Hover JS Controller
    st.html(
        '<div class="scroll-progress-bar" id="hg-scroll-bar"></div>'
        '<div class="espresso-cta reveal-item reveal-pop">'
        '<span class="espresso-pill">DECISION SUPPORT SYSTEM</span>'
        '<h2>Uji Pemesanan Anda dalam Hitungan Detik</h2>'
        '<p>Mulai simulasi satu pemesanan untuk melihat skor dan kalibrasi aktual, atau unggah berkas CSV untuk evaluasi massal.</p>'
        '<div class="hg-row" style="justify-content:center;">'
        '<button type="button" class="btn-light js-hg-tab" data-tab="1">Mulai Prediksi →</button>'
        '<button type="button" class="btn-ghost js-hg-tab" data-tab="3">Pelajari Detail Model</button>'
        '</div>'
        '</div>'
        '<script>'
        '(function(){'
        '  document.querySelectorAll(".js-hg-tab").forEach(function(btn){'
        '    if(btn.dataset.hgBound) return;'
        '    btn.dataset.hgBound="1";'
        '    btn.addEventListener("click",function(){'
        '      var idx=parseInt(btn.getAttribute("data-tab"),10);'
        '      var tabs=document.querySelectorAll("div[data-testid=\'stTabs\'] [role=\'tab\']");'
        '      if(tabs[idx]){tabs[idx].click();window.scrollTo({top:0,behavior:"smooth"});}'
        '    });'
        '  });'
        '  var panels=document.querySelectorAll("div[data-testid=\'stTabs\'] [role=\'tabpanel\']");'
        '  var berandaPanel=panels[0] || document;'
        '  var targets=berandaPanel.querySelectorAll(".reveal-item");'
        '  var iframeBlocks=berandaPanel.querySelectorAll("div[data-testid=\'stIFrame\']");'
        '  if(iframeBlocks.length>=2){iframeBlocks[1].classList.add("reveal-item","reveal-pop");}'
        '  targets=berandaPanel.querySelectorAll(".reveal-item");'
        '  function checkReveal(){'
        '    var vh=window.innerHeight || document.documentElement.clientHeight;'
        '    targets.forEach(function(el){'
        '      if(el.classList.contains("is-visible")) return;'
        '      var r=el.getBoundingClientRect();'
        '      if(r.top < vh * 0.90 && r.bottom > 0){'
        '        el.classList.add("is-visible");'
        '      }'
        '    });'
        '  }'
        '  var sbar=document.getElementById("hg-scroll-bar");'
        '  function updateScrollBar(ev){'
        '    checkReveal();'
        '    if(!sbar) return;'
        '    var t=(ev && ev.target && ev.target !== document) ? ev.target : document.documentElement;'
        '    var maxH=(t.scrollHeight || 0) - (t.clientHeight || window.innerHeight);'
        '    if(maxH > 0){ sbar.style.width = Math.min(100, Math.max(0, (t.scrollTop / maxH) * 100)).toFixed(1) + "%"; }'
        '  }'
        '  if("IntersectionObserver" in window && targets.length){'
        '    document.body.classList.add("sr-ready");'
        '    var io=new IntersectionObserver(function(entries){'
        '      entries.forEach(function(e){'
        '        if(e.isIntersecting){e.target.classList.add("is-visible");io.unobserve(e.target);}'
        '      });'
        '    },{threshold:0.10, rootMargin:"0px 0px -30px 0px"});'
        '    targets.forEach(function(el){'
        '      var r=el.getBoundingClientRect();'
        '      if(r.top < (window.innerHeight || 900) * 0.92){ el.classList.add("is-visible"); }'
        '      else { io.observe(el); }'
        '    });'
        '  }'
        '  document.addEventListener("scroll", updateScrollBar, {capture:true, passive:true});'
        '  window.addEventListener("scroll", updateScrollBar, {passive:true});'
        '  window.addEventListener("resize", checkReveal, {passive:true});'
        '  /* Efek 3D Tilt & Cursor Spotlight pada Card */'
        '  document.querySelectorAll(".card, .insight-card").forEach(function(card){'
        '    if(card.dataset.hgTilt) return;'
        '    card.dataset.hgTilt="1";'
        '    card.addEventListener("mousemove", function(ev){'
        '      var rect=card.getBoundingClientRect();'
        '      var x=ev.clientX - rect.left;'
        '      var y=ev.clientY - rect.top;'
        '      card.style.setProperty("--mx", x + "px");'
        '      card.style.setProperty("--my", y + "px");'
        '      var rx=((y / rect.height) - 0.5) * -5;'
        '      var ry=((x / rect.width) - 0.5) * 6;'
        '      card.style.transform="perspective(900px) rotateX(" + rx.toFixed(2) + "deg) rotateY(" + ry.toFixed(2) + "deg) translateY(-9px) scale(1.022)";'
        '    });'
        '    card.addEventListener("mouseleave", function(){'
        '      card.style.transform="";'
        '    });'
        '  });'
        '})();'
        '</script>',
        unsafe_allow_javascript=True,
    )

    st.markdown(
        '<div class="lp-footer">'
        '<div><b>HotelGuard AI</b> · Decision Support System</div>'
        '<div>Random Forest · Hotel Booking Demand (Portugal, 2015–2017)</div>'
        '<div>© 2026 Proyek ML</div>'
        '</div>',
        unsafe_allow_html=True,
    )


# ================================================================== TAB 2: PREDIKSI TUNGGAL (@st.fragment)
@st.fragment
def halaman_prediksi():
    st.markdown(
        '<div class="hero rise"><span class="eyebrow"><span class="eyebrow-dot"></span>MODUL 01 · PREDIKSI SATU PEMESANAN</span>'
        '<h1>Analisis Risiko Pemesanan Tunggal</h1>'
        '<p>Isi data yang sudah diketahui saat pemesanan dibuat. Sistem menghitung skor risiko, '
        'kalibrasi data uji, dan saran tindak lanjut operasional.</p></div>',
        unsafe_allow_html=True,
    )

    pil = meta['pilihan']
    negara_label = {k: '{} ({})'.format(k, meta['peta_negara'].get(k, k)) for k in meta['top_negara']}
    pilihan_negara = meta['top_negara'] + ['Other']
    hari_ini = dt.date.today()

    with st.form('form_pemesanan'):
        st.markdown('<div class="label">Formulir data pemesanan</div>', unsafe_allow_html=True)

        seksi(1, 'Detail Pemesanan', 'Waktu dan lama menginap')
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            hotel = st.selectbox('Jenis hotel', pil['hotel'])
        with k2:
            tgl_pesan = st.date_input('Tanggal pemesanan', value=hari_ini)
        with k3:
            tgl_datang = st.date_input('Tanggal kedatangan', value=hari_ini + dt.timedelta(days=30))
        with k4:
            jumlah_malam = st.number_input('Lama menginap (malam)', min_value=1, max_value=60, value=3, step=1)

        seksi(2, 'Profil Tamu', 'Jumlah tamu dan asal')
        t1, t2, t3, t4 = st.columns(4)
        with t1:
            adults = st.number_input('Dewasa', min_value=0, max_value=10, value=2, step=1)
        with t2:
            children = st.number_input('Anak-anak', min_value=0, max_value=10, value=0, step=1)
        with t3:
            babies = st.number_input('Bayi', min_value=0, max_value=5, value=0, step=1)
        with t4:
            negara = st.selectbox('Negara asal', pilihan_negara,
                                  format_func=lambda k: negara_label.get(k, 'Negara lain'))

        seksi(3, 'Pembayaran & Layanan', 'Kanal, deposit, tarif, dan kebutuhan')
        p1, p2, p3, p4 = st.columns(4)
        with p1:
            market_segment = st.selectbox('Segmen pasar', pil['market_segment'],
                                          index=pil['market_segment'].index('Online TA'))
        with p2:
            deposit_type = st.selectbox('Jenis deposit', pil['deposit_type'],
                                        index=pil['deposit_type'].index('No Deposit'))
        with p3:
            customer_type = st.selectbox('Tipe pelanggan', pil['customer_type'],
                                         index=pil['customer_type'].index('Transient'))
        with p4:
            adr = st.number_input('Tarif rata-rata per malam (adr)', min_value=0.0, max_value=1000.0,
                                  value=100.0, step=5.0)
        q1, q2, q3 = st.columns(3)
        with q1:
            special_requests = st.number_input('Jumlah permintaan khusus', min_value=0, max_value=5, value=0, step=1)
        with q2:
            parking = st.number_input('Kebutuhan tempat parkir', min_value=0, max_value=3, value=0, step=1)
        with q3:
            meal = st.selectbox('Paket makan', pil['meal'], index=pil['meal'].index('BB'))

        seksi(4, 'Opsi Lanjutan', 'Opsional')
        with st.expander('Tampilkan opsi lanjutan'):
            o1, o2, o3 = st.columns(3)
            with o1:
                distribution_channel = st.selectbox('Saluran distribusi', pil['distribution_channel'],
                                                    index=pil['distribution_channel'].index('TA/TO'))
                reserved_room_type = st.selectbox('Tipe kamar dipesan', pil['reserved_room_type'])
            with o2:
                is_repeated_guest = st.checkbox('Tamu berulang', value=False)
                has_agent = st.checkbox('Dipesan melalui agen', value=True)
                has_company = st.checkbox('Dipesan melalui perusahaan', value=False)
            with o3:
                previous_cancellations = st.number_input('Riwayat pembatalan sebelumnya', min_value=0,
                                                         max_value=30, value=0, step=1)
                previous_bookings_not_canceled = st.number_input('Riwayat pemesanan tidak batal', min_value=0,
                                                                 max_value=80, value=0, step=1)
                days_in_waiting_list = st.number_input('Lama daftar tunggu (hari)', min_value=0,
                                                       max_value=400, value=0, step=1)

        st.markdown('<div style="height:.6rem"></div>', unsafe_allow_html=True)
        kirim = st.form_submit_button('Prediksi risiko pembatalan', type='primary')

    if kirim:
        isian = dict(tgl_pesan=tgl_pesan, tgl_datang=tgl_datang, jumlah_malam=jumlah_malam, hotel=hotel,
                     adults=adults, children=children, babies=babies, meal=meal, negara=negara,
                     market_segment=market_segment, distribution_channel=distribution_channel,
                     deposit_type=deposit_type, customer_type=customer_type,
                     reserved_room_type=reserved_room_type, adr=adr, is_repeated_guest=is_repeated_guest,
                     previous_cancellations=previous_cancellations,
                     previous_bookings_not_canceled=previous_bookings_not_canceled,
                     days_in_waiting_list=days_in_waiting_list, special_requests=special_requests,
                     parking=parking, has_agent=has_agent, has_company=has_company)
        error, info = inti.validasi(isian, meta)
        if error:
            for e in error:
                st.error(e)
        else:
            skor = float(inti.prediksi(model, inti.bangun_baris(isian, meta))[0])
            label, _ = inti.kategori_risiko(skor, meta)
            kal = inti.kalibrasi_skor(skor, meta)
            w = RISIKO[label]
            pct = min(max(skor, 0.0), 1.0) * 100

            st.markdown('<div style="height:1.2rem"></div>', unsafe_allow_html=True)
            kiri, kanan = st.columns([1.1, 1], gap='large')
            with kiri:
                if kal:
                    kal_html = ('<div class="label" style="margin-top:1.4rem">Kalibrasi data uji</div>'
                                '<div class="kpi" style="font-size:1.6rem">{:.0f}% benar-benar batal</div>'
                                '<div class="kpi-sub">Dari {} pemesanan data uji dengan skor {}–{}. '
                                'Gunakan angka ini, bukan skor mentah, sebagai gambaran peluang.</div>').format(
                                    kal['persen_batal'], rp(kal['jumlah']), desimal(kal['dari'], 1),
                                    desimal(kal['sampai'], 1))
                else:
                    kal_html = ('<div class="kpi-sub" style="margin-top:1.2rem">Data uji pada kisaran skor ini '
                                'terlalu sedikit untuk kalibrasi.</div>')
                st.markdown(
                    '<div class="card rise"><div class="label">Skor risiko model</div>'
                    '<div style="display:flex;align-items:center;gap:1rem;margin-top:.6rem">'
                    '<div class="score">{:.0f}%</div>'
                    '<span class="badge" style="background:{};color:{}">Risiko {}</span></div>'
                    '<div class="track"><div class="fill" style="width:{:.1f}%;background:{}"></div></div>'
                    '<div class="scale"><span>0%</span><span>Rendah &lt; {:.0f}%</span><span>Tinggi ≥ {:.0f}%</span>'
                    '<span>100%</span></div>{}</div>'.format(
                        pct, w['bg'], w['fg'], label, pct, w['bar'], meta['ambang']['rendah'] * 100,
                        meta['ambang']['tinggi'] * 100, kal_html),
                    unsafe_allow_html=True,
                )
            with kanan:
                tips = ''.join('<div class="tip"><span class="dot">{}</span><span>{}</span></div>'.format(i + 1, s)
                               for i, s in enumerate(inti.saran(label)))
                st.markdown('<div class="card rise d1"><div class="label">Saran tindak lanjut</div>'
                            '<div style="margin-top:.5rem">{}</div>'
                            '<div class="disc">Saran bersifat pertimbangan, bukan keputusan akhir.</div></div>'.format(tips),
                            unsafe_allow_html=True)

            for i_ in info:
                st.markdown('<div class="note">{}</div>'.format(i_), unsafe_allow_html=True)
            st.markdown('<div class="disc">Model hanya alat bantu analisis (Decision Support System), bukan penentu '
                        'keputusan. Dilatih pada data dua hotel di Portugal (2015–2017) sehingga belum tentu berlaku '
                        'pada hotel lain.</div>', unsafe_allow_html=True)


with tab_prediksi:
    halaman_prediksi()


# ================================================================== TAB 3: PREDIKSI CSV (@st.fragment)
@st.fragment
def halaman_csv():
    st.markdown(
        '<div class="hero rise"><span class="eyebrow"><span class="eyebrow-dot"></span>MODUL 02 · PREDIKSI BANYAK (CSV)</span>'
        '<h1>Prediksi Massal Daftar Pemesanan</h1>'
        '<p>Unggah berkas CSV sesuai templat untuk memprediksi risiko pembatalan banyak pemesanan sekaligus '
        'dan mengunduh daftar prioritas tindak lanjut.</p></div>',
        unsafe_allow_html=True,
    )

    s1, s2, s3 = st.columns(3, gap='medium')
    langkah = [('LANGKAH 1', 'Unduh templat', 'Gunakan templat CSV agar nama dan urutan kolom sesuai.'),
               ('LANGKAH 2', 'Unggah CSV', 'Unggah berkas berisi banyak pemesanan untuk diprediksi sekaligus.'),
               ('LANGKAH 3', 'Unduh hasil', 'Simpan hasil prediksi lengkap dengan skor dan kategori risiko.')]
    for col, (a, b, c) in zip((s1, s2, s3), langkah):
        with col:
            st.markdown('<div class="card rise"><div class="step-n">{}</div><div class="step-t">{}</div>'
                        '<div class="kpi-sub">{}</div></div>'.format(a, b, c), unsafe_allow_html=True)

    st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)
    st.download_button('Unduh templat CSV', inti.template_batch(meta).to_csv(index=False).encode('utf-8'),
                       file_name='templat_pemesanan.csv', mime='text/csv')
    berkas = st.file_uploader('Unggah CSV pemesanan', type=['csv'])
    if berkas is not None:
        try:
            df_unggah = pd.read_csv(berkas)
            hasil, hilang = inti.prediksi_batch(model, df_unggah, meta)
            if hilang:
                st.error('Kolom berikut belum ada di berkas: ' + ', '.join(hilang))
            else:
                hit = hasil['kategori_risiko'].value_counts()
                c1, c2, c3, c4 = st.columns(4, gap='medium')
                for col, (lbl, val, sub) in zip((c1, c2, c3, c4), [
                        ('Total pemesanan', len(hasil), 'Berhasil diprediksi'),
                        ('Risiko tinggi', int(hit.get('Tinggi', 0)), 'Perlu perhatian utama'),
                        ('Risiko sedang', int(hit.get('Sedang', 0)), 'Perlu dipantau'),
                        ('Risiko rendah', int(hit.get('Rendah', 0)), 'Tidak perlu tindakan khusus')]):
                    with col:
                        st.markdown(kartu_kpi(lbl, rp(val), sub), unsafe_allow_html=True)

                st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)

                def warna(v):
                    w = RISIKO.get(v)
                    return 'background-color:{};color:{};font-weight:700'.format(w['bg'], w['fg']) if w else ''

                st.dataframe(hasil.style.map(warna, subset=['kategori_risiko']), width='stretch', hide_index=True)
                st.download_button('Unduh hasil prediksi', hasil.to_csv(index=False).encode('utf-8'),
                                   file_name='hasil_prediksi.csv', mime='text/csv', key='unduh_hasil')
        except Exception as e:
            st.error('Berkas tidak dapat diproses: {}'.format(e))


with tab_csv:
    halaman_csv()


# ================================================================== TAB 4: TENTANG MODEL
with tab_model:
    st.markdown(
        '<div class="hero rise"><span class="eyebrow"><span class="eyebrow-dot"></span>MODUL 03 · TENTANG MODEL</span>'
        '<h1>Kinerja, Kalibrasi &amp; Transparansi Model</h1>'
        '<p>Evaluasi lengkap pipeline Random Forest pada data uji acak maupun skenario split waktu (2015–2016 → 2017) '
        'beserta peringkat fitur paling berpengaruh.</p></div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4, gap='medium')
    for col, (lbl, val, sub) in zip((m1, m2, m3, m4), [
            ('Total data bersih', rp(meta['jumlah_data']),
             'Latih {} · Uji {}'.format(rp(meta['jumlah_latih']), rp(meta['jumlah_uji']))),
            ('Proporsi batal', desimal(meta['proporsi_batal_pct'], 1) + '%', 'Dari seluruh data bersih'),
            ('F1-score uji', desimal(mu['F1-score'], 3), 'Kelas batal, ambang 0,5'),
            ('ROC-AUC uji', desimal(mu['ROC-AUC'], 3), 'Kemampuan memisahkan kelas')]):
        with col:
            st.markdown(kartu_kpi(lbl, val, sub), unsafe_allow_html=True)

    st.markdown('<div style="height:1.4rem"></div><div class="label">Perbandingan model pada data uji</div>',
                unsafe_allow_html=True)
    tabel = pd.DataFrame({'Random Forest': meta['metrik_uji'], **meta['metrik_pembanding']}).T
    tabel.loc['Random Forest (split waktu: latih 2015–2016, uji 2017)'] = pd.Series(meta['metrik_split_waktu'])
    st.dataframe(tabel.round(4), width='stretch')
    st.caption('Recall dan F1-score kelas batal menjadi fokus karena pembatalan yang tidak terdeteksi merugikan hotel.')

    chart_cal, chart_fp = buat_charts_tentang_model(meta['kalibrasi_detail'], meta['fitur_penting'])
    g1, g2 = st.columns(2, gap='large')
    with g1:
        with st.container(border=True):
            st.markdown('<div class="label chart-card-marker" style="margin-bottom:0.4rem;">Skor model vs persentase batal sebenarnya</div>', unsafe_allow_html=True)
            st.altair_chart(chart_cal, width='stretch')
            st.caption('Garis putus-putus: kalibrasi ideal. Batang: persentase batal sebenarnya pada data uji.')
    with g2:
        with st.container(border=True):
            st.markdown('<div class="label chart-card-marker" style="margin-bottom:0.4rem;">15 fitur paling berpengaruh</div>', unsafe_allow_html=True)
            st.altair_chart(chart_fp, width='stretch')
            st.caption('Peringkat menunjukkan seberapa sering fitur dipakai model, bukan hubungan sebab-akibat.')

    st.markdown('<div style="height:1rem"></div><div class="label">Batasan penting</div>', unsafe_allow_html=True)
    batas = ['Data hanya dari dua hotel di Portugal pada 2015–2017; hasil belum tentu berlaku di hotel atau periode lain.',
             'Kinerja pada data periode terbaru lebih rendah daripada pembagian acak (lihat baris split waktu).',
             'Fitur seperti negara asal berpotensi menimbulkan bias; jangan dijadikan dasar tunggal kebijakan.',
             'Permintaan khusus dan kebutuhan parkir bisa bertambah setelah pemesanan; isi dengan nilai yang diketahui saat ini.',
             'Model dilatih ulang dari berkas hotel_bookings.csv melalui latih_model.py.']
    st.markdown('<div class="card" style="margin-top:.5rem;min-height:auto">{}</div>'.format(
        ''.join('<div class="lim"><span class="b">→</span><span>{}</span></div>'.format(b) for b in batas)),
        unsafe_allow_html=True)
