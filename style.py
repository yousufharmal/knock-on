"""Knock-On look and feel: Apple-style 'liquid glass' theme + scroll-reveal and count-up animations.

Everything is presentation only. If the script below fails to run, nothing is hidden: elements only
get the hidden 'cz-reveal' class from that same script.
"""
import html as _html

import altair as alt
import streamlit as st

CSS = r"""
<style>
:root{
  --glass-bg: linear-gradient(135deg, rgba(119,141,169,.20) 0%, rgba(65,90,119,.08) 100%);
  --glass-border: rgba(224,225,221,.16);
  --glass-hi: inset 0 1px 0 rgba(224,225,221,.28), inset 0 -1px 0 rgba(224,225,221,.04);
  --glass-shadow: 0 10px 40px rgba(5,12,20,.45);
  --blur: blur(26px) saturate(185%);
  --radius: 22px;
  --blue:#778DA9; --teal:#9FB1C8; --purple:#415A77; --pink:#FF375F; --orange:#FF9F0A; --green:#30D158;
  --text:#E0E1DD; --muted:rgba(224,225,221,.64);
}
html, body, .stApp, [class*="st-"], button, input, textarea, select {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Helvetica Neue", Arial, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
/* keep icon fonts working */
[data-testid="stIconMaterial"], .material-symbols-rounded, span[translate="no"] { font-family: "Material Symbols Rounded" !important; }

/* Background: deep night with soft coloured light pools */
.stApp {
  background:
    radial-gradient(1100px 700px at 8% -5%, rgba(65,90,119,.55), transparent 60%),
    radial-gradient(900px 650px at 100% 8%, rgba(119,141,169,.28), transparent 60%),
    radial-gradient(900px 700px at 55% 108%, rgba(65,90,119,.40), transparent 60%),
    radial-gradient(700px 500px at -5% 80%, rgba(27,38,59,.9), transparent 60%),
    linear-gradient(180deg, #0D1B2A 0%, #1B263B 100%) !important;
  background-attachment: fixed !important;
  color: var(--text);
}
[data-testid="stHeader"] { background: rgba(13,27,42,.55) !important; backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); }
[data-testid="stToolbar"] [data-testid="stAppDeployButton"], [data-testid="stAppDeployButton"] { display:none !important; }
.block-container { padding-top: 3.2rem !important; max-width: 1500px; }

/* Generic glass surface */
.cz-glass, [data-testid="stMetric"], [data-testid="stAlert"], [data-testid="stExpander"] details,
[data-testid="stDataFrame"], [data-testid="stDeckGlJsonChart"], [data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"], .stTabs [data-baseweb="tab-panel"], .stTabs [role="tabpanel"] {
  background: var(--glass-bg) !important;
  border: 1px solid var(--glass-border) !important;
  box-shadow: var(--glass-hi), var(--glass-shadow) !important;
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  border-radius: var(--radius) !important;
}

/* Hero */
.cz-hero { position:relative; padding: 30px 34px 26px; margin: 4px 0 18px; overflow:hidden; }
.cz-hero::before { content:""; position:absolute; inset:-40% -10% auto auto; width:520px; height:520px;
  background: radial-gradient(circle, rgba(119,141,169,.45), transparent 65%); filter: blur(20px); pointer-events:none; }
.cz-eyebrow { font-size:.78rem; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); font-weight:600; }
.cz-title { font-size: clamp(2.6rem, 5vw, 4.2rem); font-weight: 800; letter-spacing:-.035em; line-height:1.02; margin:.2rem 0 .5rem;
  background: linear-gradient(100deg, #E0E1DD 0%, #E0E1DD 40%, #778DA9 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.cz-sub { font-size:1.08rem; color:var(--muted); max-width: 900px; line-height:1.5; }
.cz-chips { margin-top: 14px; display:flex; gap:8px; flex-wrap:wrap; }
.cz-chip { font-size:.78rem; padding:6px 12px; border-radius:999px; background:rgba(224,225,221,.08);
  border:1px solid rgba(224,225,221,.14); box-shadow: var(--glass-hi); color:var(--text); }
.cz-banner { padding:12px 18px; margin: 0 0 18px; display:flex; gap:12px; align-items:flex-start;
  border-color: rgba(255,159,10,.35) !important; background: linear-gradient(135deg, rgba(255,159,10,.16), rgba(255,159,10,.05)) !important; }
.cz-banner b { color:#FFD60A; }

/* Section headings */
h1, h2, h3 { letter-spacing:-.02em !important; font-weight:700 !important; }
.cz-h { font-size:1.35rem; font-weight:700; letter-spacing:-.02em; margin: 26px 0 4px; }
.cz-cap { color:var(--muted); font-size:.92rem; margin-bottom:10px; }

/* Metrics */
[data-testid="stMetric"] { padding: 16px 18px 14px !important; transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s; }
[data-testid="stMetric"]:hover { transform: translateY(-3px); box-shadow: var(--glass-hi), 0 18px 50px rgba(0,0,0,.5) !important; }
[data-testid="stMetricLabel"] p { color: var(--muted) !important; font-size:.82rem !important; font-weight:600 !important; letter-spacing:.01em; }
[data-testid="stMetricValue"] { font-weight: 700 !important; letter-spacing:-.03em; font-variant-numeric: tabular-nums; }

/* Decision clock cards */
.cz-clock-row { display:grid; grid-template-columns: repeat(auto-fit, minmax(132px, 1fr)); gap:14px; margin: 6px 0 8px; }
.cz-clock { position:relative; padding:16px 18px; overflow:hidden; transition: transform .35s cubic-bezier(.2,.8,.2,1); }
.cz-clock:hover { transform: translateY(-3px); }
.cz-clock .s { font-size:.8rem; color:var(--muted); font-weight:600; letter-spacing:.02em; text-transform:uppercase; }
.cz-clock .v { font-size:2.0rem; font-weight:750; letter-spacing:-.03em; margin:.15rem 0 .1rem; font-variant-numeric: tabular-nums; }
.cz-clock .u { font-size:1rem; font-weight:600; color:var(--muted); margin-left:4px; }
.cz-clock .d { font-size:.8rem; color:var(--muted); }
.cz-clock .pill { display:inline-block; white-space:normal; line-height:1.3; text-align:left; margin-top:8px; font-size:.72rem; font-weight:700; padding:3px 10px; border-radius:10px; }
.cz-clock.missed { border-color: rgba(255,55,95,.45) !important; }
.cz-clock.missed .pill { background: rgba(255,55,95,.18); color:#FF6482; }
.cz-clock.beaten { border-color: rgba(48,209,88,.45) !important; }
.cz-clock.beaten .pill { background: rgba(48,209,88,.18); color:#4CE07A; }
.cz-clock.safe .pill { background: rgba(224,225,221,.10); color:var(--muted); }
.cz-clock .bar { position:absolute; left:0; bottom:0; height:3px; background: linear-gradient(90deg, var(--pink), var(--orange)); }
.cz-clock.beaten .bar { background: linear-gradient(90deg, var(--green), var(--teal)); }

/* Tabs as a segmented glass control */
.stTabs [data-baseweb="tab-list"], .stTabs [role="tablist"] { gap:4px; padding:5px; border-radius:999px; width:fit-content; max-width:100%; overflow-x:auto;
  background: rgba(224,225,221,.07); border:1px solid rgba(224,225,221,.12); box-shadow: var(--glass-hi);
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); }
.stTabs [data-baseweb="tab"], .stTabs [role="tab"] { border-radius:999px !important; padding: 8px 18px !important; height:auto !important;
  background: transparent; color: var(--muted) !important; transition: all .3s cubic-bezier(.2,.8,.2,1); }
.stTabs [data-baseweb="tab"] p, .stTabs [role="tab"] p { font-weight:600 !important; font-size:.9rem !important; }
.stTabs [role="tab"][aria-selected="true"], .stTabs [aria-selected="true"] { background: rgba(224,225,221,.92) !important; color:#0D1B2A !important; box-shadow: 0 4px 18px rgba(0,0,0,.35); }
.stTabs [aria-selected="true"] p { color:#0D1B2A !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none !important; }
.stTabs [role="tab"]::after, .stTabs [role="tab"]::before { display:none !important; }
.stTabs [role="tab"]:hover { color: var(--text) !important; background: rgba(224,225,221,.08); }
.stTabs [data-baseweb="tab-panel"], .stTabs [role="tabpanel"] { padding: 20px 22px !important; margin-top: 14px; }

/* Sidebar: frosted pane */
[data-testid="stSidebar"] { background: rgba(27,38,59,.62) !important; backdrop-filter: blur(30px) saturate(180%);
  -webkit-backdrop-filter: blur(30px) saturate(180%); border-right: 1px solid rgba(224,225,221,.10); }
[data-testid="stSidebar"] h2 { font-size:.8rem !important; text-transform:uppercase; letter-spacing:.12em; color:var(--muted) !important; margin-top: 1rem; }

/* Buttons: glass pills */
.stButton button, .stDownloadButton button {
  border-radius: 999px !important; padding: .55rem 1.2rem !important; font-weight:600 !important;
  background: linear-gradient(135deg, #E0E1DD, #9FB1C8) !important; color:#0D1B2A !important;
  border: 1px solid rgba(224,225,221,.22) !important; box-shadow: inset 0 1px 0 rgba(255,255,255,.6), 0 8px 24px rgba(5,12,20,.45) !important;
  transition: transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s;
}
.stButton button:hover, .stDownloadButton button:hover { transform: translateY(-2px) scale(1.02); box-shadow: inset 0 1px 0 rgba(255,255,255,.7), 0 14px 34px rgba(5,12,20,.6) !important; }

/* Map, charts, tables */
[data-testid="stDeckGlJsonChart"], [data-testid="stDataFrame"] { overflow:hidden; }
[data-testid="stDeckGlJsonChart"] { padding: 6px; }
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] { padding: 10px; }
[data-testid="stAlert"] { border-radius: 18px !important; }
hr { border-color: rgba(224,225,221,.08) !important; }

/* SITREP document */
.st-key-cz_sitrep { background: var(--glass-bg); border:1px solid var(--glass-border); box-shadow: var(--glass-hi), var(--glass-shadow);
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); border-radius: var(--radius); padding: 22px 28px !important; }
.st-key-cz_sitrep h1 { font-size:1.6rem !important; } .st-key-cz_sitrep h2 { font-size:1.1rem !important; color:#9FB1C8; }
.cz-doc { padding: 26px 30px; line-height:1.6; }
.cz-doc h1 { font-size:1.6rem !important; } .cz-doc h2 { font-size:1.1rem !important; margin-top:1.2rem !important; color:#9FB1C8; }
.cz-doc table { width:100%; border-collapse:collapse; font-size:.9rem; }
.cz-doc th, .cz-doc td { border-bottom:1px solid rgba(224,225,221,.08); padding:6px 8px; text-align:left; }

/* Scroll-reveal (classes added by the script; never applied without it) */
.cz-reveal { opacity:0; transform: translateY(28px) scale(.985); filter: blur(8px);
  transition: opacity .8s cubic-bezier(.2,.8,.2,1), transform .8s cubic-bezier(.2,.8,.2,1), filter .8s cubic-bezier(.2,.8,.2,1);
  transition-delay: var(--cz-delay, 0ms); will-change: opacity, transform, filter; }
.cz-reveal.cz-in { opacity:1; transform:none; filter:none; }
[data-testid="stMetric"].cz-reveal.cz-in:hover, .cz-clock.cz-reveal.cz-in:hover { transform: translateY(-3px); }
@media (prefers-reduced-motion: reduce) {
  .cz-reveal { opacity:1 !important; transform:none !important; filter:none !important; transition:none !important; }
  * { transition-duration: 0s !important; }
}

/* ---------- glass tables ---------- */
.cz-table-wrap { overflow:auto; padding: 2px 4px; margin-bottom: 12px; }
.cz-table { width:100%; border-collapse:separate; border-spacing:0; font-size:.86rem; }
.cz-table th { position:sticky; top:0; z-index:1; text-align:left !important; color:var(--muted); font-weight:600;
  padding:11px 12px; background: rgba(27,38,59,.90); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border-bottom:1px solid rgba(224,225,221,.10); white-space:nowrap; }
.cz-table td { padding:9px 12px; border-bottom:1px solid rgba(224,225,221,.055); vertical-align:top; color:var(--text); }
.cz-table tr:last-child td { border-bottom:none; }
.cz-table-wrap table, .cz-table-wrap th, .cz-table-wrap td, .cz-table-wrap tr {
  border-left:none !important; border-right:none !important; border-top:none !important; }
.cz-table-wrap table { border:none !important; margin:0 !important; background: transparent !important; }
.cz-table-wrap td { background: transparent !important; border-bottom:1px solid rgba(224,225,221,.055) !important; }
.cz-table-wrap tbody tr:nth-child(even) td { background: rgba(224,225,221,.022) !important; }
.cz-table-wrap tbody tr:hover td { background: rgba(224,225,221,.06) !important; }
.cz-table-wrap th { border-bottom:1px solid rgba(224,225,221,.10) !important; }
.cz-table-wrap [data-testid="stMarkdownContainer"], .cz-table-wrap div { background: transparent !important; }
.cz-table tbody tr { transition: background .2s; }
.cz-table tbody tr:hover td { background: rgba(224,225,221,.045); }

/* ---------- glass inputs (sidebar selects, multiselect, text) ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="textarea"] {
  background: rgba(224,225,221,.07) !important; border:1px solid rgba(224,225,221,.14) !important;
  border-radius:14px !important; box-shadow: var(--glass-hi) !important; transition: border-color .2s, background .2s; }
[data-baseweb="select"] > div:hover, [data-baseweb="input"]:hover { background: rgba(224,225,221,.10) !important; }
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within { border-color: rgba(119,141,169,.8) !important; }
[data-baseweb="base-input"], [data-baseweb="input"] input { background: transparent !important; }
[data-baseweb="tag"] { border-radius:999px !important; background: #415A77 !important; }
[data-baseweb="popover"] > div, [data-baseweb="popover"] ul, [data-baseweb="menu"] {
  background: rgba(27,38,59,.90) !important; backdrop-filter: blur(30px) saturate(180%); -webkit-backdrop-filter: blur(30px) saturate(180%);
  border-radius:16px !important; border:1px solid rgba(224,225,221,.12) !important; }
[data-baseweb="popover"] li { border-radius:10px; }

/* Streamlit 1.68 react-aria selects + text input */
.react-aria-ComboBox > div, [data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"] {
  background: rgba(224,225,221,.07) !important; border:1px solid rgba(224,225,221,.14) !important;
  border-radius:14px !important; box-shadow: var(--glass-hi) !important; transition: border-color .2s, background .2s; }
.react-aria-ComboBox > div:hover, [data-testid="stTextInputRootElement"]:hover { background: rgba(224,225,221,.11) !important; }
.react-aria-ComboBox > div:focus-within, [data-testid="stTextInputRootElement"]:focus-within { border-color: rgba(119,141,169,.85) !important; }
[data-testid="stTextInputRootElement"] * { background: transparent !important; }
[data-testid="stMultiSelectTag"], .react-aria-ComboBox [data-testid*="Tag"] { border-radius:999px !important; }
.react-aria-Popover, .react-aria-ListBox, [role="listbox"] {
  background: rgba(27,38,59,.90) !important; backdrop-filter: blur(30px) saturate(180%); -webkit-backdrop-filter: blur(30px) saturate(180%);
  border-radius:16px !important; border:1px solid rgba(224,225,221,.12) !important; box-shadow: 0 18px 50px rgba(0,0,0,.5) !important; }
[role="option"] { border-radius:10px !important; }

/* ---------- alerts: tinted glass, no flat inner box ---------- */
[data-testid="stAlert"] { padding:0 !important; overflow:hidden; }
[data-testid="stAlertContainer"] { background: linear-gradient(135deg, rgba(119,141,169,.16), rgba(119,141,169,.04)) !important;
  border-radius: 18px !important; border:none !important; }
[data-testid="stAlertContentSuccess"], [data-testid="stAlertContentInfo"], [data-testid="stAlertContentWarning"] { color: var(--text) !important; }

/* ---------- tab indicator = sliding white pill that fits the chosen tab ---------- */
.stTabs [role="tab"] { position: relative; }
.stTabs [role="tab"][aria-selected="true"] { background: transparent !important; box-shadow: none !important; }
.stTabs .react-aria-SelectionIndicator {
  top:0 !important; bottom:0 !important; left:0 !important; right:0 !important; height:auto !important; width:auto !important;
  border-radius:999px !important; background: rgba(224,225,221,.93) !important; z-index:0;
  box-shadow: 0 4px 18px rgba(0,0,0,.35), inset 0 1px 0 #fff !important;
  transition: translate .45s cubic-bezier(.2,.8,.2,1), background-color .2s !important; }
.stTabs [role="tab"] > :not(.react-aria-SelectionIndicator) { position: relative; z-index: 1; }
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before { display:none !important; }

/* ---------- responsive: wrap instead of squash ---------- */
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * { white-space: normal !important; word-break: normal !important; overflow-wrap: normal !important; hyphens: none !important; overflow: visible !important;
  text-overflow: clip !important; line-height: 1.25 !important; }
[data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: 14px !important; }
[data-testid="stColumn"] { min-width: min(108px, 100%) !important; }
[data-testid="stMetricValue"] { font-size: clamp(1.35rem, 2.3vw, 2.15rem) !important; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { overflow: visible !important; text-overflow: clip !important; }
[data-testid="stMetric"] { padding: 14px 14px 12px !important; }
[data-testid="stColumn"]:has([data-testid="stDeckGlJsonChart"], [data-testid="stVegaLiteChart"], .cz-table-wrap, .st-key-cz_sitrep) {
  min-width: min(360px, 100%) !important; }
@media (max-width: 1100px) {
  .block-container { padding-left: 1.2rem !important; padding-right: 1.2rem !important; }
  .cz-clock .v { font-size: 1.6rem; }
}
@media (max-width: 760px) {
  .block-container { padding-top: 2.6rem !important; padding-left: .8rem !important; padding-right: .8rem !important; }
  .cz-hero { padding: 22px 20px 18px; } .cz-title { font-size: 2.5rem; } .cz-sub { font-size: .98rem; }
  .cz-clock-row { grid-template-columns: repeat(2, 1fr); gap:10px; }
  .stTabs [role="tablist"] { width:100%; border-radius:18px; }
  .stTabs [role="tab"] { padding: 7px 12px !important; }
  .stTabs [data-baseweb="tab-panel"], .stTabs [role="tabpanel"] { padding: 14px 12px !important; }
  [data-testid="stDeckGlJsonChart"] { height: 420px; }
  [data-testid="stMetricLabel"] [data-testid="stTooltipIcon"], [data-testid="stMetricLabel"] [data-testid="stTooltipHoverTarget"] { display:none !important; }
}


/* ---------- scenario player ---------- */
.st-key-cz_player { gap: 14px; }
.st-key-cz_player .stButton button { padding: .45rem .9rem !important; min-width: 44px; }
.st-key-cz_player [data-testid="stHorizontalBlock"]:has(.stButton) { flex-wrap: nowrap !important; align-items: center; gap: 8px !important; }
.st-key-cz_player [data-testid="stColumn"]:has(> div .stButton) { min-width: 0 !important; flex: 0 0 auto !important; width: auto !important; }
.st-key-cz_player [data-testid="stColumn"]:has(.cz-prog) { flex: 1 1 auto !important; min-width: 0 !important; padding-left: 14px; }
.cz-story { padding: 26px 28px; min-height: 470px; display:flex; flex-direction:column; gap:6px;
  border-color: color-mix(in srgb, var(--tone) 45%, transparent) !important;
  animation: czStoryIn .7s cubic-bezier(.2,.8,.2,1) both; }
@keyframes czStoryIn { from { opacity:0; transform: translateY(18px) scale(.985); filter: blur(6px); }
                       to { opacity:1; transform:none; filter:none; } }
.cz-story-top { display:flex; justify-content:space-between; align-items:center; }
.cz-story-chip { font-size:.8rem; font-weight:800; letter-spacing:.08em; padding:6px 14px; border-radius:999px;
  color: var(--tone); background: var(--tone-bg); border:1px solid color-mix(in srgb, var(--tone) 60%, transparent); }
.cz-story-n { font-size:.8rem; color: var(--muted); font-variant-numeric: tabular-nums; }
.cz-story-head { font-size: clamp(1.6rem, 2.4vw, 2.3rem); font-weight:800; letter-spacing:-.03em; line-height:1.1; margin-top:14px; }
.cz-story-num { font-size: clamp(3rem, 6vw, 5rem); font-weight:850; letter-spacing:-.04em; line-height:1; color: var(--tone);
  margin-top: 14px; font-variant-numeric: tabular-nums; }
.cz-story-unit { color: var(--muted); font-weight:600; font-size: 1rem; }
.cz-story-body { margin-top: 12px; font-size: 1.02rem; line-height: 1.55; color: var(--text); }
.cz-prog { position:relative; display:flex; justify-content:space-between; align-items:flex-start; padding: 6px 4px 0; }
.cz-prog-line { position:absolute; left:14px; right:14px; top:13px; height:3px; background: rgba(224,225,221,.14); border-radius:3px; }
.cz-prog-line b { display:block; height:100%; background: linear-gradient(90deg, #778DA9, #FF6482); border-radius:3px;
  transition: width .8s cubic-bezier(.2,.8,.2,1); }
.cz-pdot { position:relative; z-index:1; display:flex; flex-direction:column; align-items:center; gap:6px; width:44px; }
.cz-pdot i { width:12px; height:12px; border-radius:50%; background:#1B263B; border:2px solid rgba(224,225,221,.35); transition: all .4s; }
.cz-pdot.on i { background:#778DA9; border-color:#778DA9; }
.cz-pdot.now i { width:16px; height:16px; margin-top:-2px; background:#FF6482; border-color:#FF6482; box-shadow: 0 0 0 6px rgba(255,100,130,.18); }
.cz-pdot span { font-size:.72rem; color: var(--muted); white-space:nowrap; font-variant-numeric: tabular-nums; }
.cz-pdot.now span { color: var(--text); font-weight:700; }
@media (max-width: 760px) { .cz-story { min-height: 0; } .cz-pdot { width: 30px; } .cz-pdot span { font-size:.6rem; } }

/* hide the zero-height script holder */
[data-testid="stElementContainer"]:has(> .stHtml .cz-script), [data-testid="stElementContainer"]:has(.cz-script) { display:none !important; }
</style>
"""

JS = r"""
<div class="cz-script"></div>
<script>
(function () {
  const W = window, D = document;
  if (W.__czInit) { W.__czScan && W.__czScan(); return; }
  W.__czInit = true;
  const reduce = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SEL = '.stMain [data-testid="stElementContainer"], .stMain [data-testid="stMetric"], .cz-clock';

  // ---- count-up for numbers -------------------------------------------------
  const NUM = /^([^\d\-]*)(-?[\d,]*\.?\d+)(.*)$/s;
  function textNode(el) {
    const w = D.createTreeWalker(el, NodeFilter.SHOW_TEXT, { acceptNode: n => n.nodeValue.trim() ? 1 : 2 });
    return w.nextNode();
  }
  function countUp(el) {
    if (reduce) return;
    const n = textNode(el); if (!n) return;
    const target = n.nodeValue, m = target.trim().match(NUM); if (!m) return;
    const raw = m[2], val = parseFloat(raw.replace(/,/g, '')); if (!isFinite(val) || val === 0) return;
    const dec = (raw.split('.')[1] || '').length, comma = raw.includes(',') || Math.abs(val) >= 1000;
    const fmt = v => (comma ? v.toLocaleString('en-GB', { minimumFractionDigits: dec, maximumFractionDigits: dec }) : v.toFixed(dec));
    const t0 = performance.now(), dur = 1100;
    let last = null;
    el.dataset.czCounted = target;
    el.dataset.czAnimating = '1';
    function frame(now) {
      if (last !== null && n.nodeValue !== last) { delete el.dataset.czAnimating; return; }   // React changed it: stop
      const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      last = p < 1 ? (m[1] + fmt(val * e) + m[3]) : target;
      n.nodeValue = last;
      if (p < 1) requestAnimationFrame(frame); else delete el.dataset.czAnimating;
    }
    requestAnimationFrame(frame);
  }
  function countIn(root) {
    root.querySelectorAll('[data-testid="stMetricValue"], .cz-num').forEach(el => {
      if (el.dataset.czAnimating) return;
      const n = textNode(el);
      if (n && el.dataset.czCounted !== n.nodeValue) countUp(el);
    });
  }

  // ---- scroll reveal --------------------------------------------------------
  const io = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      const el = en.target;
      // layout shifts while charts load can sweep items through the viewport: confirm after it settles
      setTimeout(() => {
        const r = el.getBoundingClientRect();
        if (r.height > 0 && r.top < W.innerHeight * 0.96 && r.bottom > 0) {
          el.classList.add('cz-in');
          countIn(el);
          io.unobserve(el);
        }
      }, 250);
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -6% 0px' });

  function scan() {
    if (reduce) return;
    const els = D.querySelectorAll(SEL);
    let i = 0;
    els.forEach(el => {
      if (el.dataset.czSeen) return;
      if (el.closest('[data-testid="stSidebar"]')) return;
      if (el.closest('.st-key-cz_player')) return;
      if (el.querySelector('.cz-script')) return;
      el.dataset.czSeen = '1';
      // nested items (metric inside an element container) reveal with their container only
      const inner = el.matches('[data-testid="stElementContainer"]') && el.querySelector('[data-testid="stMetric"], .cz-clock');
      if (!inner) {
        el.style.setProperty('--cz-delay', ((i++ % 6) * 70) + 'ms');
        el.classList.add('cz-reveal');
      }
      io.observe(el);
    });
    // values that changed after a rerun (slider moved) count up again when visible
    D.querySelectorAll('.cz-in').forEach(countIn);
    D.querySelectorAll('.st-key-cz_player').forEach(countIn);
  }
  W.__czScan = scan;
  let pending = null;
  new MutationObserver(() => { clearTimeout(pending); pending = setTimeout(scan, 60); })
    .observe(D.body, { childList: true, subtree: true, characterData: true });
  scan();
})();
</script>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.html(JS, unsafe_allow_javascript=True)


def hero(title, eyebrow, sub, chips):
    chips_html = "".join(f'<span class="cz-chip">{_html.escape(c)}</span>' for c in chips)
    st.markdown(f"""<div class="cz-glass cz-hero">
  <div class="cz-eyebrow">{_html.escape(eyebrow)}</div>
  <div class="cz-title">{_html.escape(title)}</div>
  <div class="cz-sub">{_html.escape(sub)}</div>
  <div class="cz-chips">{chips_html}</div></div>""", unsafe_allow_html=True)


def banner(text):
    st.markdown(f'<div class="cz-glass cz-banner"><span>⚠️</span><div><b>Model, not wiring.</b> '
                f'{_html.escape(text)}</div></div>', unsafe_allow_html=True)


def heading(text, cap=None):
    st.markdown(f'<div class="cz-h">{_html.escape(text)}</div>'
                + (f'<div class="cz-cap">{_html.escape(cap)}</div>' if cap else ""), unsafe_allow_html=True)


def _split_dur(h):
    if h is None:
        return "&gt;72", "h"
    if h <= 0:
        return "Instant", ""
    if h < 1:
        return f"{round(h * 60)}", "min"
    if h < 10:
        return f"{h:.1f}".rstrip("0").rstrip("."), "h"
    if h < 48:
        return f"{h:.0f}", "h"
    return f"{h / 24:.1f}", "days"


def decision_clock(rows, restore_h):
    cards = []
    for r in rows:
        if r["exposed"] == 0 and r["fails_open"] == 0:
            continue
        v, u = _split_dur(r["deadline_h"])
        pill = {"missed": "fails before power returns", "beaten": "power back in time", "safe": "no failures in 72 h"}[r["status"]]
        detail = (("no backup · " if r["deadline_h"] == 0 else "") + f'{r["fails_open"]} sites fail if power stays off' if r["fails_open"] else f'{r["exposed"]} on backup, all hold')
        if r["prevented"] and r["status"] != "safe":
            detail += f' · {r["prevented"]} prevented'
        frac = 0 if r["deadline_h"] is None else max(0.04, min(1, (r["deadline_h"]) / 72))
        cards.append(f'''<div class="cz-glass cz-clock {r["status"]}">
  <div class="s">{_html.escape(r["sector"])}</div>
  <div class="v"><span class="cz-num">{v}</span><span class="u">{u}</span></div>
  <div class="d">{detail}</div><span class="pill">{pill}</span>
  <div class="bar" style="width:{frac * 100:.0f}%"></div></div>''')
    if not cards:
        st.info("No sector is exposed in this scenario.")
        return
    st.markdown('<div class="cz-clock-row">' + "".join(cards) + "</div>", unsafe_allow_html=True)


def table(df, height=None):
    """Glass HTML table (canvas data grids cannot be made translucent). Wraps long text; scrolls past height."""
    body = df.to_html(index=False, escape=True, classes="cz-table", border=0)
    style = f' style="max-height:{height}px"' if height else ""
    st.markdown(f'<div class="cz-glass cz-table-wrap"{style}>{body}</div>', unsafe_allow_html=True)


AXIS = dict(gridColor="rgba(224,225,221,0.07)", domainColor="rgba(224,225,221,0.18)", tickColor="rgba(224,225,221,0.18)",
            labelColor="#AEB8C6", titleColor="#AEB8C6", labelFont="-apple-system, Helvetica Neue, sans-serif",
            titleFont="-apple-system, Helvetica Neue, sans-serif", titleFontWeight=600)


def chart(ch):
    """Altair chart on a transparent background so the glass card shows through."""
    st.altair_chart(ch.configure(background="transparent").configure_view(strokeWidth=0).configure_axis(**AXIS)
                    .configure_legend(labelColor="#AEB8C6", titleColor="#AEB8C6", orient="top", columns=4), width="stretch")


def line_chart(df, x_title, y_title, height, colors=("#778DA9", "#FF375F", "#30D158", "#FF9F0A")):
    """df: index = x, one column per series."""
    xname = df.index.name or "x"
    long = df.reset_index().rename(columns={df.index.name or "index": xname}).melt(
        id_vars=xname, var_name="series", value_name="value")
    ch = alt.Chart(long).mark_line(point=alt.OverlayMarkDef(size=36), strokeWidth=2.6, interpolate="monotone").encode(
        x=alt.X(f"{xname}:Q", title=x_title,
                axis=alt.Axis(format="d", tickMinStep=1) if str(df.index.dtype).startswith("int") else alt.Axis()),
        y=alt.Y("value:Q", title=y_title),
        color=alt.Color("series:N", title=None, sort=list(df.columns),
                        scale=alt.Scale(domain=list(df.columns), range=list(colors)[:len(df.columns)])),
        tooltip=[xname, "series", alt.Tooltip("value:Q", format=",.1f")]).properties(height=height)
    chart(ch)


# Deep Sea palette (coolors): #0D1B2A #1B263B #415A77 #778DA9 #E0E1DD


TONE = {"red": ("#FF6482", "rgba(255,100,130,.16)"), "amber": ("#FFC450", "rgba(255,196,80,.14)"),
        "green": ("#4CE07A", "rgba(76,224,122,.14)")}


def story_card(step, i, n):
    """Caption card for the scenario player (fades in on every step)."""
    col, bg = TONE.get(step["tone"], TONE["amber"])
    e = _html.escape
    st.markdown(f"""<div class="cz-glass cz-story" style="--tone:{col}; --tone-bg:{bg}">
  <div class="cz-story-top"><span class="cz-story-chip">{e(step["chip"])}</span>
  <span class="cz-story-n">{i + 1} / {n}</span></div>
  <div class="cz-story-head">{e(step["head"])}</div>
  <div class="cz-story-num"><span class="cz-num">{e(step["num"])}</span></div>
  <div class="cz-story-unit">{e(step["unit"])}</div>
  <div class="cz-story-body">{e(step["body"])}</div></div>""", unsafe_allow_html=True)


def story_progress(story, i):
    """Progress strip: one dot per step, filled up to the current one."""
    dots = []
    for k, s_ in enumerate(story):
        cls = "on" if k < i else ("now" if k == i else "")
        lab = "Σ" if s_["chip"] == "SUMMARY" else s_["chip"].split(" ")[0]
        dots.append(f'<div class="cz-pdot {cls}"><i></i><span>{_html.escape(lab)}</span></div>')
    pct = 100 * i / max(1, len(story) - 1)
    st.markdown(f'<div class="cz-prog"><div class="cz-prog-line"><b style="width:{pct:.0f}%"></b></div>'
                + "".join(dots) + "</div>", unsafe_allow_html=True)
