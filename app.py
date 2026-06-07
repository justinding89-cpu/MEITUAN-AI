from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import os
import re
import uuid
from datetime import datetime
from urllib.parse import urlencode
from pathlib import Path
from typing import Any, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from core.agent import LocalSceneAgent
from core.models import ExecutableAction, PlanItem, PlanResult

load_dotenv()

st.set_page_config(
    page_title="TripPilot AI · 商业级行程助手",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS = """
<style>
:root {
  --bg: #f5f8ff;
  --paper: rgba(255,255,255,.92);
  --paper-solid: #fff;
  --ink: #0b1220;
  --muted: #667085;
  --muted-2: #98a2b3;
  --line: rgba(15,23,42,.09);
  --line-strong: rgba(15,23,42,.15);
  --blue: #0877ff;
  --blue-soft: #eaf4ff;
  --violet: #7257ff;
  --cyan: #22b8ff;
  --green: #10b981;
  --orange: #f97316;
  --red: #ef4444;
  --shadow: 0 22px 70px rgba(15,23,42,.08);
  --shadow-soft: 0 14px 38px rgba(15,23,42,.055);
}
[data-testid="stHeader"], footer {visibility: hidden; height: 0;}
.block-container {max-width: 1500px; padding: 1.1rem 2.2rem 2.4rem;}
[data-testid="stAppViewContainer"] {
  color: var(--ink);
  background:
    radial-gradient(circle at 8% -5%, rgba(8,119,255,.18), transparent 30%),
    radial-gradient(circle at 92% 2%, rgba(114,87,255,.16), transparent 28%),
    linear-gradient(180deg, #f8fbff 0%, #f2f6fc 100%);
}
hr {border: 0; border-top: 1px solid var(--line); margin: 18px 0;}

/* Streamlit controls */
.stTextArea textarea, .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div {
  border-radius: 18px !important;
  border: 1px solid var(--line-strong) !important;
  background: rgba(255,255,255,.94) !important;
  box-shadow: 0 10px 30px rgba(15,23,42,.035) !important;
}
.stTextArea textarea {font-size: 16px !important; line-height: 1.72 !important; padding: 18px !important;}
.stButton > button {
  border-radius: 999px;
  min-height: 3rem;
  border: 1px solid rgba(8,119,255,.16);
  background: linear-gradient(135deg, var(--blue), var(--violet));
  color: white;
  font-weight: 850;
  box-shadow: 0 12px 28px rgba(8,119,255,.22);
}
.stButton > button:hover {color: white; filter: brightness(1.04); border-color: rgba(8,119,255,.28);}
.stButton > button[kind="secondary"] {
  background: #fff;
  color: var(--ink);
  border: 1px solid var(--line-strong);
  box-shadow: none;
}
.stTabs [data-baseweb="tab-list"] {
  gap: 12px;
  padding: 10px;
  background: rgba(255,255,255,.72);
  border: 1px solid var(--line);
  border-radius: 26px;
  box-shadow: 0 14px 40px rgba(15,23,42,.05);
  margin-bottom: 18px;
}
.stTabs [data-baseweb="tab"] {
  height: 48px;
  padding: 0 22px;
  border-radius: 999px;
  font-weight: 900;
  color: #475467;
}
.stTabs [aria-selected="true"] {background: #0b1220; color: #fff;}

/* Reusable UI */
.topbar {
  display:flex; align-items:center; justify-content:space-between; gap:20px;
  border:1px solid var(--line); border-radius:28px; padding:14px 18px;
  background:rgba(255,255,255,.74); backdrop-filter: blur(18px);
  box-shadow:0 14px 42px rgba(15,23,42,.055); margin-bottom:16px;
}
.brand {display:flex; align-items:center; gap:12px; font-size:24px; font-weight:950; letter-spacing:-.045em;}
.logo {width:44px; height:44px; border-radius:15px; display:flex; align-items:center; justify-content:center; color:#fff; background:linear-gradient(135deg,var(--blue),var(--cyan) 48%,var(--violet)); box-shadow:0 16px 32px rgba(8,119,255,.24);}
.top-actions {display:flex; gap:9px; flex-wrap:wrap; justify-content:flex-end;}
.pill {display:inline-flex; align-items:center; gap:6px; padding:8px 12px; border-radius:999px; border:1px solid var(--line); background:#fff; color:#475467; font-size:12px; font-weight:850; white-space:nowrap;}
.pill.blue {background:#eff6ff; color:#175cd3; border-color:rgba(8,119,255,.14)}
.pill.green {background:#ecfdf3; color:#067647; border-color:rgba(16,185,129,.17)}
.pill.orange {background:#fff7ed; color:#c2410c; border-color:rgba(249,115,22,.16)}
.pill.dark {background:#0b1220; color:#fff; border-color:#0b1220;}

.section-card, .glass-card, .panel {
  border:1px solid var(--line);
  border-radius:32px;
  background:var(--paper);
  backdrop-filter: blur(18px);
  box-shadow:var(--shadow-soft);
  padding:24px;
}
.section-card {margin-bottom:18px;}
.section-head {display:flex; align-items:flex-start; justify-content:space-between; gap:18px; margin-bottom:18px;}
.section-head h2, .section-head h3 {margin:0; letter-spacing:-.055em; line-height:1.06;}
.section-head h2 {font-size:34px;}
.section-head h3 {font-size:25px;}
.section-head p {margin:8px 0 0; color:var(--muted); line-height:1.7; font-size:14px;}

.hero {
  position:relative; overflow:hidden; min-height:360px; border-radius:38px; padding:42px;
  color:#fff; background:linear-gradient(135deg,#071326 0%,#113e76 52%,#4f46e5 100%);
  box-shadow:0 32px 110px rgba(15,23,42,.20); margin-bottom:18px;
}
.hero:before {content:""; position:absolute; inset:0; background:radial-gradient(circle at 76% 18%, rgba(52,179,255,.30), transparent 18%), radial-gradient(circle at 86% 86%, rgba(255,255,255,.16), transparent 24%), linear-gradient(90deg,rgba(255,255,255,.07) 1px,transparent 1px), linear-gradient(180deg,rgba(255,255,255,.05) 1px,transparent 1px); background-size:auto,auto,44px 44px,44px 44px; pointer-events:none;}
.hero-grid {position:relative; z-index:1; display:grid; grid-template-columns:1.1fr .9fr; gap:32px; align-items:center;}
.eyebrow {display:inline-flex; padding:8px 12px; border:1px solid rgba(255,255,255,.18); border-radius:999px; color:rgba(255,255,255,.86); background:rgba(255,255,255,.10); font-size:13px; font-weight:850;}
.hero h1 {font-size:60px; line-height:.98; margin:18px 0 16px; letter-spacing:-.08em; font-weight:950;}
.hero p {max-width:760px; color:rgba(255,255,255,.78); line-height:1.76; font-size:17px; margin:0;}
.hero-kpis {display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-top:24px;}
.hero-kpi {padding:14px 16px; border:1px solid rgba(255,255,255,.14); border-radius:20px; background:rgba(255,255,255,.10);}
.hero-kpi b {display:block; font-size:24px; letter-spacing:-.05em;}.hero-kpi span {font-size:12px; color:rgba(255,255,255,.68)}
.mock-phone {background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.16); border-radius:32px; padding:18px; backdrop-filter:blur(14px);}
.phone-sheet {background:rgba(255,255,255,.94); color:var(--ink); border-radius:26px; padding:20px; box-shadow:0 26px 64px rgba(0,0,0,.18);}
.phone-map {height:116px; border-radius:22px; position:relative; overflow:hidden; background:linear-gradient(135deg,#e8f3ff,#f7faff); border:1px solid rgba(15,23,42,.06);}
.phone-map:before {content:""; position:absolute; inset:0; background:linear-gradient(90deg,transparent 48%,rgba(8,119,255,.28) 50%,transparent 52%), linear-gradient(155deg,transparent 44%,rgba(16,185,129,.22) 46%,transparent 48%); background-size:80px 80px,112px 112px;}
.marker {position:absolute; width:30px; height:30px; border-radius:50%; background:var(--green); color:#fff; display:flex; align-items:center; justify-content:center; font-weight:950; box-shadow:0 0 0 7px rgba(16,185,129,.12);}
.marker.m1 {left:25%; top:22%;}.marker.m2 {left:60%; top:56%;}.marker.m3 {left:78%; top:28%; background:var(--blue); box-shadow:0 0 0 7px rgba(8,119,255,.14)}
.phone-title {font-size:19px; font-weight:950; letter-spacing:-.04em; margin:16px 0 8px;}
.phone-row {display:flex; justify-content:space-between; gap:18px; padding:12px 0; border-top:1px solid var(--line);}.phone-row span {color:var(--muted); font-size:13px;}

.grid-3 {display:grid; grid-template-columns:repeat(3,1fr); gap:16px;}
.grid-4 {display:grid; grid-template-columns:repeat(4,1fr); gap:14px;}
.feature-card {position:relative; overflow:hidden; min-height:170px; padding:20px; border:1px solid var(--line); border-radius:28px; background:#fff; box-shadow:var(--shadow-soft);}
.feature-card:after {content:""; position:absolute; right:-40px; top:-40px; width:130px; height:130px; border-radius:50%; background:rgba(8,119,255,.08);}
.feature-icon {width:44px; height:44px; border-radius:16px; display:flex; align-items:center; justify-content:center; background:#eff6ff; color:#175cd3; font-weight:950; margin-bottom:14px;}
.feature-card b {display:block; font-size:20px; letter-spacing:-.045em; margin-bottom:8px;}.feature-card p {color:var(--muted); line-height:1.68; font-size:14px; margin:0;}

.kpi-card {background:#fff; border:1px solid var(--line); border-radius:24px; padding:18px; box-shadow:var(--shadow-soft);}
.kpi-label {color:var(--muted); font-size:13px; margin-bottom:8px;}.kpi-value {font-size:28px; font-weight:950; letter-spacing:-.055em;}.kpi-sub {color:var(--muted); font-size:12px; margin-top:6px;}
.digest-card {background:#fff; border:1px solid var(--line); border-radius:24px; padding:18px; box-shadow:0 12px 34px rgba(15,23,42,.045);}
.digest-title {font-weight:950; letter-spacing:-.045em; font-size:19px; margin-bottom:8px;}.digest-copy {color:var(--muted); line-height:1.72; font-size:14px;}
.chips {display:flex; flex-wrap:wrap; gap:8px; margin-top:12px;}
.sync-state {padding:15px; border-radius:22px; background:linear-gradient(135deg,#eef7ff,#f4f1ff); border:1px solid rgba(8,119,255,.12); margin-bottom:14px;}.sync-state b {display:block; margin-bottom:6px;}.sync-state span {color:var(--muted); font-size:13px; line-height:1.65;}
.small-muted {color:var(--muted); font-size:12px; line-height:1.55;}

.variant-card {position:relative; overflow:hidden; min-height:245px; border-radius:30px; padding:22px; background:#fff; border:1px solid var(--line); box-shadow:var(--shadow-soft);}
.variant-card.selected {border-color:rgba(8,119,255,.42); box-shadow:0 22px 70px rgba(8,119,255,.15);}
.variant-card:before {content:""; position:absolute; inset:0; background:radial-gradient(circle at 84% 12%, rgba(8,119,255,.13), transparent 30%); pointer-events:none;}
.variant-head {position:relative; display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:16px;}
.variant-index {width:46px; height:46px; display:flex; align-items:center; justify-content:center; border-radius:17px; background:#0b1220; color:#fff; font-weight:950;}
.variant-name {font-size:24px; font-weight:950; letter-spacing:-.05em; margin:0 0 6px;}.variant-sub {color:var(--muted); font-size:13px; line-height:1.58; min-height:42px;}
.route-line {display:flex; align-items:center; gap:8px; color:#344054; font-size:13px; margin:12px 0 6px;}.dot {width:8px; height:8px; border-radius:50%; background:var(--blue); box-shadow:0 0 0 4px rgba(8,119,255,.11);}.route-mini {color:var(--muted); font-size:13px; line-height:1.6; min-height:42px;}
.stat-row {display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-top:14px;}.stat {padding:10px; border-radius:16px; background:#f8fafc; border:1px solid var(--line);}.stat b {display:block; font-size:16px; letter-spacing:-.04em;}.stat span {color:var(--muted); font-size:11px;}

.map-hero {position:relative; min-height:220px; border-radius:32px; overflow:hidden; background:#eaf3ff; border:1px solid var(--line); box-shadow:var(--shadow-soft); margin-bottom:16px;}
.map-hero:before {content:""; position:absolute; inset:-20%; background:linear-gradient(90deg,rgba(8,119,255,.11) 1px,transparent 1px),linear-gradient(180deg,rgba(8,119,255,.11) 1px,transparent 1px),radial-gradient(circle at 38% 52%,rgba(52,179,255,.25),transparent 18%),radial-gradient(circle at 70% 44%,rgba(16,185,129,.20),transparent 17%); background-size:54px 54px,54px 54px,auto,auto; transform:rotate(-9deg);}
.map-route {position:absolute; left:13%; right:12%; top:52%; border-top:4px dashed rgba(8,119,255,.45); transform:rotate(-7deg);}.pin {position:absolute; width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center; background:#fff; border:2px solid var(--blue); color:var(--blue); font-weight:950; box-shadow:0 10px 26px rgba(8,119,255,.20);}.pin.p1{left:18%;top:34%}.pin.p2{left:54%;top:55%}.pin.p3{left:78%;top:32%}
.map-card {position:absolute; left:24px; right:24px; bottom:22px; background:rgba(255,255,255,.88); backdrop-filter:blur(14px); border:1px solid rgba(255,255,255,.75); border-radius:24px; padding:16px 18px;}.map-card b {font-size:22px; letter-spacing:-.045em;}.map-card span {display:block; color:var(--muted); font-size:13px; margin-top:6px;}
.timeline {display:flex; flex-direction:column; gap:14px;}.timeline-card {display:grid; grid-template-columns:105px 1fr; gap:16px; background:#fff; border:1px solid var(--line); border-radius:28px; padding:18px; box-shadow:0 14px 36px rgba(15,23,42,.055);}.timebox {border-radius:22px; background:#f7faff; border:1px solid rgba(8,119,255,.11); padding:13px; text-align:center; align-self:start;}.timebox b {display:block; font-size:18px; letter-spacing:-.04em;}.timebox span {font-size:12px; color:#175cd3; font-weight:850;}.item-title {font-size:23px; font-weight:950; letter-spacing:-.045em; margin:0 0 7px;}.item-meta {display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;}.meta-pill {padding:5px 9px; border-radius:999px; background:#f6f8fb; border:1px solid var(--line); color:#475467; font-size:12px; font-weight:750;}.reason {color:#475467; line-height:1.76; font-size:14px;}.action-strip {display:flex; gap:8px; flex-wrap:wrap; margin-top:12px;}.tag {padding:6px 10px; border-radius:999px; font-size:12px; font-weight:820;}.tag.action {background:#eff6ff;color:#175cd3}.tag.ready{background:#ecfdf3;color:#067647}.tag.price{background:#fff7ed;color:#c2410c}
.notice {padding:13px 14px; border-radius:18px; line-height:1.65; font-size:13px; margin:8px 0; border:1px solid var(--line);}.notice.ok {background:#ecfdf3; color:#067647; border-color:rgba(16,185,129,.18);}.notice.warn {background:#fff7ed; color:#c2410c; border-color:rgba(249,115,22,.18);}.notice.info {background:#eff6ff; color:#175cd3; border-color:rgba(8,119,255,.15);}.action-card {background:#fff; border:1px solid var(--line); border-radius:22px; padding:15px; box-shadow:0 10px 30px rgba(15,23,42,.045); margin-bottom:10px;}.cost-row {display:flex; align-items:center; justify-content:space-between; gap:10px; padding:10px 0; border-top:1px solid var(--line);}.bar {height:9px; flex:1; background:#eef2f7; border-radius:999px; overflow:hidden;}.bar > i {display:block; height:100%; background:linear-gradient(90deg,var(--blue),var(--violet)); border-radius:999px;}
.showcase-card {min-height:230px; border-radius:30px; border:1px solid var(--line); background:#fff; box-shadow:var(--shadow-soft); padding:22px; position:relative; overflow:hidden;}.showcase-card:before {content:""; position:absolute; inset:0; background:linear-gradient(135deg,rgba(8,119,255,.10),transparent 40%), radial-gradient(circle at 90% 10%, rgba(114,87,255,.12), transparent 25%); pointer-events:none;}.showcase-title {position:relative; font-size:23px; font-weight:950; letter-spacing:-.045em; margin:12px 0 8px;}.showcase-copy {position:relative; color:var(--muted); line-height:1.65; font-size:14px;}.author-card {display:grid; grid-template-columns:170px 1fr; gap:24px; align-items:center; border:1px solid var(--line); border-radius:34px; background:#fff; box-shadow:var(--shadow); padding:28px;}.avatar {width:148px; height:148px; border-radius:42px; background:linear-gradient(135deg,var(--blue),var(--cyan),var(--violet)); color:#fff; display:flex; align-items:center; justify-content:center; font-size:46px; font-weight:950; letter-spacing:-.08em; box-shadow:0 24px 54px rgba(8,119,255,.22);}.author-name {font-size:34px; font-weight:950; letter-spacing:-.06em; margin-bottom:6px;}.author-sub {color:var(--muted); font-size:15px; line-height:1.7; margin-bottom:14px;}
@media (max-width: 1080px) {.hero-grid,.grid-3,.grid-4{grid-template-columns:1fr 1fr}.author-card{grid-template-columns:1fr}.hero h1{font-size:46px}}
@media (max-width: 760px) {.block-container{padding:.8rem .9rem 2rem}.topbar{align-items:flex-start; flex-direction:column}.hero{padding:26px; border-radius:28px}.hero-grid,.hero-kpis,.grid-3,.grid-4,.stat-row,.timeline-card{grid-template-columns:1fr}.hero h1{font-size:38px}.section-head{flex-direction:column}.stTabs [data-baseweb="tab"]{padding:0 13px}.avatar{width:120px;height:120px;border-radius:32px}}

/* Compact commercial refresh */
:root {
  --bg: #f6f8fb;
  --paper: #fff;
  --ink: #101828;
  --muted: #667085;
  --muted-2: #98a2b3;
  --line: rgba(16,24,40,.10);
  --line-strong: rgba(16,24,40,.16);
  --blue: #155eef;
  --blue-soft: #eef4ff;
  --violet: #444ce7;
  --cyan: #0ba5ec;
  --green: #079455;
  --orange: #dc6803;
  --shadow: 0 16px 36px rgba(16,24,40,.08);
  --shadow-soft: 0 6px 18px rgba(16,24,40,.05);
}
.block-container {max-width: 1280px; padding: .65rem 1.25rem 1.6rem;}
[data-testid="stAppViewContainer"] {background: linear-gradient(180deg,#f8fafc 0%,#f3f6fb 100%);}
[data-testid="stVerticalBlock"] {gap: .55rem;}
* {letter-spacing: 0 !important;}
hr {margin: 10px 0;}

.stTextArea textarea, .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div {
  border-radius: 8px !important;
  box-shadow: none !important;
}
.stTextArea textarea {font-size: 14px !important; line-height: 1.55 !important; padding: 12px !important;}
.stButton > button {
  border-radius: 8px;
  min-height: 2.35rem;
  font-weight: 760;
  box-shadow: 0 6px 14px rgba(21,94,239,.15);
}
.stTabs [data-baseweb="tab-list"] {
  gap: 4px;
  padding: 4px;
  border-radius: 10px;
  box-shadow: none;
  margin-bottom: 10px;
}
.stTabs [data-baseweb="tab"] {
  height: 36px;
  padding: 0 13px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 780;
}

.topbar {
  gap: 14px;
  border-radius: 8px;
  padding: 8px 12px;
  background:#fff;
  backdrop-filter:none;
  box-shadow:var(--shadow-soft);
  margin-bottom:10px;
}
.brand {gap: 9px; font-size:19px; letter-spacing:-.02em;}
.logo {width:32px; height:32px; border-radius:8px; font-size:13px; box-shadow:none;}
.top-actions {gap:6px;}
.pill {gap:5px; padding:4px 8px; font-size:11px; font-weight:760;}

.section-card, .glass-card, .panel {
  border-radius:8px;
  background:#fff;
  backdrop-filter:none;
  box-shadow:var(--shadow-soft);
  padding:14px;
}
.section-card {margin-bottom:10px;}
.section-head {gap:12px; margin-bottom:12px;}
.section-head h2, .section-head h3 {letter-spacing:-.025em; line-height:1.16;}
.section-head h2 {font-size:24px;}
.section-head h3 {font-size:18px;}
.section-head p {margin-top:5px; line-height:1.5; font-size:13px;}

.hero {
  min-height:250px;
  border-radius:8px;
  padding:26px 28px;
  background:linear-gradient(135deg,#101828 0%,#1849a9 58%,#155eef 100%);
  box-shadow:0 18px 44px rgba(16,24,40,.16);
  margin-bottom:10px;
}
.hero:before {opacity:.55; background-size:auto,auto,36px 36px,36px 36px;}
.hero-grid {gap:22px;}
.eyebrow {padding:5px 8px; font-size:11px;}
.hero h1 {font-size:42px; line-height:1.02; margin:12px 0 10px; letter-spacing:-.045em;}
.hero p {font-size:14px; line-height:1.58;}
.hero-kpis {gap:8px; margin-top:16px;}
.hero-kpi {padding:10px 12px; border-radius:8px;}
.hero-kpi b {font-size:20px;}
.mock-phone {border-radius:8px; padding:10px;}
.phone-sheet {border-radius:8px; padding:13px; box-shadow:0 16px 34px rgba(0,0,0,.14);}
.phone-map {height:86px; border-radius:8px;}
.marker {width:24px; height:24px; font-size:12px; box-shadow:0 0 0 4px rgba(16,185,129,.12);}
.phone-title {font-size:16px; margin:11px 0 5px;}
.phone-row {padding:8px 0;}

.grid-3 {gap:10px;}
.grid-4 {gap:10px;}
.feature-card {min-height:126px; padding:13px; border-radius:8px; box-shadow:none;}
.feature-card:after, .variant-card:before, .showcase-card:before {display:none;}
.feature-icon {width:30px; height:30px; border-radius:7px; font-size:12px; margin-bottom:10px;}
.feature-card b {font-size:16px; margin-bottom:5px; letter-spacing:-.02em;}
.feature-card p {line-height:1.48; font-size:13px;}

.kpi-card {border-radius:8px; padding:12px; box-shadow:none;}
.kpi-label {font-size:12px; margin-bottom:5px;}
.kpi-value {font-size:22px; letter-spacing:-.025em;}
.kpi-sub {font-size:11px; margin-top:4px;}
.digest-card {border-radius:8px; padding:13px; box-shadow:none;}
.digest-title {font-size:16px; margin-bottom:5px; letter-spacing:-.02em;}
.digest-copy {line-height:1.55; font-size:13px;}
.chips {gap:6px; margin-top:9px;}
.sync-state {padding:11px; border-radius:8px; margin-bottom:10px;}

.variant-card {min-height:186px; border-radius:8px; padding:13px; box-shadow:none;}
.variant-card.selected {box-shadow:0 8px 20px rgba(21,94,239,.12);}
.variant-head {gap:9px; margin-bottom:10px;}
.variant-index {width:34px; height:34px; border-radius:8px; font-size:13px;}
.variant-name {font-size:18px; margin-bottom:4px; letter-spacing:-.025em;}
.variant-sub {font-size:12px; line-height:1.45; min-height:34px;}
.route-line {gap:6px; font-size:12px; margin:9px 0 4px;}
.route-mini {font-size:12px; line-height:1.45; min-height:34px;}
.stat-row {gap:6px; margin-top:10px;}
.stat {padding:7px; border-radius:7px;}
.stat b {font-size:14px;}

.map-hero {min-height:166px; border-radius:8px; box-shadow:none; margin-bottom:10px;}
.map-hero:before {background-size:42px 42px,42px 42px,auto,auto;}
.map-route {border-top-width:3px;}
.pin {width:28px; height:28px; font-size:12px; box-shadow:0 7px 16px rgba(21,94,239,.15);}
.map-card {left:14px; right:14px; bottom:12px; border-radius:8px; padding:11px 12px;}
.map-card b {font-size:17px; letter-spacing:-.02em;}
.map-card span {font-size:12px; margin-top:4px;}
.timeline {gap:9px;}
.timeline-card {grid-template-columns:86px 1fr; gap:12px; border-radius:8px; padding:12px; box-shadow:none;}
.timebox {border-radius:8px; padding:9px;}
.timebox b {font-size:15px;}
.timebox span {font-size:10px;}
.item-title {font-size:17px; margin-bottom:5px; letter-spacing:-.02em;}
.item-meta {gap:6px; margin-bottom:7px;}
.meta-pill {padding:3px 7px; font-size:11px;}
.reason {line-height:1.58; font-size:13px;}
.action-strip {gap:6px; margin-top:9px;}
.tag {padding:4px 8px; font-size:11px;}
.notice {padding:10px 11px; border-radius:8px; line-height:1.5; margin:6px 0;}
.action-card {border-radius:8px; padding:11px; box-shadow:none; margin-bottom:7px;}
.cost-row {padding:8px 0;}
.bar {height:7px;}
.receipt-panel {margin-top:12px; border:1px solid var(--line); border-radius:8px; background:#fff; box-shadow:var(--shadow-soft); padding:14px;}
.receipt-panel .section-head {margin-bottom:10px;}
.receipt-list {display:flex; flex-direction:column; gap:8px;}
.receipt-card {border:1px solid rgba(16,185,129,.18); background:#ecfdf3; border-radius:8px; padding:11px 12px;}
.receipt-card.warn {border-color:rgba(249,115,22,.18); background:#fff7ed;}
.receipt-top {display:flex; align-items:flex-start; justify-content:space-between; gap:10px; margin-bottom:7px;}
.receipt-title {font-weight:850; color:#067647; line-height:1.35;}
.receipt-card.warn .receipt-title {color:#c2410c;}
.receipt-state {flex:0 0 auto; padding:2px 7px; border-radius:999px; background:#fff; border:1px solid rgba(16,24,40,.08); font-size:11px; font-weight:850; color:#344054;}
.receipt-json {color:#667085; font-size:12px; line-height:1.55; word-break:break-word; margin:0;}
.route-detail-panel {overflow-y:auto; border:1px solid var(--line); border-radius:8px; background:#fff; box-shadow:var(--shadow-soft); padding:16px;}
.route-detail-panel::-webkit-scrollbar {width:8px;}
.route-detail-panel::-webkit-scrollbar-thumb {background:#d0d5dd; border-radius:999px;}
.route-detail-panel::-webkit-scrollbar-track {background:#f2f4f7; border-radius:999px;}
.route-detail-top {display:flex; justify-content:space-between; align-items:flex-start; gap:12px; padding-bottom:12px; border-bottom:1px solid var(--line);}
.route-detail-kicker {color:#155eef; font-size:12px; font-weight:850; margin-bottom:5px;}
.route-detail-top h3 {font-size:21px; line-height:1.25; margin:0;}
.route-overview, .route-section {padding:12px 0; border-bottom:1px solid var(--line);}
.route-overview b, .route-section > b {display:block; font-size:14px; margin-bottom:6px;}
.route-overview p, .route-section p {color:var(--muted); font-size:13px; line-height:1.58; margin:4px 0;}
.route-step {display:grid; grid-template-columns:30px 1fr; gap:10px; padding:10px 0; border-top:1px dashed rgba(16,24,40,.10);}
.route-step:first-of-type {border-top:0;}
.step-index {width:26px; height:26px; border-radius:50%; background:#101828; color:#fff; display:flex; align-items:center; justify-content:center; font-size:12px; font-weight:900;}
.step-head {display:flex; justify-content:space-between; gap:10px; font-size:14px; line-height:1.35;}
.step-head span {color:#155eef; font-size:11px; font-weight:850; white-space:nowrap;}
.step-sub {color:#475467; font-size:12px; margin-top:4px;}
.step-copy {color:#667085; font-size:12px; line-height:1.55; margin-top:5px;}
.route-metrics {display:grid; grid-template-columns:repeat(4,1fr); gap:8px;}
.route-metrics div {background:#f8fafc; border:1px solid var(--line); border-radius:8px; padding:9px;}
.route-metrics span {display:block; color:var(--muted); font-size:11px; margin-bottom:4px;}
.route-metrics b {font-size:15px;}
.detail-list {margin:0; padding-left:18px; color:#344054; font-size:13px; line-height:1.65;}
.detail-list li {margin:5px 0;}
.detail-list span {display:block; color:var(--muted); font-size:12px;}

div[data-testid="stDialog"] div[role="dialog"] {
  border-radius:18px;
  border:1px solid rgba(16,24,40,.10);
  box-shadow:0 24px 80px rgba(16,24,40,.22);
}
div[data-testid="stDialog"] h2 {
  font-size:22px;
  font-weight:900;
}
.case-dialog-hero {
  border:1px solid rgba(21,94,239,.12);
  border-radius:12px;
  background:linear-gradient(135deg,#f8fbff 0%,#eef4ff 58%,#f8fafc 100%);
  padding:16px;
  margin-bottom:12px;
}
.case-dialog-kicker {color:#155eef; font-size:12px; font-weight:850; margin-bottom:6px;}
.case-dialog-title {font-size:24px; font-weight:950; line-height:1.18; margin-bottom:8px;}
.case-route-line {color:#475467; font-size:13px; line-height:1.6;}
.case-dialog-meta {display:flex; flex-wrap:wrap; gap:7px; margin-top:12px;}
.case-dialog-meta span {
  border:1px solid rgba(16,24,40,.08);
  background:#fff;
  border-radius:999px;
  padding:5px 9px;
  color:#344054;
  font-size:12px;
  font-weight:760;
}
.case-timeline-only {display:flex; flex-direction:column; gap:10px; max-height:58vh; overflow-y:auto; padding-right:4px;}
.case-timeline-only::-webkit-scrollbar {width:7px;}
.case-timeline-only::-webkit-scrollbar-thumb {background:#d0d5dd; border-radius:999px;}
.case-timeline-item {
  display:grid;
  grid-template-columns:86px 28px 1fr;
  gap:12px;
  border:1px solid var(--line);
  background:#fff;
  border-radius:12px;
  padding:13px;
  box-shadow:0 10px 24px rgba(16,24,40,.055);
}
.case-timebox {
  align-self:start;
  border-radius:10px;
  border:1px solid rgba(21,94,239,.12);
  background:#f8fbff;
  padding:9px;
  text-align:center;
}
.case-timebox span {display:block; color:#155eef; font-size:10px; font-weight:900;}
.case-timebox b {display:block; font-size:16px; margin:3px 0; color:#101828;}
.case-timebox small {color:#155eef; font-size:10px; font-weight:850;}
.case-node {position:relative; display:flex; justify-content:center;}
.case-node:after {content:""; position:absolute; top:30px; bottom:-24px; width:2px; background:#e4e7ec;}
.case-timeline-item:last-child .case-node:after {display:none;}
.case-dot {
  position:relative;
  z-index:1;
  width:28px;
  height:28px;
  border-radius:50%;
  background:#101828;
  color:#fff;
  display:flex;
  align-items:center;
  justify-content:center;
  font-size:12px;
  font-weight:900;
}
.case-item-title {font-size:17px; font-weight:900; line-height:1.35; margin-bottom:7px;}
.case-item-meta {display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px;}
.case-item-meta span {
  border-radius:999px;
  border:1px solid var(--line);
  background:#f8fafc;
  color:#475467;
  padding:3px 7px;
  font-size:11px;
  font-weight:760;
}
.case-item-copy {color:#667085; font-size:13px; line-height:1.6; margin:0;}

.showcase-card {min-height:166px; border-radius:8px; padding:13px; box-shadow:none;}
.showcase-card.selected {border-color:rgba(21,94,239,.42); box-shadow:0 8px 20px rgba(21,94,239,.12);}
.showcase-title {font-size:17px; margin:9px 0 5px; letter-spacing:-.02em;}
.showcase-copy {line-height:1.5; font-size:13px;}
.author-card {grid-template-columns:112px 1fr; gap:16px; border-radius:8px; box-shadow:var(--shadow-soft); padding:16px;}
.avatar {width:96px; height:96px; border-radius:10px; font-size:30px; box-shadow:none;}
.author-name {font-size:24px; letter-spacing:-.03em;}
.author-sub {font-size:13px; line-height:1.5; margin-bottom:10px;}

/* Enterprise product polish */
:root {
  --bg: #f5f7fb;
  --paper: #ffffff;
  --paper-soft: #f8fafc;
  --ink: #0f172a;
  --muted: #5f6b7a;
  --muted-2: #8a94a6;
  --line: rgba(15,23,42,.10);
  --line-strong: rgba(15,23,42,.16);
  --blue: #1d4ed8;
  --blue-soft: #eff6ff;
  --violet: #6d28d9;
  --cyan: #0f766e;
  --green: #047857;
  --orange: #b45309;
  --shadow: 0 18px 45px rgba(15,23,42,.08);
  --shadow-soft: 0 8px 24px rgba(15,23,42,.055);
}
.block-container {max-width: 1360px; padding: .75rem 1.35rem 1.8rem;}
[data-testid="stAppViewContainer"] {background:#f5f7fb;}
[data-testid="stVerticalBlock"] {gap:.7rem;}
.stButton > button {
  border-radius:10px;
  min-height:2.55rem;
  background:#fff;
  color:#334155;
  border:1px solid rgba(15,23,42,.14);
  box-shadow:none;
  font-weight:800;
}
.stButton > button:hover {
  background:#f8fafc;
  color:#0f172a;
  border-color:rgba(15,23,42,.22);
  filter:none;
}
.stButton > button:focus {
  box-shadow:0 0 0 3px rgba(15,23,42,.06) !important;
}
.stButton > button[kind="primary"],
.stButton button[data-testid="stBaseButton-primary"] {
  background:#fff !important;
  color:#334155 !important;
  border:1px solid rgba(15,23,42,.14) !important;
  box-shadow:none !important;
}
.stButton > button[kind="primary"]:hover,
.stButton button[data-testid="stBaseButton-primary"]:hover {
  background:#f8fafc !important;
  color:#0f172a !important;
  border-color:rgba(15,23,42,.22) !important;
}
.stButton > button[kind="secondary"],
.stButton button[data-testid="stBaseButton-secondary"] {
  background:#fff !important;
  color:#334155 !important;
  border:1px solid rgba(15,23,42,.14) !important;
  box-shadow:none !important;
}
.stButton > button[kind="secondary"]:hover,
.stButton button[data-testid="stBaseButton-secondary"]:hover {
  background:#f8fafc !important;
  color:#0f172a !important;
  border-color:rgba(15,23,42,.22) !important;
}
.stButton > button:disabled,
.stButton button[disabled] {
  background:#f1f5f9 !important;
  color:#64748b !important;
  border:1px solid rgba(15,23,42,.10) !important;
  box-shadow:none !important;
}
.stTabs [data-baseweb="tab-list"] {
  border-radius:14px;
  padding:6px;
  background:#fff;
  border:1px solid rgba(15,23,42,.09);
  box-shadow:0 8px 24px rgba(15,23,42,.045);
}
.stTabs [data-baseweb="tab"] {
  height:42px;
  border-radius:10px;
  padding:0 18px;
  font-size:14px;
  font-weight:780;
}
.stTabs [aria-selected="true"] {
  background:#0f172a;
  color:#fff;
}
.topbar {
  border-radius:14px;
  padding:13px 16px;
  background:#fff;
  border:1px solid rgba(15,23,42,.09);
  box-shadow:0 12px 30px rgba(15,23,42,.055);
}
.brand {gap:12px; font-size:20px; letter-spacing:0;}
.brand-sub {display:block; margin-top:2px; color:#667085; font-size:12px; font-weight:700;}
.logo {
  width:38px;
  height:38px;
  border-radius:10px;
  background:#0f172a;
  box-shadow:none;
}
.top-actions .pill {background:#f8fafc;}
.top-actions .pill.blue {background:#eff6ff;}
.pill {border-radius:999px; padding:5px 9px; font-size:12px; font-weight:760;}
.section-card, .glass-card, .panel {
  border-radius:14px;
  border:1px solid rgba(15,23,42,.09);
  background:#fff;
  box-shadow:0 8px 24px rgba(15,23,42,.045);
  padding:20px;
}
.section-card {margin-bottom:14px;}
.section-head {align-items:center; margin-bottom:16px;}
.section-head h2 {font-size:28px; line-height:1.16;}
.section-head h3 {font-size:20px; line-height:1.2;}
.section-head p {max-width:820px; color:#5f6b7a; font-size:14px; line-height:1.65;}
.hero {
  min-height:312px;
  border-radius:18px;
  padding:34px;
  color:var(--ink);
  background:linear-gradient(180deg,#fff 0%,#f8fafc 100%);
  border:1px solid rgba(15,23,42,.09);
  box-shadow:0 20px 52px rgba(15,23,42,.08);
}
.hero:before {display:none;}
.hero-grid {grid-template-columns:.95fr 1.05fr; gap:32px;}
.eyebrow {
  color:#1d4ed8;
  background:#eff6ff;
  border:1px solid rgba(29,78,216,.14);
  border-radius:999px;
  padding:6px 10px;
  font-size:12px;
}
.hero h1 {
  max-width:700px;
  color:#0f172a;
  font-size:46px;
  line-height:1.05;
  margin:16px 0 13px;
  font-weight:950;
}
.hero p {
  color:#475467;
  font-size:16px;
  line-height:1.72;
}
.hero-kpis {
  display:grid;
  grid-template-columns:repeat(3,minmax(0,1fr));
  gap:0;
  margin-top:24px;
  border:1px solid rgba(15,23,42,.09);
  border-radius:16px;
  background:#fff;
  overflow:hidden;
  box-shadow:0 12px 30px rgba(15,23,42,.045);
}
.hero-kpi {
  position:relative;
  min-height:126px;
  padding:18px 20px;
  border:0;
  border-right:1px solid rgba(15,23,42,.08);
  background:linear-gradient(180deg,#fff 0%,#fbfcfe 100%);
}
.hero-kpi:last-child {border-right:0;}
.hero-kpi small {
  display:inline-flex;
  align-items:center;
  height:22px;
  padding:0 8px;
  border-radius:999px;
  background:#f1f5f9;
  color:#475569;
  font-size:11px;
  font-weight:850;
  margin-bottom:15px;
}
.hero-kpi b {
  display:block;
  color:#0f172a;
  font-size:30px;
  line-height:1.05;
  font-weight:950;
  margin-bottom:8px;
}
.hero-kpi span {
  display:block;
  color:#64748b;
  font-size:13px;
  line-height:1.5;
}
.mock-phone {
  background:#fff;
  border:1px solid rgba(15,23,42,.09);
  border-radius:16px;
  padding:14px;
  box-shadow:0 18px 45px rgba(15,23,42,.10);
}
.phone-sheet {
  border-radius:12px;
  border:1px solid rgba(15,23,42,.08);
  box-shadow:none;
  padding:16px;
}
.phone-map {
  height:108px;
  border-radius:10px;
  background:#eef2f7;
}
.phone-map:before {opacity:.62;}
.marker {box-shadow:0 0 0 5px rgba(4,120,87,.12);}
.phone-title {font-size:18px; margin:14px 0 6px;}
.phone-row {padding:11px 0;}
.phone-row b {color:#0f172a;}
.phone-row span {font-size:13px; color:#5f6b7a;}
.grid-3 {gap:14px;}
.feature-card {
  min-height:178px;
  border-radius:14px;
  padding:18px;
  border:1px solid rgba(15,23,42,.09);
  background:#fff;
  box-shadow:0 8px 24px rgba(15,23,42,.04);
}
.feature-card:after {display:none;}
.feature-card:hover {
  border-color:rgba(29,78,216,.24);
  box-shadow:0 14px 34px rgba(15,23,42,.075);
}
.feature-icon {
  width:34px;
  height:34px;
  border-radius:9px;
  background:#f1f5f9;
  color:#0f172a;
  font-size:12px;
}
.feature-card b {font-size:18px; margin-bottom:8px;}
.feature-card p {color:#5f6b7a; font-size:13px; line-height:1.62;}
.digest-card, .variant-card, .showcase-card, .timeline-card, .action-card, .kpi-card {
  border-radius:14px;
  border-color:rgba(15,23,42,.09);
  box-shadow:0 8px 22px rgba(15,23,42,.04);
}
.variant-card.selected {border-color:rgba(29,78,216,.26); box-shadow:0 10px 26px rgba(15,23,42,.065);}

@media (max-width: 1080px) {
  .hero h1 {font-size:36px;}
  .hero-grid,.grid-3,.grid-4 {grid-template-columns:1fr 1fr;}
}
@media (max-width: 760px) {
  .block-container {padding:.55rem .7rem 1.3rem;}
  .topbar {align-items:flex-start; flex-direction:column;}
  .hero {padding:18px; border-radius:10px;}
  .hero-grid,.hero-kpis,.grid-3,.grid-4,.stat-row,.timeline-card {grid-template-columns:1fr;}
  .hero-kpi {border-right:0; border-bottom:1px solid rgba(15,23,42,.08);}
  .hero-kpi:last-child {border-bottom:0;}
  .route-metrics {grid-template-columns:1fr 1fr;}
  .hero h1 {font-size:30px;}
  .section-head {flex-direction:column;}
  .stTabs [data-baseweb="tab"] {padding:0 9px;}
  .avatar {width:82px;height:82px;border-radius:10px;}
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def install_translation_guard() -> None:
    """Keep browser auto-translation from mutating Streamlit's React DOM."""
    components.html(
        """
        <script>
        (function () {
          function protect(doc) {
            if (!doc) return;
            try {
              doc.documentElement.setAttribute("lang", "zh-CN");
              doc.documentElement.setAttribute("translate", "no");
              doc.documentElement.classList.add("notranslate");
              if (doc.body) {
                doc.body.setAttribute("translate", "no");
                doc.body.classList.add("notranslate");
              }
              var app = doc.querySelector('[data-testid="stAppViewContainer"]');
              if (app) {
                app.setAttribute("translate", "no");
                app.classList.add("notranslate");
              }
              if (doc.head && !doc.querySelector('meta[name="google"]')) {
                var meta = doc.createElement("meta");
                meta.setAttribute("name", "google");
                meta.setAttribute("content", "notranslate");
                doc.head.appendChild(meta);
              }
            } catch (err) {}
          }

          protect(document);
          try { protect(window.parent.document); } catch (err) {}
        })();
        </script>
        """,
        height=0,
        scrolling=False,
    )


install_translation_guard()

DEFAULT_PROMPT = """周六下午2点，从人民广场出发，4个人朋友聚会，想在上海玩4-6小时。希望路线不要太累，先玩一个有上海辨识度的地方，再找不用排太久的餐厅吃饭，饭后可以看夜景或散步。预算每人300，不吃太辣。请帮我把票、餐位、路线和通知都安排好。"""

SIDEBAR_AREAS = [
    "人民广场", "上海", "外滩", "陆家嘴", "东方明珠", "南京东路", "南京西路", "静安寺", "徐家汇",
    "新天地", "陕西南路", "上生新所", "北外滩", "苏州河", "徐汇滨江", "上海科技馆",
    "上海博物馆", "豫园", "五角场", "同济大学", "虹桥", "上海虹桥站", "浦东机场",
]
SIDEBAR_START_TIMES = ["09:30", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00", "19:00"]
SIDEBAR_RELATIONS = ["朋友", "亲子", "情侣", "老人同行"]
DEFAULT_SIDEBAR_VALUES: Dict[str, Any] = {
    "start_area": "人民广场",
    "start_time": "14:00",
    "window_hours": 5.0,
    "party_size": 4,
    "budget_per_person": 300,
    "relation": "朋友",
}

VARIANT_BLUEPRINTS = [
    {
        "name": "城市经典",
        "short": "优先地标辨识度、动线稳定、适合第一次来上海或朋友聚会。",
        "instruction": "优先选择上海辨识度最高、路线稳定、排队风险低的城市经典方案，适合朋友聚会和第一次到访。",
        "tag": "推荐",
    },
    {
        "name": "轻松省心",
        "short": "少走路、少等待、餐位稳，适合带老人/孩子或不想太累。",
        "instruction": "优先选择少走路、交通短、餐位稳、室内/低体力的轻松方案，尽量降低排队和临时变动。",
        "tag": "低风险",
    },
    {
        "name": "小众质感",
        "short": "更偏海派街区、拍照、夜景或安静散步，避免普通游客路线。",
        "instruction": "优先选择小众、海派、拍照、文艺或夜景散步路线，尽量与前两个方案不重复。",
        "tag": "差异化",
    },
]

SHOWCASE = [
    {
        "title": "上海朋友聚会 · 夜景散步",
        "tag": "城市经典",
        "copy": "人民广场出发，先地标体验，再安排不辣餐厅，最后外滩/滨江夜景收尾，适合 4-6 小时轻路线。",
        "prompt": "周六下午2点，从人民广场出发，4个人朋友聚会，想在上海玩4-6小时。先玩一个有上海辨识度的地方，再找不用排太久的不辣餐厅，饭后可以看夜景或散步。预算每人300。",
        "overrides": {"start_area": "人民广场", "start_time": "14:00", "window_hours": 5.0, "party_size": 4, "budget_per_person": 300, "relation": "朋友"},
        "blueprint_index": 0,
    },
    {
        "title": "亲子雨天 · 室内低体力",
        "tag": "低风险",
        "copy": "自动识别孩子、雨天、少走路需求，优先博物馆/商场/可订位餐厅，减少排队和户外暴晒。",
        "prompt": "周末雨天，从人民广场出发，2个大人带1个孩子在上海玩4-5小时。希望室内、少走路、少排队，中间安排适合孩子的体验，再找可订位餐厅吃饭，预算每人220。",
        "overrides": {"start_area": "人民广场", "start_time": "13:30", "window_hours": 4.5, "party_size": 3, "budget_per_person": 220, "relation": "亲子"},
        "blueprint_index": 1,
    },
    {
        "title": "小众海派 · 拍照咖啡",
        "tag": "差异化",
        "copy": "选择徐汇滨江、武康路、思南公馆等质感街区，适合约会、拍照和安静聊天。",
        "prompt": "周六下午3点，从武康路出发，2个人约会，想走小众海派路线，适合拍照、咖啡和安静聊天，4-5小时，不想去太游客化的地方，预算每人350。",
        "overrides": {"start_area": "武康路", "start_time": "15:00", "window_hours": 4.5, "party_size": 2, "budget_per_person": 350, "relation": "情侣"},
        "blueprint_index": 2,
    },
]

ROUTE_PANEL_HEIGHT = 430
ROUTE_MAP_STAGE_WIDTH = 1800
ROUTE_MAP_STAGE_HEIGHT = 920
SHANGHAI_CENTER = (31.2304, 121.4737)

# The scene database stores POI names and areas, but not coordinates. This UI
# lookup keeps the planning logic untouched while placing generated steps on a
# real Shanghai map.
PLACE_COORDS: Dict[str, Tuple[float, float]] = {
    "p001": (31.2397, 121.4998),
    "p002": (31.2400, 121.4903),
    "p003": (31.1440, 121.6570),
    "p004": (31.2365, 121.4689),
    "p005": (31.2209, 121.5415),
    "p006": (31.2272, 121.4920),
    "p007": (31.2302, 121.4753),
    "p008": (31.2335, 121.5055),
    "p009": (31.2280, 121.5002),
    "p010": (31.2354, 121.4905),
    "p011": (31.2137, 121.4380),
    "p012": (31.2196, 121.4753),
    "p013": (31.2497, 121.4490),
    "p014": (31.2051, 121.4863),
    "p015": (30.9146, 121.9288),
    "p016": (31.2167, 121.5520),
    "p017": (31.2230, 121.4458),
    "p018": (31.2252, 121.4572),
    "p019": (31.1926, 121.4363),
    "p020": (31.1976, 121.3683),
    "p021": (31.2221, 121.3975),
    "p022": (31.2115, 121.4208),
    "p023": (31.2229, 121.4289),
    "p024": (31.2265, 121.4964),
    "p025": (31.2375, 121.5013),
    "p026": (31.2372, 121.5018),
    "p027": (31.2336, 121.5140),
    "p028": (31.1530, 121.4800),
    "p029": (31.1532, 121.4808),
    "p030": (30.9146, 121.9288),
    "p031": (31.3193, 121.5130),
    "p032": (31.2440, 121.4240),
    "p033": (31.2315, 121.4755),
    "p034": (31.0965, 121.1900),
    "p035": (31.1860, 121.4260),
    "p036": (31.0170, 121.3200),
    "p037": (31.1572, 121.3490),
    "p038": (31.3830, 121.2490),
    "p039": (31.1530, 121.4805),
    "p040": (31.1000, 121.1850),
    "p041": (31.2406, 121.5064),
    "p042": (31.2396, 121.4979),
    "p043": (31.2397, 121.5010),
    "p044": (31.2335, 121.5055),
    "p045": (31.2365, 121.5025),
    "p046": (31.2418, 121.4971),
    "p047": (31.0596, 121.7285),
    "p048": (31.0460, 121.7160),
    "p049": (31.1830, 121.4890),
    "p050": (31.1860, 121.4900),
    "p051": (31.1865, 121.4885),
    "p052": (31.1540, 121.4840),
    "p053": (31.2180, 121.5410),
    "p054": (31.1500, 121.6600),
    "p055": (30.9320, 121.1580),
    "p056": (30.9090, 121.9350),
    "p057": (31.1520, 121.4500),
    "p058": (31.1100, 121.0550),
    "p059": (31.2295, 121.4652),
    "p060": (31.1915, 121.4360),
    "p061": (31.1920, 121.4375),
    "p062": (31.1900, 121.4380),
    "p063": (31.2004, 121.4298),
    "p064": (31.2060, 121.4490),
    "p065": (31.2078, 121.4457),
    "p066": (31.2128, 121.4390),
    "p067": (31.2142, 121.4670),
    "p068": (31.2250, 121.4568),
    "p069": (31.2200, 121.4740),
    "p070": (31.2308, 121.4742),
    "p071": (31.2320, 121.4850),
    "p072": (31.2400, 121.4910),
    "p073": (31.2484, 121.4960),
    "p074": (31.2490, 121.4650),
    "p075": (31.2432, 121.4700),
    "p076": (31.2592, 121.4860),
    "p077": (31.2575, 121.4850),
    "p078": (31.2510, 121.4848),
    "p079": (31.2720, 121.4830),
    "p080": (31.2705, 121.5290),
    "p081": (31.3060, 121.5120),
    "p082": (31.2980, 121.5140),
    "p083": (31.2708, 121.5298),
    "p084": (31.2640, 121.5250),
    "p085": (31.2420, 121.4430),
    "p086": (31.2365, 121.4689),
    "p087": (31.3070, 121.4680),
    "p088": (31.2445, 121.4680),
    "p089": (31.2140, 121.4480),
    "p090": (31.2221, 121.3975),
    "东方明珠广播电视塔": (31.2397, 121.4998),
    "外滩万国建筑博览群": (31.2400, 121.4903),
    "上海中心大厦观光厅": (31.2335, 121.5055),
    "上海博物馆人民广场馆": (31.2302, 121.4753),
    "南京东路步行街": (31.2354, 121.4905),
    "黄浦江游览": (31.2280, 121.5002),
    "豫园与城隍庙": (31.2272, 121.4920),
    "新天地石库门街区": (31.2196, 121.4753),
    "张园": (31.2252, 121.4572),
    "武康路-安福路街区": (31.2137, 121.4380),
    "徐汇滨江": (31.1786, 121.4590),
}

AREA_COORDS: Dict[str, Tuple[float, float]] = {
    "上海": SHANGHAI_CENTER,
    "人民广场": (31.2304, 121.4737),
    "黄河路": (31.2325, 121.4700),
    "外滩": (31.2400, 121.4903),
    "陆家嘴": (31.2382, 121.5017),
    "东方明珠": (31.2397, 121.4998),
    "南京东路": (31.2354, 121.4905),
    "南京西路": (31.2290, 121.4570),
    "静安寺": (31.2230, 121.4458),
    "张园": (31.2252, 121.4572),
    "徐家汇": (31.1926, 121.4363),
    "新天地": (31.2196, 121.4753),
    "淮海中路": (31.2180, 121.4585),
    "思南路": (31.2142, 121.4670),
    "瑞金二路": (31.2115, 121.4645),
    "陕西南路": (31.2166, 121.4588),
    "上生新所": (31.2115, 121.4208),
    "延安西路": (31.2115, 121.4208),
    "愚园路": (31.2229, 121.4289),
    "武夷路": (31.2160, 121.4240),
    "武康路": (31.2137, 121.4380),
    "衡山路": (31.2027, 121.4468),
    "汾阳路": (31.2110, 121.4540),
    "衡复风貌区": (31.2137, 121.4380),
    "徐汇滨江": (31.1786, 121.4590),
    "龙华": (31.1720, 121.4520),
    "龙吴路": (31.1600, 121.4500),
    "北外滩": (31.2477, 121.5025),
    "苏州河": (31.2440, 121.4600),
    "苏河湾": (31.2445, 121.4680),
    "莫干山路": (31.2497, 121.4490),
    "提篮桥": (31.2540, 121.4980),
    "四川中路": (31.2420, 121.4865),
    "四川北路": (31.2575, 121.4850),
    "虹口": (31.2630, 121.4870),
    "虹口足球场": (31.2727, 121.4790),
    "杨浦滨江": (31.2705, 121.5290),
    "五角场": (31.2980, 121.5140),
    "大学路": (31.3060, 121.5120),
    "世纪公园": (31.2167, 121.5520),
    "上海科技馆": (31.2209, 121.5415),
    "世纪大道": (31.2300, 121.5230),
    "浦东美术馆": (31.2406, 121.5064),
    "十六铺码头": (31.2280, 121.5002),
    "豫园": (31.2272, 121.4920),
    "老西门": (31.2205, 121.4865),
    "广东路": (31.2315, 121.4855),
    "福州路": (31.2350, 121.4850),
    "云南南路": (31.2262, 121.4810),
    "打浦桥": (31.2055, 121.4688),
    "南浦大桥": (31.2051, 121.4863),
    "世博源": (31.1860, 121.4900),
    "世博文化公园": (31.1830, 121.4890),
    "前滩": (31.1530, 121.4800),
    "虹桥": (31.1940, 121.3260),
    "虹桥天地": (31.1945, 121.3180),
    "古北": (31.1940, 121.4030),
    "长风公园": (31.2221, 121.3975),
    "长寿路": (31.2400, 121.4385),
    "真如": (31.2500, 121.4070),
    "七宝": (31.1572, 121.3490),
    "七宝/航华": (31.1572, 121.3490),
    "闵行": (31.1120, 121.3810),
    "川沙": (31.1900, 121.7040),
    "临港": (30.9146, 121.9288),
    "滴水湖": (30.9090, 121.9350),
    "朱家角": (31.1100, 121.0550),
    "青浦": (31.1500, 121.1250),
    "松江": (31.0320, 121.2270),
    "佘山": (31.0965, 121.1900),
    "嘉定": (31.3830, 121.2490),
    "安亭": (31.2960, 121.1640),
    "南翔": (31.2990, 121.3150),
    "宝山": (31.4050, 121.4890),
    "顾村": (31.3450, 121.3800),
    "高桥": (31.3500, 121.5700),
    "浦江镇": (31.0850, 121.5150),
    "奉贤": (30.9200, 121.4700),
    "奉贤海湾": (30.8200, 121.5200),
    "海湾": (30.8200, 121.5200),
    "金山": (30.7420, 121.3410),
    "枫泾": (30.8900, 121.0100),
    "枫泾/金山": (30.8900, 121.0100),
    "崇明": (31.6230, 121.3970),
    "长兴岛": (31.3830, 121.7300),
}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)

SHARE_STORE_PATH = Path(__file__).resolve().parent / "data" / "share_confirmations.json"


def load_share_store() -> Dict[str, Any]:
    if not SHARE_STORE_PATH.exists():
        return {}
    try:
        return json.loads(SHARE_STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_share_store(store: Dict[str, Any]) -> None:
    SHARE_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SHARE_STORE_PATH.write_text(
        json.dumps(store, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_share_link(token: str) -> str:
    base_url = os.getenv("PUBLIC_SHARE_BASE_URL", "http://localhost:8501").rstrip("/")
    return f"{base_url}?{urlencode({'share': token})}"

def render_copy_link_button(link: str, button_text: str = "一键复制微信分享链接") -> None:
    safe_link = json.dumps(link, ensure_ascii=False)

    components.html(
        f"""
        <div style="display:flex; gap:10px; align-items:center; width:100%;">
            <input
                id="shareLinkInput"
                value={safe_link}
                readonly
                style="
                    flex:1;
                    padding:12px 14px;
                    border:1px solid #d1d5db;
                    border-radius:12px;
                    font-size:14px;
                    color:#334155;
                "
            />
            <button
                onclick="copyShareLink()"
                style="
                    padding:12px 18px;
                    border:none;
                    border-radius:12px;
                    background:#22c55e;
                    color:white;
                    font-weight:700;
                    cursor:pointer;
                    white-space:nowrap;
                "
            >
                {button_text}
            </button>
        </div>

        <div id="copyTip" style="margin-top:8px; color:#16a34a; font-size:14px; display:none;">
            ✅ 已复制，可以直接粘贴到微信发送
        </div>

        <script>
        function copyShareLink() {{
            const input = document.getElementById("shareLinkInput");
            const tip = document.getElementById("copyTip");

            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(input.value).then(function() {{
                    tip.style.display = "block";
                }});
            }} else {{
                input.select();
                input.setSelectionRange(0, 99999);
                document.execCommand("copy");
                tip.style.display = "block";
            }}
        }}
        </script>
        """,
        height=90,
    )

def create_share_record(result: PlanResult, active_index: int, participants: List[str]) -> str:
    token = uuid.uuid4().hex[:12]

    record = {
        "token": token,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "active_index": active_index,
        "title": result.title,
        "summary": result.summary,
        "share_text": result.share_text,
        "profile": {
            "city": result.profile.city,
            "start_area": result.profile.start_area,
            "start_time": result.profile.start_time,
            "window_hours": result.profile.window_hours,
            "party_size": result.profile.party_size,
            "relation": result.profile.relation,
            "budget_per_person": result.profile.budget_per_person,
        },
        "items": [
            {
                "title": item.title,
                "place_name": item.place_name,
                "area": item.area,
                "start": item.start,
                "end": item.end,
                "kind": item.kind,
                "reason": item.reason,
                "price": item.price,
            }
            for item in result.items
        ],
        "participants": [
            {
                "name": name,
                "status": "待确认",
                "note": "",
                "updated_at": "",
            }
            for name in participants
        ],
    }

    store = load_share_store()
    store[token] = record
    save_share_store(store)
    return token


def render_wechat_confirm_page(token: str) -> None:
    store = load_share_store()
    record = store.get(token)

    if not record:
        st.error("这个行程确认链接不存在或已失效。")
        return

    st.markdown("## 微信行程确认")
    st.caption(f"分享编号：{token}")

    profile = record.get("profile", {})
    st.success(
        f"{profile.get('city', '上海')} · {profile.get('start_area', '')}出发 · "
        f"{profile.get('start_time', '')} · {profile.get('party_size', '')}人 · "
        f"约{profile.get('window_hours', '')}小时 · 人均预算¥{profile.get('budget_per_person', '')}"
    )

    st.markdown("### 行程路线")
    for idx, item in enumerate(record.get("items", []), 1):
        st.markdown(
            f"""
            **{idx}. {item.get('start')} - {item.get('end')}｜{item.get('place_name')}**  
            {item.get('area')}｜{item.get('kind')}  
            {item.get('reason')}
            """
        )

    st.markdown("### 请确认你的意见")

    names = [p["name"] for p in record.get("participants", [])]
    if not names:
        names = ["我"]

    name = st.selectbox("我是", names)
    status = st.radio(
        "我的反馈",
        ["已确认", "想少走路", "想换餐厅", "时间不合适", "不能参加"],
        horizontal=False,
    )
    note = st.text_area("补充说明", placeholder="例如：我想少排队、不要太辣、想早点结束……")

    if st.button("提交确认", use_container_width=True, type="primary"):
        for p in record["participants"]:
            if p["name"] == name:
                p["status"] = status
                p["note"] = note
                p["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        store[token] = record
        save_share_store(store)

        st.success("你的反馈已提交，发起人可以在主页面看到确认结果。")
        st.balloons()

    st.markdown("### 当前确认状态")
    st.dataframe(record.get("participants", []), use_container_width=True, hide_index=True)

@st.cache_data(show_spinner=False)
def image_data_uri(relative_path: str) -> str:
    """读取本地图片并转换成可直接放入 HTML <img> 的 data URI。

    使用方式：
    1. 在 app.py 同级目录下创建 assets 文件夹；
    2. 将三张头像图片放进去；
    3. 在 author_cards 里填写类似 "assets/avatar_ding.jpg" 的相对路径。
    """
    path = Path(__file__).resolve().parent / relative_path
    if not path.exists():
        return ""

    suffix = path.suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    mime = mime_map.get(suffix, "image/jpeg")
    encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{encoded}"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _round_to_step(value: int, step: int = 10) -> int:
    return int(round(value / step) * step)


def _normalize_area(area: str) -> str:
    area = (area or "").strip().strip("，。,.；;、 ")
    area = area.replace("上海市", "").replace("附近", "").replace("地铁站", "")
    mapping = {
        "上海虹桥火车站": "虹桥",
        "虹桥火车站": "虹桥",
        "虹桥站": "虹桥",
        "上海虹桥站": "虹桥",
        "上海虹桥": "虹桥",
        "浦东国际机场": "浦东机场",
        "上海浦东机场": "浦东机场",
        "东方明珠塔": "东方明珠",
        "南京东路步行街": "南京东路",
    }
    return mapping.get(area, area or "人民广场")


def parse_prompt_to_sidebar_values(prompt: str) -> Dict[str, Any]:
    """把右侧自然语言同步成硬参数；不调用外部 API。"""
    text = prompt or ""
    values: Dict[str, Any] = dict(DEFAULT_SIDEBAR_VALUES)

    start_match = re.search(r"从\s*([\u4e00-\u9fa5A-Za-z0-9·（）()]+?)\s*(?:出发|开始)", text)
    if start_match:
        values["start_area"] = _normalize_area(start_match.group(1))

    time_match = re.search(
        r"(上午|下午|晚上|中午|早上|傍晚)?\s*(\d{1,2})(?:[:：](\d{1,2})|点(半|\d{1,2}分?)?)",
        text,
    )
    if time_match:
        prefix, h, minute_colon, minute_after = time_match.groups()
        hh = int(h)
        mm = 0
        if minute_colon:
            mm = int(minute_colon)
        elif minute_after == "半":
            mm = 30
        elif minute_after:
            mm = int(re.sub(r"\D", "", minute_after) or 0)
        if prefix in ["下午", "晚上", "傍晚"] and hh < 12:
            hh += 12
        if prefix == "中午" and hh < 11:
            hh += 12
        values["start_time"] = f"{hh % 24:02d}:{mm:02d}"

    range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|到|~|—|－)\s*(\d+(?:\.\d+)?)\s*(?:小时|h)", text, re.I)
    hour_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:小时|h)", text, re.I)
    if range_match:
        values["window_hours"] = round((float(range_match.group(1)) + float(range_match.group(2))) / 2, 1)
    elif hour_match:
        values["window_hours"] = float(hour_match.group(1))
    values["window_hours"] = round(_clamp(float(values["window_hours"]), 4.0, 6.0) * 2) / 2

    adult_child = re.search(r"(\d+)\s*个?大人.*?(\d+)\s*个?\s*(?:\d+\s*岁)?\s*(?:孩子|小朋友|娃)", text)
    if adult_child:
        values["party_size"] = int(adult_child.group(1)) + int(adult_child.group(2))
    else:
        party_match = re.search(r"(\d+)\s*(?:个人|人|位)(?!岁)", text)
        if not party_match:
            party_match = re.search(r"(\d+)\s*个(?:学生)?(?:朋友|同学|伙伴|女生|男生|大人)", text)
        if party_match:
            values["party_size"] = int(party_match.group(1))
    values["party_size"] = int(_clamp(int(values["party_size"]), 1, 12))

    budget_match = re.search(r"(?:预算|人均预算|人均)[^\d]{0,12}(\d+)", text)
    if not budget_match:
        budget_match = re.search(r"每人\s*(\d+)", text)
    if budget_match:
        values["budget_per_person"] = int(_clamp(_round_to_step(int(budget_match.group(1)), 10), 80, 800))

    if any(x in text for x in ["孩子", "娃", "亲子", "小朋友", "老婆孩子"]):
        values["relation"] = "亲子"
    if any(x in text for x in ["朋友", "聚会", "同学"]):
        values["relation"] = "朋友"
    if any(x in text for x in ["情侣", "女朋友", "男朋友", "对象", "约会"]):
        values["relation"] = "情侣"
        values["party_size"] = 2
    if any(x in text for x in ["老人", "爸妈", "父母", "长辈"]):
        values["relation"] = "老人同行"

    return values


def _ensure_sidebar_defaults() -> None:
    for key, value in DEFAULT_SIDEBAR_VALUES.items():
        st.session_state.setdefault(f"sidebar_{key}", value)
    if st.session_state.get("sidebar_relation") not in SIDEBAR_RELATIONS:
        st.session_state["sidebar_relation"] = "朋友"


def _sync_sidebar_from_prompt(prompt: str, force: bool = False) -> Dict[str, Any]:
    parsed = parse_prompt_to_sidebar_values(prompt)
    source = (prompt or "").strip()
    if force or st.session_state.get("last_sidebar_sync_source") != source:
        for key, value in parsed.items():
            st.session_state[f"sidebar_{key}"] = value
        st.session_state["last_sidebar_sync_source"] = source
    return parsed


@st.cache_resource
def get_agent() -> LocalSceneAgent:
    return LocalSceneAgent(Path(__file__).resolve().parent / "data" / "shanghai_scene_db.json")


def detect_soft_tags(prompt: str) -> List[Tuple[str, str]]:
    text = prompt or ""
    tags: List[Tuple[str, str]] = []
    rules = [
        ("少排队", "orange", ["不用排太久", "少排队", "不想排队", "不要排队", "不用等位"]),
        ("低体力", "green", ["不要太累", "不累", "少走路", "轻松", "老人"]),
        ("不吃辣", "orange", ["不吃太辣", "不辣", "少辣", "清淡"]),
        ("夜景/散步", "blue", ["夜景", "散步", "江边", "滨江", "看灯光"]),
        ("室内优先", "blue", ["室内", "下雨", "雨天", "晒", "热"]),
        ("小众质感", "green", ["小众", "安静", "人少", "不要游客", "不网红"]),
        ("拍照出片", "blue", ["拍照", "出片", "好看", "打卡"]),
    ]
    for label, cls, words in rules:
        if any(w in text for w in words):
            tags.append((label, cls))
    return tags


def local_optimize_goal_prompt(prompt: str) -> str:
    parsed = parse_prompt_to_sidebar_values(prompt)
    soft_labels = [label for label, _ in detect_soft_tags(prompt)]
    if not soft_labels:
        soft_labels = ["低排队风险", "路线轻松", "可执行安排"]
    preference_text = "、".join(dict.fromkeys(soft_labels))
    original = re.sub(r"\s+", " ", (prompt or DEFAULT_PROMPT).strip())
    return (
        f"请为我规划一个上海本地半日出行方案：从{parsed['start_area']}出发，出发时间{parsed['start_time']}，"
        f"{parsed['party_size']}人{parsed['relation']}同行，整体游玩窗口约{parsed['window_hours']:g}小时，"
        f"人均预算约¥{parsed['budget_per_person']}。希望路线节奏轻松、交通衔接顺、少排队，"
        f"偏好：{preference_text}。请输出三套可选路线，每套包含主体验、餐厅/用餐安排、饭后收尾活动、"
        f"预计时间段、交通/步行强度、预算拆分、风险提醒、备选方案，以及可执行动作（订票、订座、通知同行人）。"
        f"原始需求补充：{original}"
    )


def optimize_goal_prompt(prompt: str) -> Tuple[str, str]:
    system = (
        "你是 TripPilot AI 的提示词优化器。你的任务是把用户随意输入的一句话出游需求，"
        "改写成更适合旅行规划 Agent 解析和生成方案的中文目标提示词。"
        "要求：只输出优化后的提示词，不要解释；保留用户已给出的出发地、时间、人数、预算、口味、体力、饭后偏好；"
        "补全生成要求：三套方案、主体验、餐厅、饭后收尾、时间段、交通/步行强度、费用、风险、备选、可执行动作；"
        "不要编造具体景点或餐厅名称，除非用户已经明确提到。"
    )
    user = f"请优化这段出游目标：{prompt or DEFAULT_PROMPT}"
    text = get_agent().llm.chat(system, user, temperature=0.2, timeout=18)
    if text and not text.startswith("[LLM_CALL_FAILED]"):
        cleaned = text.strip().strip("`").replace("优化后的提示词：", "").strip()
        return cleaned, "ai"
    return local_optimize_goal_prompt(prompt), "local"


def variant_signature(prompt: str, overrides: Dict[str, object]) -> str:
    raw = json.dumps({"prompt": prompt, "overrides": overrides}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_plan_variants(prompt: str, overrides: Dict[str, object]) -> List[Dict[str, Any]]:
    agent = get_agent()
    variants: List[Dict[str, Any]] = []
    used_primary: List[str] = []
    used_after: List[str] = []
    for idx, blueprint in enumerate(VARIANT_BLUEPRINTS):
        avoid_line = ""
        if used_primary:
            avoid_line += f" 为了提供真正可选择的差异化方案，请不要{'、不要'.join(used_primary)}。"
        if used_after:
            avoid_line += f" 饭后项目也请不要{'、不要'.join(used_after)}。"
        variant_prompt = (
            f"{prompt}\n\n【方案{idx + 1}风格】{blueprint['instruction']}"
            f"{avoid_line} 请保证路线仍满足原始硬约束，并输出可执行闭环。"
        )
        result = agent.plan(variant_prompt, overrides)
        result.profile.raw_goal = prompt
        if result.items:
            used_primary.append(result.items[0].place_name)
            if len(result.items) >= 3:
                used_after.append(result.items[-1].place_name)
        variants.append({"blueprint": blueprint, "result": result})
    return variants


def ensure_initial_variants() -> None:
    if "variant_results" in st.session_state:
        return
    prompt = st.session_state.get("goal_prompt", DEFAULT_PROMPT)
    overrides = {key: st.session_state.get(f"sidebar_{key}", value) for key, value in DEFAULT_SIDEBAR_VALUES.items()}
    with st.spinner("正在准备默认行程方案..."):
        st.session_state.variant_results = build_plan_variants(prompt, overrides)
        st.session_state.variant_signature = variant_signature(prompt, overrides)
        st.session_state.active_variant = 0
        st.session_state.execution_results = {}


def build_showcase_case(case_index: int) -> Dict[str, Any]:
    case = SHOWCASE[case_index]
    blueprint_index = min(int(case.get("blueprint_index", case_index)), len(VARIANT_BLUEPRINTS) - 1)
    blueprint = VARIANT_BLUEPRINTS[blueprint_index]
    prompt = case.get("prompt", DEFAULT_PROMPT)
    overrides = dict(case.get("overrides", DEFAULT_SIDEBAR_VALUES))
    variant_prompt = (
        f"{prompt}\n\n【优秀案例风格】{blueprint['instruction']}"
        " 请保证路线满足案例描述，并输出可执行闭环。"
    )
    result = get_agent().plan(variant_prompt, overrides)
    result.profile.raw_goal = prompt
    return {"blueprint": blueprint, "result": result}


def ensure_showcase_case(case_index: int) -> Dict[str, Any]:
    if "showcase_case_results" not in st.session_state:
        st.session_state.showcase_case_results = {}
    key = str(case_index)
    if key not in st.session_state.showcase_case_results:
        with st.spinner("正在准备案例详情..."):
            st.session_state.showcase_case_results[key] = build_showcase_case(case_index)
    return st.session_state.showcase_case_results[key]


def route_names(result: PlanResult) -> List[str]:
    return [item.place_name for item in result.items]


def _coords_for_key(key: str) -> Tuple[float, float] | None:
    key = (key or "").strip()
    if not key:
        return None
    if key in PLACE_COORDS:
        return PLACE_COORDS[key]
    if key in AREA_COORDS:
        return AREA_COORDS[key]
    normalized = re.sub(r"[（(].*?[）)]", "", key).strip()
    if normalized in PLACE_COORDS:
        return PLACE_COORDS[normalized]
    if normalized in AREA_COORDS:
        return AREA_COORDS[normalized]
    for part in re.split(r"[/／、｜|]", normalized):
        part = part.strip()
        if part in AREA_COORDS:
            return AREA_COORDS[part]
    return None


def _item_coords(item: PlanItem) -> Tuple[float, float]:
    for key in (item.place_id, item.place_name, item.area):
        coords = _coords_for_key(key)
        if coords:
            return coords
    return SHANGHAI_CENTER


def build_route_map_points(result: PlanResult) -> List[Dict[str, Any]]:
    points: List[Dict[str, Any]] = []
    seen: Dict[Tuple[float, float], int] = {}
    start_area = result.profile.start_area or "人民广场"
    start_lat, start_lng = _coords_for_key(start_area) or SHANGHAI_CENTER
    start_bucket = (round(start_lat, 4), round(start_lng, 4))
    seen[start_bucket] = 1
    points.append({
        "step": "起",
        "title": "出发点",
        "place": f"{start_area}出发",
        "area": start_area,
        "kind": "起点",
        "time": result.profile.start_time,
        "duration": "路线起点",
        "reason": f"{result.profile.start_time} 从{start_area}出发，路线从这里开始。",
        "price": "起点",
        "status": "已标注",
        "marker_type": "start",
        "lat": start_lat,
        "lng": start_lng,
    })
    for idx, item in enumerate(result.items[:3], 1):
        lat, lng = _item_coords(item)
        bucket = (round(lat, 4), round(lng, 4))
        overlap_count = seen.get(bucket, 0)
        seen[bucket] = overlap_count + 1
        if overlap_count:
            lat += 0.0011 * overlap_count
            lng += 0.0013 * overlap_count
        points.append({
            "step": idx,
            "title": item.title,
            "place": item.place_name,
            "area": item.area,
            "kind": item.kind,
            "time": f"{item.start}-{item.end}",
            "duration": f"{item.duration_min} 分钟",
            "reason": item.reason,
            "price": f"¥{item.price}" if item.price else "免费/低成本",
            "status": item.action_status,
            "marker_type": "stop",
            "lat": lat,
            "lng": lng,
        })
    return points


def json_for_script(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def _out_of_china(lat: float, lng: float) -> bool:
    return not (72.004 <= lng <= 137.8347 and 0.8293 <= lat <= 55.8271)


def _transform_lat(x: float, y: float) -> float:
    ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return ret


def _transform_lng(x: float, y: float) -> float:
    ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return ret


def wgs84_to_gcj02(lat: float, lng: float) -> Tuple[float, float]:
    if _out_of_china(lat, lng):
        return lat, lng
    a = 6378245.0
    ee = 0.00669342162296594323
    d_lat = _transform_lat(lng - 105.0, lat - 35.0)
    d_lng = _transform_lng(lng - 105.0, lat - 35.0)
    rad_lat = lat / 180.0 * math.pi
    magic = math.sin(rad_lat)
    magic = 1 - ee * magic * magic
    sqrt_magic = math.sqrt(magic)
    d_lat = (d_lat * 180.0) / ((a * (1 - ee)) / (magic * sqrt_magic) * math.pi)
    d_lng = (d_lng * 180.0) / (a / sqrt_magic * math.cos(rad_lat) * math.pi)
    return lat + d_lat, lng + d_lng


def lng_lat_to_pixel(lat: float, lng: float, zoom: int) -> Tuple[float, float]:
    sin_lat = math.sin(math.radians(lat))
    sin_lat = max(min(sin_lat, 0.9999), -0.9999)
    scale = 256 * (2 ** zoom)
    x = (lng + 180.0) / 360.0 * scale
    y = (0.5 - math.log((1 + sin_lat) / (1 - sin_lat)) / (4 * math.pi)) * scale
    return x, y


def choose_static_map_zoom(
    coords: List[Tuple[float, float]],
    width: int = ROUTE_MAP_STAGE_WIDTH,
    height: int = ROUTE_MAP_STAGE_HEIGHT,
) -> int:
    if len(coords) <= 1:
        return 15
    for zoom in range(16, 9, -1):
        pixels = [lng_lat_to_pixel(lat, lng, zoom) for lat, lng in coords]
        x_span = max(x for x, _ in pixels) - min(x for x, _ in pixels)
        y_span = max(y for _, y in pixels) - min(y for _, y in pixels)
        if x_span <= width * 0.62 and y_span <= height * 0.58:
            return zoom
    return 10


def build_static_map_payload(
    points: List[Dict[str, Any]],
    width: int = ROUTE_MAP_STAGE_WIDTH,
    height: int = ROUTE_MAP_STAGE_HEIGHT,
) -> Dict[str, Any]:
    gcj_coords = [wgs84_to_gcj02(float(point["lat"]), float(point["lng"])) for point in points]
    zoom = choose_static_map_zoom(gcj_coords, width, height)
    coord_pixels = [lng_lat_to_pixel(lat, lng, zoom) for lat, lng in gcj_coords]
    center_x = (min(x for x, _ in coord_pixels) + max(x for x, _ in coord_pixels)) / 2
    center_y = (min(y for _, y in coord_pixels) + max(y for _, y in coord_pixels)) / 2
    top_left_x = center_x - width / 2
    top_left_y = center_y - height / 2
    bottom_right_x = center_x + width / 2
    bottom_right_y = center_y + height / 2

    tiles: List[Dict[str, Any]] = []
    start_x = math.floor(top_left_x / 256)
    end_x = math.floor(bottom_right_x / 256)
    start_y = math.floor(top_left_y / 256)
    end_y = math.floor(bottom_right_y / 256)
    for tile_x in range(start_x, end_x + 1):
        for tile_y in range(start_y, end_y + 1):
            subdomain = (tile_x + tile_y) % 4 + 1
            tiles.append({
                "left": round(tile_x * 256 - top_left_x, 2),
                "top": round(tile_y * 256 - top_left_y, 2),
                "url": f"https://webrd0{subdomain}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=2&style=8&x={tile_x}&y={tile_y}&z={zoom}",
            })

    markers: List[Dict[str, Any]] = []
    for point, (lat, lng) in zip(points, gcj_coords):
        pixel_x, pixel_y = lng_lat_to_pixel(lat, lng, zoom)
        marker = dict(point)
        marker["x"] = round(pixel_x - top_left_x, 2)
        marker["y"] = round(pixel_y - top_left_y, 2)
        markers.append(marker)

    return {
        "width": width,
        "height": height,
        "zoom": zoom,
        "tiles": tiles,
        "markers": markers,
        "route_points": " ".join(f"{marker['x']},{marker['y']}" for marker in markers),
    }


def render_topbar() -> None:
    st.markdown(
        """
        <div class="topbar">
          <div class="brand"><div class="logo">TP</div><div>TripPilot AI<span class="brand-sub">Agentic Travel Planning Platform</span></div></div>
          <div class="top-actions">
            <span class="pill blue">Enterprise Ready</span>
            <span class="pill">Intent Intelligence</span>
            <span class="pill">Route Orchestration</span>
            <span class="pill">Execution Workflow</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_advantages_module() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-grid">
            <div>
              <div class="eyebrow">TripPilot AI Platform · Intent to itinerary</div>
              <h1>把出行意图转化为可交付行程</h1>
              <p>TripPilot AI 面向城市文旅、商旅接待与本地生活运营场景，将自然语言需求、地理数据、约束求解和执行工具统一到一个工作台。系统能够快速生成多套可选路线，并把时间、预算、偏好、风险与协同确认纳入同一决策链路。</p>
              <div class="hero-kpis">
                <div class="hero-kpi"><small>Strategy</small><b>三套方案</b><span>城市经典、轻松省心、小众质感并行生成</span></div>
                <div class="hero-kpi"><small>Constraints</small><b>十项约束</b><span>时间、预算、人群、偏好、距离与风险统一校验</span></div>
                <div class="hero-kpi"><small>Workflow</small><b>闭环交付</b><span>从路线规划延伸到同行确认与执行动作</span></div>
              </div>
            </div>
            <div class="mock-phone">
              <div class="phone-sheet">
                <div class="phone-map"><div class="marker m1">1</div><div class="marker m2">2</div><div class="marker m3">3</div></div>
                <div class="phone-title">行程决策工作台</div>
                <div class="phone-row"><b>意图解析</b><span>人数、时间、预算、偏好自动结构化</span></div>
                <div class="phone-row"><b>方案编排</b><span>路线、餐饮、交通与节奏联合校验</span></div>
                <div class="phone-row"><b>协同确认</b><span>同行反馈与执行状态可追踪</span></div>
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="section-card notranslate" translate="no">
          <div class="section-head">
            <div><h2>产品能力与平台价值</h2><p>TripPilot AI 将城市出行规划从内容推荐升级为可运营、可追踪、可执行的智能决策流程，适用于目的地运营、品牌活动、企业接待和本地生活服务等高频场景。</p></div>
            <span class="pill dark">Platform Capabilities</span>
          </div>
          <div class="grid-3">
            <div class="feature-card"><div class="feature-icon">01</div><b>意图理解引擎</b><p>将用户的自然语言需求转化为结构化约束，自动识别出发地、时间窗口、同行关系、预算、体力限制、餐饮偏好和饭后目标。</p></div>
            <div class="feature-card"><div class="feature-icon">02</div><b>约束驱动编排</b><p>基于时间、距离、营业状态、排队风险和偏好权重进行路线组合，确保方案不仅合理，也符合真实出行节奏。</p></div>
            <div class="feature-card"><div class="feature-icon">03</div><b>多策略决策系统</b><p>同一目标自动产出城市经典、轻松省心、小众质感等差异化路线，帮助用户快速比较体验、成本和确定性。</p></div>
            <div class="feature-card"><div class="feature-icon">04</div><b>工具化执行闭环</b><p>规划结果可衔接票务、餐位、路线 ETA、通知、同行确认和订单草稿，把建议沉淀为可执行动作。</p></div>
            <div class="feature-card"><div class="feature-icon">05</div><b>可治理数据底座</b><p>围绕 POI、餐厅、交通、开放时间和风险信息建立统一检索层，便于对接真实地图、票务、点评和 CRM 系统。</p></div>
            <div class="feature-card"><div class="feature-icon">06</div><b>运营级产品体验</b><p>以工作台方式呈现路线、费用、风险、工具链和协同状态，帮助团队在复杂场景中保持决策透明和交付稳定。</p></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_input_module() -> None:
    _ensure_sidebar_defaults()
    if "pending_goal_prompt" in st.session_state:
        st.session_state.goal_prompt = st.session_state.pop("pending_goal_prompt")
    current_prompt = st.session_state.get("goal_prompt", DEFAULT_PROMPT)
    auto_sync = st.session_state.get("auto_sync_sidebar", True)
    parsed = _sync_sidebar_from_prompt(current_prompt) if auto_sync else parse_prompt_to_sidebar_values(current_prompt)

    st.markdown(
        """
        <div class="section-card">
          <div class="section-head">
            <div><h2>智能参数与需求录入</h2><p>将模糊的出行想法转化为可计算约束。团队可以通过自然语言快速录入需求，也可以手动调整出发地、时间、人群、预算和体验偏好。</p></div>
            <span class="pill blue">Natural Language Input</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([0.38, 0.62], gap="large")
    with left:
        st.markdown(
            f"""
            <div class="glass-card">
              <div class="section-head" style="margin-bottom:14px;">
                <div><h3>智能参数</h3><p>硬参数会随右侧一句话自动同步；也可以手动覆盖，作为最终约束传给 Agent。</p></div>
                <span class="pill blue">Auto Sync</span>
              </div>
              <div class="sync-state"><b>当前识别</b><span>{esc(parsed['start_area'])} · {esc(parsed['start_time'])} · {parsed['window_hours']:g}小时 · {parsed['party_size']}人 · ¥{parsed['budget_per_person']}/人 · {esc(parsed['relation'])}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.toggle("自动从一句话目标同步", value=auto_sync, key="auto_sync_sidebar")
        if st.button("立即按输入框同步", use_container_width=True, type="secondary"):
            _sync_sidebar_from_prompt(st.session_state.get("goal_prompt", DEFAULT_PROMPT), force=True)
            st.rerun()

        area_options = list(SIDEBAR_AREAS)
        current_area = st.session_state.get("sidebar_start_area", "人民广场")
        if current_area not in area_options:
            area_options.insert(0, current_area)
        time_options = list(SIDEBAR_START_TIMES)
        current_time = st.session_state.get("sidebar_start_time", "14:00")
        if current_time not in time_options:
            time_options.insert(0, current_time)

        c1, c2 = st.columns(2)
        with c1:
            start_area = st.selectbox("出发地", area_options, key="sidebar_start_area")
            party_size = st.number_input("人数", min_value=1, max_value=12, key="sidebar_party_size")
        with c2:
            start_time = st.selectbox("出发时间", time_options, key="sidebar_start_time")
            budget = st.slider("人均预算", 80, 800, step=10, key="sidebar_budget_per_person")
        window_hours = st.slider("游玩窗口", 4.0, 6.0, step=0.5, key="sidebar_window_hours")
        relation = st.radio("同行类型", SIDEBAR_RELATIONS, horizontal=True, key="sidebar_relation")
        st.caption(f"API 状态：USE_LLM={os.getenv('USE_LLM', '0')} · MODEL={os.getenv('MIMO_MODEL', 'MiMo-V2.5-Pro')}")

    with right:
        st.markdown(
            """
            <div class="glass-card">
              <div class="section-head" style="margin-bottom:8px;">
                <div><h3>输入一句话目标</h3><p>建议写清楚：出发地、时间、人数、预算、餐饮偏好、体力限制、饭后想做什么。</p></div>
                <span class="pill blue">Goal Prompt</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        prompt = st.text_area("一句话目标", height=136, key="goal_prompt", label_visibility="collapsed")
        b1, b2, b3 = st.columns([0.45, 0.26, 0.29])
        generate = b1.button("生成 3 个可选方案", use_container_width=True, type="primary")
        if b2.button("AI优化提示词", use_container_width=True, type="secondary"):
            with st.spinner("AI 正在优化目标描述..."):
                optimized_prompt, source = optimize_goal_prompt(prompt)
            st.session_state.pending_goal_prompt = optimized_prompt
            st.session_state.prompt_optimize_notice = "已调用 API 优化提示词。" if source == "ai" else "API 暂不可用，已使用本地规则优化提示词。"
            st.rerun()
        b3.caption("示例：朋友聚会 / 亲子 / 老人少走 / 雨天室内 / 小众夜景 / 不吃辣")
        if "prompt_optimize_notice" in st.session_state:
            st.caption(st.session_state.pop("prompt_optimize_notice"))

        soft_tags = detect_soft_tags(prompt)
        chips = "".join(f'<span class="pill {esc(cls)}">{esc(label)}</span>' for label, cls in soft_tags)
        if not chips:
            chips = '<span class="pill">等待更多偏好</span>'
        st.markdown(
            f"""
            <div class="digest-card" style="margin-top:12px;">
              <div class="digest-title">目标输出形式</div>
              <div class="digest-copy">{esc(parsed['start_area'])} 出发 · {esc(parsed['start_time'])} · {parsed['party_size']}人{esc(parsed['relation'])} · {parsed['window_hours']:g}小时 · 人均预算约 ¥{parsed['budget_per_person']}。系统将输出三套路线卡片、费用结构、风险提醒与可执行动作。</div>
              <div class="chips">{chips}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    overrides = {
        "start_area": start_area,
        "start_time": start_time,
        "window_hours": float(window_hours),
        "party_size": int(party_size),
        "budget_per_person": int(budget),
        "relation": relation,
    }
    if generate:
        signature = variant_signature(prompt, overrides)
        with st.spinner("Agent 正在生成三套差异化方案：解析意图、查询地点/餐位/路线、修复异常并生成执行动作..."):
            st.session_state.variant_results = build_plan_variants(prompt, overrides)
            st.session_state.variant_signature = signature
            st.session_state.active_variant = 0
            st.session_state.execution_results = {}
        st.success("三套方案已生成，请切换到「03 方案实现」查看。")


def render_variant_selector(variants: List[Dict[str, Any]], active_index: int) -> int:
    cols = st.columns(3, gap="medium")
    new_active = active_index
    for idx, (col, bundle) in enumerate(zip(cols, variants)):
        blueprint = bundle["blueprint"]
        result: PlanResult = bundle["result"]
        names = route_names(result)
        per_person = max(1, result.total_cost // max(1, result.profile.party_size))
        first = result.items[0] if result.items else None
        after = result.items[-1] if result.items else None
        selected_cls = " selected" if idx == active_index else ""
        with col:
            st.markdown(
                f"""
                <div class="variant-card{selected_cls}">
                  <div class="variant-head"><div class="variant-index">0{idx + 1}</div><span class="pill blue">{esc(blueprint['tag'])}</span></div>
                  <div class="variant-name">{esc(blueprint['name'])}</div>
                  <div class="variant-sub">{esc(blueprint['short'])}</div>
                  <div class="route-line"><span class="dot"></span><b>{esc(first.place_name if first else '待生成')}</b><span>→</span><b>{esc(after.place_name if after else '待生成')}</b></div>
                  <div class="route-mini">{' → '.join(esc(name) for name in names)}</div>
                  <div class="stat-row">
                    <div class="stat"><b>¥{per_person}</b><span>约/人</span></div>
                    <div class="stat"><b>{result.route_minutes}</b><span>交通min</span></div>
                    <div class="stat"><b>{len(result.actions)}</b><span>动作</span></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                "选择此方案" if idx != active_index else "当前已选",
                key=f"select_variant_{idx}",
                use_container_width=True,
                type="secondary",
                disabled=idx == active_index,
            ):
                new_active = idx
    return new_active


def render_kpi(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-label">{esc(label)}</div>
          <div class="kpi-value">{esc(value)}</div>
          <div class="kpi-sub">{esc(sub)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_budget_and_summary(result: PlanResult, blueprint: Dict[str, Any]) -> None:
    per_person = max(1, result.total_cost // max(1, result.profile.party_size))
    cols = st.columns(4, gap="medium")
    with cols[0]:
        render_kpi("预计总价", f"¥{result.total_cost:,}", f"约 ¥{per_person}/人")
    with cols[1]:
        render_kpi("总交通", f"{result.route_minutes} min", "Mock 路线 ETA")
    with cols[2]:
        render_kpi("执行动作", f"{len(result.actions)} 个", "订票 / 订座 / 通知")
    with cols[3]:
        render_kpi("同行人", f"{result.profile.party_size} 人", result.profile.relation)

    style_tags = list(dict.fromkeys((result.profile.style_tags or []) + (result.profile.food_tags or []) + (result.profile.after_tags or [])))[:9]
    if not style_tags:
        style_tags = [result.profile.relation, result.profile.main_intent, result.profile.after_intent]
    chips = "".join(f'<span class="pill blue">{esc(tag)}</span>' for tag in style_tags if tag)
    itinerary = " → ".join(esc(item.place_name) for item in result.items)
    st.markdown(
        f"""
        <div class="digest-card" style="margin-top:16px;margin-bottom:16px;">
          <div class="digest-title">{esc(blueprint['name'])} · 目标解读</div>
          <div class="digest-copy">{esc(result.profile.start_area)} 出发 · {esc(result.profile.start_time)} · {result.profile.party_size}人{esc(result.profile.relation)} · {result.profile.window_hours:g}小时。主路线：{itinerary}。预算、路线和动作均已集中显示在本模块顶部，不再放在左侧占用空间。</div>
          <div class="chips">{chips}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_plan_map(result: PlanResult, blueprint: Dict[str, Any]) -> None:
    route = " → ".join(route_names(result))
    points = build_route_map_points(result)
    if not points:
        st.info("当前方案暂无可展示的路线点。")
        return

    payload = build_static_map_payload(points)
    tiles_html = "".join(
        f'<img class="map-tile" src="{esc(tile["url"])}" style="left:{tile["left"]}px;top:{tile["top"]}px;" loading="eager" />'
        for tile in payload["tiles"]
    )
    markers_html = "".join(
        f'<button class="step-marker {esc(marker.get("marker_type", "stop"))}" data-index="{idx}" style="left:{marker["x"]}px;top:{marker["y"]}px;" title="{esc(marker["place"])}"><span>{esc(marker["step"])}</span></button>'
        for idx, marker in enumerate(payload["markers"])
    )
    route_svg = (
        f'<svg class="route-svg" viewBox="0 0 {payload["width"]} {payload["height"]}" preserveAspectRatio="none">'
        f'<polyline points="{esc(payload["route_points"])}" />'
        "</svg>"
    )

    map_html = """
<!DOCTYPE html>
<html class="notranslate" lang="zh-CN" translate="no">
<head>
  <meta charset="utf-8" />
  <meta name="google" content="notranslate" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    html, body { margin:0; padding:0; width:100%; height:100%; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; color:#101828; }
    .map-shell { position:relative; height:__VIEWPORT_HEIGHT__px; border:1px solid rgba(16,24,40,.12); border-radius:8px; overflow:hidden; background:#e9f1fb; cursor:grab; touch-action:none; }
    .map-shell.dragging { cursor:grabbing; }
    .tile-stage { position:absolute; left:50%; top:50%; z-index:1; transform:translate(-50%,-50%); transform-origin:center center; will-change:transform; }
    .map-tile { position:absolute; width:256px; height:256px; user-select:none; -webkit-user-drag:none; }
    .route-svg { position:absolute; inset:0; z-index:5; pointer-events:none; }
    .route-svg polyline { fill:none; stroke:#2563eb; stroke-width:5; stroke-linecap:round; stroke-linejoin:round; stroke-dasharray:13 13; opacity:.84; filter:drop-shadow(0 2px 2px rgba(16,24,40,.18)); }
    .map-toolbar { position:absolute; left:12px; top:12px; z-index:420; display:flex; align-items:center; gap:8px; }
    .map-badge { padding:6px 9px; border-radius:8px; border:1px solid rgba(16,24,40,.10); background:rgba(255,255,255,.94); box-shadow:0 6px 16px rgba(16,24,40,.08); font-size:12px; font-weight:800; }
    .map-badge.sub { color:#475467; font-weight:700; }
    .zoom-controls { position:absolute; right:12px; top:12px; z-index:430; display:flex; flex-direction:column; gap:6px; pointer-events:auto; }
    .zoom-btn { width:34px; height:34px; border-radius:8px; border:1px solid rgba(16,24,40,.12); background:rgba(255,255,255,.96); color:#101828; box-shadow:0 6px 16px rgba(16,24,40,.10); cursor:pointer; font-size:18px; line-height:1; font-weight:900; display:flex; align-items:center; justify-content:center; user-select:none; touch-action:manipulation; }
    .zoom-btn:hover { background:#eef4ff; color:#155eef; }
    .detail-card { position:absolute; left:12px; right:12px; bottom:12px; z-index:430; border:1px solid rgba(16,24,40,.12); border-radius:8px; background:rgba(255,255,255,.96); box-shadow:0 12px 28px rgba(16,24,40,.14); padding:12px; max-width:520px; }
    .detail-top { display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:6px; }
    .detail-title { font-size:16px; line-height:1.25; font-weight:900; }
    .detail-time { color:#155eef; font-weight:850; font-size:12px; white-space:nowrap; }
    .detail-meta { display:flex; flex-wrap:wrap; gap:6px; margin:7px 0 8px; }
    .detail-pill { padding:3px 7px; border-radius:999px; border:1px solid rgba(16,24,40,.10); background:#f8fafc; color:#475467; font-size:11px; font-weight:700; }
    .detail-copy { color:#667085; font-size:12px; line-height:1.55; }
    .step-marker { position:absolute; z-index:20; width:40px; height:40px; margin:-34px 0 0 -20px; border-radius:50%; border:0; background:transparent; cursor:pointer; padding:0; }
    .step-marker span { width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center; background:#12b76a; color:#fff; border:3px solid #fff; box-shadow:0 8px 18px rgba(16,24,40,.28); font-weight:900; font-size:15px; transition:.16s ease; }
    .step-marker.start span { background:#f97316; box-shadow:0 8px 20px rgba(249,115,22,.34); }
    .step-marker.active span, .step-marker:hover span { background:#155eef; transform:translateY(-3px) scale(1.04); }
    .step-marker.start.active span, .step-marker.start:hover span { background:#ea580c; transform:translateY(-3px) scale(1.04); }
    .tile-note { position:absolute; right:9px; bottom:7px; z-index:410; color:#667085; background:rgba(255,255,255,.82); border-radius:6px; padding:3px 6px; font-size:10px; }
    @media (max-width: 620px) {
      .map-shell { height:390px; }
      .detail-card { max-width:none; }
      .map-toolbar { right:12px; flex-wrap:wrap; }
    }
  </style>
  <script>
    window.__routeMapState = { zoom: 1, panX: 0, panY: 0, lastControlAt: 0 };
    window.routeMapApply = function() {
      var stage = document.getElementById("tile-stage");
      if (!stage) return false;
      var state = window.__routeMapState;
      stage.style.left = "calc(50% + " + state.panX + "px)";
      stage.style.top = "calc(50% + " + state.panY + "px)";
      stage.style.transform = "translate(-50%, -50%) scale(" + state.zoom + ")";
      stage.setAttribute("data-zoom", state.zoom.toFixed(2));
      return false;
    };
    window.routeMapControl = function(event, action) {
      if (event) {
        event.preventDefault();
        event.stopPropagation();
      }
      var state = window.__routeMapState;
      var now = Date.now();
      if (event && event.type === "click" && now - state.lastControlAt < 250) return false;
      state.lastControlAt = now;
      if (action === "in") {
        state.zoom = Math.min(2.2, Math.round((state.zoom + 0.18) * 100) / 100);
      } else if (action === "out") {
        state.zoom = Math.max(0.5, Math.round((state.zoom - 0.18) * 100) / 100);
      } else if (action === "reset") {
        state.zoom = 1;
        state.panX = 0;
        state.panY = 0;
      }
      window.routeMapApply();
      return false;
    };
  </script>
</head>
<body class="notranslate" translate="no">
  <div class="map-shell" id="map-shell">
    <div class="tile-stage" id="tile-stage" style="width:__MAP_WIDTH__px;height:__MAP_HEIGHT__px;">
      __TILES__
      __ROUTE_SVG__
      __MARKERS__
    </div>
    <div class="map-toolbar">
      <div class="map-badge">真实地图路线</div>
      <div class="map-badge sub">点击 起/1/2/3 查看详情</div>
    </div>
    <div class="zoom-controls" aria-label="地图缩放">
      <button class="zoom-btn" id="zoom-in" data-zoom="in" type="button" title="放大" onmousedown="return routeMapControl(event, 'in')" ontouchstart="return routeMapControl(event, 'in')" onclick="return routeMapControl(event, 'in')">+</button>
      <button class="zoom-btn" id="zoom-out" data-zoom="out" type="button" title="缩小" onmousedown="return routeMapControl(event, 'out')" ontouchstart="return routeMapControl(event, 'out')" onclick="return routeMapControl(event, 'out')">−</button>
      <button class="zoom-btn" id="zoom-reset" data-zoom="reset" type="button" title="还原" onmousedown="return routeMapControl(event, 'reset')" ontouchstart="return routeMapControl(event, 'reset')" onclick="return routeMapControl(event, 'reset')">⟳</button>
    </div>
    <div class="detail-card" id="route-detail"></div>
    <div class="tile-note">地图瓦片 · 方案坐标标注</div>
  </div>
  <script>
    const points = __POINTS__;
    const mapWidth = __MAP_WIDTH__;
    const mapHeight = __MAP_HEIGHT__;
    const shell = document.getElementById("map-shell");
    const stage = document.getElementById("tile-stage");
    const routeMapState = window.__routeMapState;
    let dragging = false;
    let dragStartX = 0;
    let dragStartY = 0;
    let startPanX = 0;
    let startPanY = 0;

    function escapeHtml(value) {
      return String(value ?? "").replace(/[&<>"']/g, function(char) {
        return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[char];
      });
    }

    function detailHtml(point) {
      const pointLabel = point.marker_type === "start" ? "起点" : `${point.step}.`;
      return `
        <div class="detail-top">
          <div>
            <div class="detail-title">${pointLabel} ${escapeHtml(point.place)}</div>
            <div class="detail-copy">${escapeHtml(point.title)} · ${escapeHtml(point.area)}</div>
          </div>
          <div class="detail-time">${escapeHtml(point.time)}</div>
        </div>
        <div class="detail-meta">
          <span class="detail-pill">${escapeHtml(point.kind)}</span>
          <span class="detail-pill">${escapeHtml(point.duration)}</span>
          <span class="detail-pill">${escapeHtml(point.price)}</span>
          <span class="detail-pill">${escapeHtml(point.status)}</span>
        </div>
        <div class="detail-copy">${escapeHtml(point.reason)}</div>
      `;
    }

    const detail = document.getElementById("route-detail");
    const markers = Array.from(document.querySelectorAll(".step-marker"));
    function activate(index) {
      const point = points[index] || points[0];
      if (!point) return;
      detail.innerHTML = detailHtml(point);
      markers.forEach((marker, markerIndex) => marker.classList.toggle("active", markerIndex === index));
    }
    function applyZoom() {
      window.routeMapApply();
    }
    function closestFromEvent(event, selector) {
      let target = event.target;
      while (target && target.nodeType === 3) target = target.parentNode;
      return target && target.closest ? target.closest(selector) : null;
    }
    markers.forEach((marker) => {
      marker.addEventListener("click", () => activate(Number(marker.dataset.index)));
    });
    shell.addEventListener("mousedown", (event) => {
      if (closestFromEvent(event, "button")) return;
      event.preventDefault();
      dragging = true;
      shell.classList.add("dragging");
      dragStartX = event.clientX;
      dragStartY = event.clientY;
      startPanX = routeMapState.panX;
      startPanY = routeMapState.panY;
    });
    window.addEventListener("mousemove", (event) => {
      if (!dragging) return;
      routeMapState.panX = startPanX + event.clientX - dragStartX;
      routeMapState.panY = startPanY + event.clientY - dragStartY;
      applyZoom();
    });
    function stopDrag() {
      if (!dragging) return;
      dragging = false;
      shell.classList.remove("dragging");
    }
    window.addEventListener("mouseup", stopDrag);
    shell.addEventListener("touchstart", (event) => {
      if (closestFromEvent(event, "button") || !event.touches.length) return;
      event.preventDefault();
      const touch = event.touches[0];
      dragging = true;
      shell.classList.add("dragging");
      dragStartX = touch.clientX;
      dragStartY = touch.clientY;
      startPanX = routeMapState.panX;
      startPanY = routeMapState.panY;
    }, { passive:false });
    window.addEventListener("touchmove", (event) => {
      if (!dragging || !event.touches.length) return;
      event.preventDefault();
      const touch = event.touches[0];
      routeMapState.panX = startPanX + touch.clientX - dragStartX;
      routeMapState.panY = startPanY + touch.clientY - dragStartY;
      applyZoom();
    }, { passive:false });
    window.addEventListener("touchend", stopDrag);
    applyZoom();
    activate(0);
  </script>
</body>
</html>
"""
    map_html = (
        map_html
        .replace("__POINTS__", json_for_script(points))
        .replace("__MAP_WIDTH__", str(payload["width"]))
        .replace("__MAP_HEIGHT__", str(payload["height"]))
        .replace("__VIEWPORT_HEIGHT__", str(ROUTE_PANEL_HEIGHT))
        .replace("__TILES__", tiles_html)
        .replace("__ROUTE_SVG__", route_svg)
        .replace("__MARKERS__", markers_html)
    )
    components.html(map_html, height=ROUTE_PANEL_HEIGHT, scrolling=False)


def render_route_detail_panel(result: PlanResult, blueprint: Dict[str, Any]) -> None:
    per_person = max(1, result.total_cost // max(1, result.profile.party_size))
    route = " → ".join(esc(item.place_name) for item in result.items)
    step_cards: List[str] = []
    for idx, item in enumerate(result.items, 1):
        action_label = "需提前处理" if item.action_required else "可直接前往"
        price = f"¥{item.price:,}" if item.price else "免费/低成本"
        step_cards.append(
            "<div class='route-step'>"
            f"<div class='step-index'>{idx}</div>"
            "<div>"
            f"<div class='step-head'><b>{esc(item.start)}-{esc(item.end)} · {esc(item.place_name)}</b><span>{esc(action_label)}</span></div>"
            f"<div class='step-sub'>{esc(item.title)} · {esc(item.area)} · {esc(item.kind)} · {item.duration_min}分钟 · {price}</div>"
            f"<div class='step-copy'>{esc(item.reason)}</div>"
            "</div>"
            "</div>"
        )
    actions = "".join(f"<li>{esc(action.label)}<span>{esc(action.risk)}风险 · {esc(action.status)}</span></li>" for action in result.actions)
    if not actions:
        actions = "<li>暂无需要执行的动作<span>可直接按路线出发</span></li>"
    tips = list(result.warnings or ["暂无高风险提醒，出发前建议再确认实时交通和开放时间。"])
    tips.extend(result.exceptions_handled[:2])
    if result.alternatives:
        tips.append("备选地点：" + "、".join(result.alternatives[:4]))
    tips_html = "".join(f"<li>{esc(tip)}</li>" for tip in tips)
    summary = esc(result.summary).replace("\n", "<br/>")
    detail_html = f"""
        <div class="route-detail-panel notranslate" translate="no" style="height:{ROUTE_PANEL_HEIGHT}px;">
          <div class="route-detail-top">
            <div>
              <div class="route-detail-kicker">{esc(blueprint['name'])} · Route Detail</div>
              <h3>{esc(result.title)}</h3>
            </div>
            <span class="pill blue">固定滚动区</span>
          </div>
          <div class="route-overview">
            <b>目标解读</b>
            <p>{esc(result.profile.start_area)} 出发 · {esc(result.profile.start_time)} · {result.profile.party_size}人{esc(result.profile.relation)} · {result.profile.window_hours:g}小时 · 预算约 ¥{per_person}/人。</p>
            <p>主路线：{route}</p>
          </div>
          <div class="route-section">
            <b>方案摘要</b>
            <p>{summary}</p>
          </div>
          <div class="route-section">
            <b>详细行程</b>
            {''.join(step_cards)}
          </div>
          <div class="route-section route-metrics">
            <div><span>预计总费用</span><b>¥{result.total_cost:,}</b></div>
            <div><span>人均参考</span><b>¥{per_person}</b></div>
            <div><span>交通时间</span><b>{result.route_minutes}min</b></div>
            <div><span>执行动作</span><b>{len(result.actions)}个</b></div>
          </div>
          <div class="route-section">
            <b>执行清单</b>
            <ul class="detail-list">{actions}</ul>
          </div>
          <div class="route-section">
            <b>风险与温馨提示</b>
            <ul class="detail-list compact">{tips_html}</ul>
          </div>
        </div>
        """
    st.markdown(re.sub(r"\n\s+<", "\n<", detail_html).strip(), unsafe_allow_html=True)


def render_timeline(items: List[PlanItem]) -> None:
    # Streamlit 会先按 Markdown 规则解析内容；多行 HTML 如果带有缩进，
    # 后续卡片容易被误识别成代码块并原样显示。这里改为紧凑 HTML，
    # 避免页面出现 <div class=...> 代码文本。
    cards: List[str] = []
    for idx, item in enumerate(items, 1):
        action_label = "需动作" if item.action_required else "直接前往"
        price = f"预算 ¥{item.price}" if item.price else "免费/低成本"
        cards.append(
            "<div class='timeline-card'>"
            f"<div class='timebox'><span>STEP {idx}</span><b>{esc(item.start)}</b><span>至 {esc(item.end)}</span></div>"
            "<div>"
            f"<div class='item-title'>{esc(item.title)} · {esc(item.place_name)}</div>"
            "<div class='item-meta'>"
            f"<span class='meta-pill'>{esc(item.area)}</span>"
            f"<span class='meta-pill'>{esc(item.kind)}</span>"
            f"<span class='meta-pill'>{item.duration_min} 分钟</span>"
            "</div>"
            f"<div class='reason'>{esc(item.reason)}</div>"
            "<div class='action-strip'>"
            f"<span class='tag action'>{esc(action_label)}</span>"
            f"<span class='tag ready'>{esc(item.action_status)}</span>"
            f"<span class='tag price'>{esc(price)}</span>"
            "</div>"
            "</div>"
            "</div>"
        )
    st.markdown("<div class='timeline'>" + "".join(cards) + "</div>", unsafe_allow_html=True)


def render_case_timeline_only(result: PlanResult, blueprint: Dict[str, Any]) -> None:
    route = " → ".join(esc(item.place_name) for item in result.items)
    st.markdown(
        f"""
        <div class="case-dialog-hero">
          <div class="case-dialog-kicker">{esc(blueprint['name'])} · 路程时间线</div>
          <div class="case-dialog-title">{esc(result.title)}</div>
          <div class="case-route-line">{route}</div>
          <div class="case-dialog-meta">
            <span>{esc(result.profile.start_area)}出发</span>
            <span>{esc(result.profile.start_time)}</span>
            <span>{result.profile.party_size}人 · {esc(result.profile.relation)}</span>
            <span>{result.profile.window_hours:g}小时窗口</span>
            <span>交通约{result.route_minutes}min</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not result.items:
        st.info("当前案例暂无可展示的路线时间线。")
        return

    cards: List[str] = []
    for idx, item in enumerate(result.items, 1):
        cards.append(
            "<div class='case-timeline-item'>"
            f"<div class='case-timebox'><span>STEP {idx}</span><b>{esc(item.start)}</b><small>至 {esc(item.end)}</small></div>"
            f"<div class='case-node'><div class='case-dot'>{idx}</div></div>"
            "<div>"
            f"<div class='case-item-title'>{esc(item.title)} · {esc(item.place_name)}</div>"
            "<div class='case-item-meta'>"
            f"<span>{esc(item.area)}</span>"
            f"<span>{esc(item.kind)}</span>"
            f"<span>{item.duration_min}分钟</span>"
            "</div>"
            f"<p class='case-item-copy'>{esc(item.reason)}</p>"
            "</div>"
            "</div>"
        )
    st.markdown("<div class='case-timeline-only'>" + "".join(cards) + "</div>", unsafe_allow_html=True)


@st.dialog("路线时间线", width="large")
def render_showcase_timeline_dialog(result: PlanResult, blueprint: Dict[str, Any], dialog_key: str) -> None:
    render_case_timeline_only(result, blueprint)
    if st.button("关闭", key=f"close_case_timeline_{dialog_key}", use_container_width=True, type="secondary"):
        st.rerun()


def render_cost_breakdown(result: PlanResult) -> None:
    transport = result.route_minutes * 3 * result.profile.party_size
    restaurant = 0
    tickets = 0
    for item in result.items:
        if "吃饭" in item.title or "餐" in item.title:
            restaurant += item.price
        else:
            tickets += item.price
    total = max(result.total_cost + transport, 1)
    rows = []
    for label, value in [("交通", transport), ("餐饮", restaurant), ("门票/项目", tickets)]:
        width = max(6, min(100, int(value / total * 100)))
        rows.append(f'<div class="cost-row"><b>{esc(label)}</b><div class="bar"><i style="width:{width}%"></i></div><span>¥{value:,}</span></div>')
    st.markdown(
        f"""
        <div class="panel">
          <div class="section-head"><div><h3>费用结构</h3><p>预算总价已移动到方案顶部，此处保留细分来源。</p></div></div>
          {''.join(rows)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def ensure_execution_results(active_index: int) -> str:
    if "execution_results" not in st.session_state:
        st.session_state.execution_results = {}
    key_prefix = f"variant_{active_index}"
    st.session_state.execution_results.setdefault(key_prefix, [])
    return key_prefix


def render_execution_receipts(active_index: int) -> None:
    key_prefix = ensure_execution_results(active_index)
    records = st.session_state.execution_results[key_prefix]
    if not records:
        return

    cards = []
    for record in records:
        ok = record["result"].get("ok", False)
        cls = "" if ok else " warn"
        state = "成功" if ok else "失败"
        payload = esc(json.dumps(record["result"], ensure_ascii=False))
        cards.append(
            f'<div class="receipt-card{cls}">'
            f'<div class="receipt-top"><div class="receipt-title">{state}：{esc(record["action"])}</div>'
            f'<span class="receipt-state">{state}</span></div>'
            f'<p class="receipt-json">{payload}</p></div>'
        )

    st.markdown(
        '<div class="receipt-panel">'
        '<div class="section-head"><div><h3>执行回执</h3><p>已完成动作的系统返回结果会沉淀在这里，方便确认与复核。</p></div></div>'
        f'<div class="receipt-list">{"".join(cards)}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_actions(result: PlanResult, active_index: int) -> None:
    st.markdown(
        """
        <div class="panel">
          <div class="section-head"><div><h3>一键执行台</h3><p>把推荐转成可执行动作，不停留在纯文字规划。</p></div><span class="pill blue">Action</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    key_prefix = ensure_execution_results(active_index)
    for idx, action in enumerate(result.actions):
        st.markdown(
            f"""
            <div class="action-card">
              <b>{esc(action.label)}</b><br/>
              <span class="small-muted">Tool: {esc(action.tool)} · 风险: {esc(action.risk)} · 状态: {esc(action.status)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(f"执行 {action.action_id}", key=f"exec_{active_index}_{idx}_{action.action_id}", use_container_width=True, type="primary"):
            api_result = get_agent().execute_action(action)
            action.status = "已完成" if api_result.get("ok") else "失败"
            st.session_state.execution_results[key_prefix].append({"action": action.label, "result": api_result})
            st.rerun()
    if st.button("一键执行全部动作", key=f"exec_all_{active_index}", use_container_width=True, type="primary"):
        st.session_state.execution_results[key_prefix] = get_agent().execute_all(result.actions)
        st.rerun()


def render_warnings_and_backups(result: PlanResult) -> None:
    st.markdown(
        """
        <div class="panel notranslate" translate="no">
          <div class="section-head"><div><h3>风险与备选</h3><p>把不确定性前置，提升真实产品可信度。</p></div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    notices = []
    for warning in result.warnings or ["暂无高风险提醒，仍建议出发前确认实时交通与开放时间。"]:
        notices.append(f"<div class='notice warn notranslate' translate='no'>提示：{esc(warning)}</div>")
    for exception in result.exceptions_handled:
        notices.append(f"<div class='notice info notranslate' translate='no'>修复：{esc(exception)}</div>")
    if result.alternatives:
        backups = "".join(f"<span class='pill'>{esc(item)}</span>" for item in result.alternatives[:8])
        notices.append(f"<div class='chips notranslate' translate='no'>{backups}</div>")
    st.markdown("".join(notices), unsafe_allow_html=True)


def render_tools(result: PlanResult) -> None:
    st.markdown(
        """
        <div class="panel">
          <div class="section-head"><div><h3>工具链与评分</h3><p>展示 Agent 的内部工具调用、耗时和评分指标，方便答辩或产品验收。</p></div><span class="pill blue">Trace</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    rows = []
    for call in result.tool_calls:
        rows.append({
            "tool": call.tool,
            "ok": call.ok,
            "latency_ms": call.latency_ms,
            "args": json.dumps(call.args, ensure_ascii=False)[:150],
            "result": json.dumps(call.result, ensure_ascii=False)[:180],
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.markdown("#### Scorecard")
    st.json(result.scorecard)


def render_share(result: PlanResult, active_index: int) -> None:
    st.markdown(
        """
        <div class="panel">
          <div class="section-head"><div><h3>微信分享 / 协同确认</h3><p>生成一个行程确认链接，复制到微信发送给同行人；同行人打开后可提交确认和反馈。</p></div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    default_names = "我,朋友A,朋友B,朋友C" if result.profile.relation == "朋友" else "我,伴侣,孩子"
    names = st.text_input(
        "同行人名单，用英文逗号分隔",
        value=default_names,
        key=f"wechat_participants_{active_index}",
    )

    participants = [x.strip() for x in names.split(",") if x.strip()]

    st.text_area(
        "微信分享文案",
        value=result.share_text,
        height=150,
        key=f"wechat_share_text_{active_index}",
    )

    if st.button("生成微信分享确认链接", use_container_width=True, key=f"create_wechat_link_{active_index}", type="primary"):
        token = create_share_record(result, active_index, participants)
        link = build_share_link(token)

        st.session_state[f"wechat_share_token_{active_index}"] = token
        st.session_state[f"wechat_share_link_{active_index}"] = link

        # 这里继续调用现有 notify Mock，让工具链看起来完整。
        notify_result = get_agent().api.notify(
            channel="微信链接Mock",
            recipients=participants,
            text=f"{result.share_text}\n\n确认链接：{link}",
        )
        st.session_state[f"wechat_notify_result_{active_index}"] = notify_result

    link = st.session_state.get(f"wechat_share_link_{active_index}")
    token = st.session_state.get(f"wechat_share_token_{active_index}")

    if link:
        st.success("微信分享确认链接已生成。点击按钮即可复制，然后粘贴到微信发送。")

        render_copy_link_button(link)

        st.markdown("#### 微信分享链接")
        st.code(link)

        full_text = f"{result.share_text}\n\n请点击链接确认行程：\n{link}"

        st.markdown("#### 可复制到微信的完整文案")
        st.code(full_text)

        render_copy_link_button(full_text, button_text="一键复制完整微信文案")

    if token:
        store = load_share_store()
        record = store.get(token)

        if record:
            st.markdown("### 同行人确认进度")

            if st.button("刷新/查看同行人确认状态", use_container_width=True, key=f"refresh_feedback_{active_index}", type="secondary"):
                st.session_state[f"show_feedback_table_{active_index}"] = True

            if st.session_state.get(f"show_feedback_table_{active_index}", False):
                store = load_share_store()
                record = store.get(token)

                if not record:
                    st.error("没有找到该分享链接对应的确认记录。")
                else:
                    confirmations = record.get("participants", [])

                    if not confirmations:
                        st.info("暂无同行人数据。")
                    else:
                        confirmed_count = sum(1 for p in confirmations if p.get("status") == "已确认")
                        total_count = len(confirmations)

                        st.info(f"当前确认进度：{confirmed_count}/{total_count} 人已确认")

                        rows = ""
                        for p in confirmations:
                            name = esc(p.get("name", ""))
                            status = esc(p.get("status", "待确认"))
                            note = esc(p.get("note", ""))
                            updated_at = esc(p.get("updated_at", ""))

                            if status == "已确认":
                                badge_class = "ok"
                            elif status == "待确认":
                                badge_class = "pending"
                            else:
                                badge_class = "warn"

                            rows += f"""
                            <tr>
                                <td>{name}</td>
                                <td><span class="status-badge {badge_class}">{status}</span></td>
                                <td>{note or "-"}</td>
                                <td>{updated_at or "-"}</td>
                            </tr>
                            """

                        st.markdown(
                            f"""
                            <style>
                            .feedback-table {{
                                width: 100%;
                                border-collapse: collapse;
                                margin-top: 12px;
                                background: white;
                                border-radius: 14px;
                                overflow: hidden;
                                box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
                            }}
                            .feedback-table th {{
                                background: #f8fafc;
                                color: #0f172a;
                                padding: 12px;
                                text-align: left;
                                font-weight: 700;
                                border-bottom: 1px solid #e5e7eb;
                            }}
                            .feedback-table td {{
                                padding: 12px;
                                border-bottom: 1px solid #eef2f7;
                                color: #334155;
                            }}
                            .status-badge {{
                                display: inline-block;
                                padding: 4px 10px;
                                border-radius: 999px;
                                font-size: 13px;
                                font-weight: 700;
                            }}
                            .status-badge.ok {{
                                background: #dcfce7;
                                color: #166534;
                            }}
                            .status-badge.pending {{
                                background: #fef9c3;
                                color: #854d0e;
                            }}
                            .status-badge.warn {{
                                background: #fee2e2;
                                color: #991b1b;
                            }}
                            </style>

                            <table class="feedback-table">
                                <thead>
                                    <tr>
                                        <th>同行人</th>
                                        <th>确认状态</th>
                                        <th>反馈意见</th>
                                        <th>更新时间</th>
                                    </tr>
                                </thead>
                                {rows}
                            </table>
                            """,
                            unsafe_allow_html=True,
                        )

                        all_confirmed = all(p.get("status") == "已确认" for p in confirmations)

                        if all_confirmed:
                            st.success("所有同行人已确认，可以进入一键执行。")
                        else:
                            st.warning("仍有同行人未确认，或有人提出修改意见。")

            confirmations = record.get("participants", [])
            feedback_text = "；".join(
                f"{p.get('name')}：{p.get('status')} {p.get('note')}"
                for p in confirmations
                if p.get("status") != "待确认"
            )

            if st.button("根据同行反馈重新优化方案", use_container_width=True, key=f"regen_by_feedback_{active_index}", type="primary"):
                new_prompt = (
                    result.profile.raw_goal
                    + "\n\n同行人反馈："
                    + feedback_text
                    + "\n请根据反馈重新优化方案，优先满足少走路、少排队、换餐厅、时间调整等要求。"
                )

                overrides = {
                    "start_area": result.profile.start_area,
                    "start_time": result.profile.start_time,
                    "window_hours": result.profile.window_hours,
                    "party_size": result.profile.party_size,
                    "budget_per_person": result.profile.budget_per_person,
                    "relation": result.profile.relation,
                }

                with st.spinner("正在根据同行人反馈重新生成方案..."):
                    st.session_state.variant_results = build_plan_variants(new_prompt, overrides)
                    st.session_state.pending_goal_prompt = new_prompt
                    st.session_state.active_variant = 0
                    st.session_state.execution_results = {}
                    st.session_state.plan_confirmed = False
                    st.session_state.confirmed_plan_index = None

                st.success("已根据同行反馈重新生成方案。")
                st.rerun()


def render_plan_detail_tabs(result: PlanResult, blueprint: Dict[str, Any], active_index: int) -> None:
    detail_tab, action_tab, risk_tab, trace_tab, share_tab = st.tabs(["路线时间线", "执行与费用", "风险备选", "工具评分", "分享确认"])
    with detail_tab:
        left, right = st.columns([0.56, 0.44], gap="large")
        with left:
            render_plan_map(result, blueprint)
        with right:
            render_route_detail_panel(result, blueprint)
        render_timeline(result.items)
    with action_tab:
        col1, col2 = st.columns([0.55, 0.45], gap="large")
        with col1:
            render_actions(result, active_index)
        with col2:
            render_cost_breakdown(result)
            render_execution_receipts(active_index)
    with risk_tab:
        render_warnings_and_backups(result)
    with trace_tab:
        render_tools(result)
    with share_tab:
        render_share(result, active_index)


def render_solution_module() -> None:
    variants: List[Dict[str, Any]] = st.session_state.get("variant_results", [])
    active_index = min(st.session_state.get("active_variant", 0), max(0, len(variants) - 1))
    st.markdown(
        """
        <div class="section-card">
          <div class="section-head">
            <div><h2>方案决策工作台</h2><p>在一个视图中完成多路线比较、预算判断、路线时间线核对、执行动作确认和风险复核，帮助运营人员快速交付可信方案。</p></div>
            <span class="pill blue">Solution Builder</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not variants:
        st.markdown(
            """
            <div class="panel">
              <div class="section-head">
                <div>
                  <h3>还没有生成方案</h3>
                  <p>请先到「02 智能生成」输入目标并生成三套路线；也可以使用系统内置的标准场景快速创建一组可查看的行程方案。</p>
                </div>
                <span class="pill blue">Ready</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("生成默认行程方案", use_container_width=True, type="primary"):
            ensure_initial_variants()
            st.rerun()
        return

    selected = render_variant_selector(variants, active_index)
    if selected != active_index:
        st.session_state.active_variant = selected
        st.session_state.plan_confirmed = False
        st.session_state.confirmed_plan_index = None
        st.rerun()

    active_index = min(st.session_state.get("active_variant", 0), max(0, len(variants) - 1))
    st.session_state.active_variant = active_index
    active_bundle = variants[active_index]
    result: PlanResult = active_bundle["result"]
    blueprint: Dict[str, Any] = active_bundle["blueprint"]
    render_budget_and_summary(result, blueprint)

    # 方案确认区域
    st.markdown("### 方案确认")

    if st.session_state.get("plan_confirmed") and st.session_state.get("confirmed_plan_index") == active_index:
        st.success(f"当前方案已确认：{blueprint['name']}。现在可以一键执行订票、订座、通知和订单创建。")
    else:
        st.info("请先确认当前方案，确认后才可以进入一键执行流程。")

    if st.button("确认此方案", use_container_width=True, type="primary"):
        st.session_state.confirmed_plan_index = active_index
        st.session_state.plan_confirmed = True
        st.success("方案已确认，可以一键执行。")
        st.rerun()

    render_plan_detail_tabs(result, blueprint, active_index)


def render_showcase_module() -> None:
    st.markdown(
        """
        <div class="section-card">
          <div class="section-head">
            <div><h2>精选场景方案</h2><p>面向常见城市出行场景沉淀标准化案例，帮助团队快速理解不同人群、天气、预算和体验偏好下的行程编排能力。</p></div>
            <span class="pill blue">Best Cases</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    cols = st.columns(3, gap="medium")
    for idx, (col, case) in enumerate(zip(cols, SHOWCASE)):
        with col:
            st.markdown(
                f"""
                <div class="showcase-card">
                  <span class="pill blue">{esc(case['tag'])}</span>
                  <div class="showcase-title">{esc(case['title'])}</div>
                  <div class="showcase-copy">{esc(case['copy'])}</div>
                  <div class="chips"><span class="pill green">路线时间线</span><span class="pill blue">地点顺序</span><span class="pill">时长安排</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("查看完整方案", key=f"showcase_select_{idx}", use_container_width=True, type="secondary"):
                active_bundle = ensure_showcase_case(idx)
                render_showcase_timeline_dialog(
                    active_bundle["result"],
                    active_bundle["blueprint"],
                    f"showcase_{idx}",
                )

    if "variant_results" in st.session_state:
        st.markdown("### 当前生成结果精选")
        variants: List[Dict[str, Any]] = st.session_state.variant_results
        cols2 = st.columns(3, gap="medium")
        for idx, (col, bundle) in enumerate(zip(cols2, variants)):
            result: PlanResult = bundle["result"]
            blueprint = bundle["blueprint"]
            names = " → ".join(route_names(result))
            with col:
                st.markdown(
                    f"""
                    <div class="digest-card">
                      <span class="pill blue">{esc(blueprint['name'])}</span>
                      <div class="digest-title" style="margin-top:12px;">{esc(result.title)}</div>
                      <div class="digest-copy">{esc(names)}</div>
                      <div class="chips"><span class="pill">¥{result.total_cost:,}</span><span class="pill">{result.route_minutes}min</span><span class="pill">{len(result.actions)} actions</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("查看此结果", key=f"showcase_generated_select_{idx}", use_container_width=True, type="secondary"):
                    render_showcase_timeline_dialog(result, blueprint, f"generated_{idx}")


def render_author_module() -> None:
    st.markdown(
        """
        <div class="section-card notranslate" translate="no">
          <div class="section-head">
            <div><h2>项目团队</h2><p>展示产品设计、算法实现、工程开发和场景运营能力，呈现从需求洞察到系统落地的完整协作链路。</p></div>
            <span class="pill blue">Author Carousel</span>
          </div>
        </div>
        <style>
        .author-mini-grid {
          display: grid;
          grid-template-columns: repeat(var(--author-cols, 4), minmax(0, 1fr));
          gap: 16px;
        }
        .author-mini-card {
          min-height: 258px;
          border: 1px solid var(--line);
          border-radius: 10px;
          background: #fff;
          box-shadow: var(--shadow-soft);
          padding: 18px;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .author-mini-avatar {
          width: 72px;
          height: 72px;
          border-radius: 12px;
          background: linear-gradient(135deg, var(--blue), var(--cyan), var(--violet));
          color: #fff;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 26px;
          font-weight: 950;
          overflow: hidden;
          border: 1px solid rgba(16, 24, 40, .08);
          box-shadow: 0 8px 22px rgba(16, 24, 40, .10);
        }
        .author-mini-avatar img {
          width: 100%;
          height: 100%;
          display: block;
          object-fit: cover;
        }
        .author-mini-name {
          font-size: 22px;
          font-weight: 950;
          color: var(--ink);
          line-height: 1.2;
        }
        .author-mini-subtitle {
          color: var(--muted);
          font-size: 13px;
          line-height: 1.55;
        }
        .author-mini-copy {
          color: #344054;
          font-size: 13px;
          line-height: 1.65;
          flex: 1;
        }
        @media (max-width: 1080px) {
          .author-mini-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 760px) {
          .author-mini-grid { grid-template-columns: 1fr; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    slides = ["团队主页", "技术能力", "产品亮点"]
    slide = st.radio("切换团队信息", slides, horizontal=True, label_visibility="collapsed")

    def render_author_card_grid(
        cards: List[Dict[str, Any]],
        columns: int,
        default_avatar: str = "",
        use_images: bool = False,
        show_subtitle: bool = False,
    ) -> None:
        card_html: List[str] = []
        for card in cards:
            chip_html = "".join(f'<span class="pill blue">{esc(tag)}</span>' for tag in card["tags"])
            if use_images:
                avatar_src = image_data_uri(card.get("avatar_image", ""))
                avatar_html = (
                    f'<img src="{esc(avatar_src)}" alt="{esc(card["title"])} avatar">'
                    if avatar_src
                    else esc(card.get("avatar", default_avatar))
                )
            else:
                avatar_html = esc(card.get("avatar", default_avatar))
            subtitle_html = (
                f'<div class="author-mini-subtitle">{esc(card["subtitle"])}</div>'
                if show_subtitle and card.get("subtitle")
                else ""
            )
            card_html.append(
                "".join(
                    [
                        '<div class="author-mini-card notranslate" translate="no">',
                        f'<div class="author-mini-avatar">{avatar_html}</div>',
                        f'<div class="author-mini-name">{esc(card["title"])}</div>',
                        subtitle_html,
                        f'<div class="author-mini-copy">{esc(card["copy"])}</div>',
                        f'<div class="chips">{chip_html}</div>',
                        "</div>",
                    ]
                )
            )
        grid_html = (
            f'<div class="author-mini-grid notranslate" translate="no" style="--author-cols:{columns};">'
            + "".join(card_html)
            + "</div>"
        )
        st.markdown(grid_html, unsafe_allow_html=True)

    if slide == "团队主页":
        author_cards = [
            {
                "title": "丁子俊",
                "avatar": "丁",
                "avatar_image": "assets/avatar_ding.jpg",
                "subtitle": "南洋理工大学（Nanyang Technological University） · 计算机科学与技术（信号处理与机器学习）",
                "copy": "专注于 AI Agent、LLM 应用与前端产品设计，擅长从需求分析、系统架构到界面实现，完成可落地、可展示、可扩展的智能化项目。",
                "tags": ["AIGC", "深度学习", "人工智能", "机器学习"],
            },
            {
                "title": "孔维颖",
                "avatar": "孔",
                "avatar_image": "assets/avatar_kong.jpg",
                "subtitle": "南洋理工大学（Nanyang Technological University） · 计算机科学与技术（信号处理与机器学习）",
                "copy": "关注人工智能、深度学习与全栈开发，致力于将 AI Agent 技术应用于真实业务场景，构建具备实用价值和良好交互体验的智能系统。",
                "tags": ["扩散模型", "液态神经网络", "大语言模型", "计算机视觉"],
            },
            {
                "title": "林智宏",
                "avatar": "林",
                "avatar_image": "assets/avatar_lin.jpg",
                "subtitle": "香港大学（The University of Hong Kong） · 计算机科学与技术（计算机科学）",
                "copy": "围绕 AI Agent 与智能决策系统开展项目实践，关注自然语言理解、路线规划、多方案生成与产品级交互设计，持续探索 AI 技术在实际场景中的落地价值。",
                "tags": ["JAVA", "数据挖掘", "计算机视觉", "深度学习"],
            },
        ]

        render_author_card_grid(author_cards, columns=3, use_images=True, show_subtitle=True)
        return

    if slide == "技术能力":
        ability_cards = [
            {
                "title": "技术 1",
                "copy": "具备 Python、前端开发、机器学习与大语言模型应用基础，能够完成从数据处理、模型调用到网页交互展示的完整开发流程。",
                "tags": ["Python", "Frontend", "Machine Learning", "LLM"],
            },
            {
                "title": "技术 2",
                "copy": "熟悉 AI Agent 基本架构，理解 Prompt Engineering、工具调用、结构化输出、多方案生成与用户意图解析等核心能力。",
                "tags": ["AI Agent", "Prompt Engineering", "Tool Calling", "Structured Output"],
            },
            {
                "title": "技术 3",
                "copy": "掌握机器学习、深度学习、自然语言处理等基础知识，能够结合实际场景设计智能化解决方案，并通过 Web 页面进行产品化呈现。",
                "tags": ["Machine Learning", "Deep Learning", "NLP", "Web Product"],
            },
            {
                "title": "技术 4",
                "copy": "关注 LLM 应用开发与智能系统工程化，具备将自然语言需求转化为结构化任务、执行流程和可视化结果的实践经验。",
                "tags": ["LLM App", "AI Engineering", "Task Flow", "Visualization"],
            },
        ]

        render_author_card_grid(ability_cards, columns=4, default_avatar="技")
        return

    if  slide == "产品亮点":
        highlight_cards = [
            {
                "title": "亮点 1",
                "copy": "产品以城市出行规划为核心场景，融合自然语言理解、智能参数解析、路线生成、费用估算与多方案对比，提升用户决策效率。",
                "tags": ["城市出行", "参数解析", "路线生成", "方案对比"],
            },
            {
                "title": "亮点 2",
                "copy": "系统支持用户通过一句话描述出行需求，自动生成三套不同风格的旅行方案，并提供路线、预算、风险提醒和执行建议。",
                "tags": ["一句话输入", "三套方案", "预算估算", "风险提醒"],
            },
            {
                "title": "亮点 3",
                "copy": "团队不仅关注算法结果，也重视产品体验，通过高级简约的界面设计，让 AI 生成内容更加清晰、可信、可执行。",
                "tags": ["产品体验", "商业 UI", "可信输出", "可执行"],
            },
            {
                "title": "亮点 4",
                "copy": "围绕真实业务流程构建产品化界面，体现 AI Agent 技术、产品设计、前端工程和用户体验的系统化结合。",
                "tags": ["Commercial UI", "AI Agent", "Frontend", "UX Design"],
            },
        ]

        render_author_card_grid(highlight_cards, columns=4, default_avatar="亮")
        return

def main() -> None:
    # 如果有待更新的新 prompt，先在所有输入框生成之前更新
    if "pending_goal_prompt" in st.session_state:
        st.session_state.goal_prompt = st.session_state.pending_goal_prompt
        del st.session_state.pending_goal_prompt

    params = st.query_params
    if "share" in params:
        token = params.get("share")
        render_wechat_confirm_page(token)
        return

    if "goal_prompt" not in st.session_state:
        st.session_state.goal_prompt = DEFAULT_PROMPT
    st.session_state.setdefault("active_variant", 0)

    # 方案确认状态
    if "confirmed_plan_index" not in st.session_state:
        st.session_state.confirmed_plan_index = None

    if "plan_confirmed" not in st.session_state:
        st.session_state.plan_confirmed = False

    _ensure_sidebar_defaults()

    render_topbar()
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "01 产品优势",
        "02 智能生成",
        "03 方案实现",
        "04 优秀案例",
        "05 团队能力",
    ])
    with tab1:
        render_advantages_module()
    with tab2:
        render_input_module()
    with tab3:
        render_solution_module()
    with tab4:
        render_showcase_module()
    with tab5:
        render_author_module()


if __name__ == "__main__":
    main()
