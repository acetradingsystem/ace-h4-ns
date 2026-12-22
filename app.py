import streamlit as st
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

CSS_BASE = """<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;700;800&display=swap');

* { font-family: 'Syne', sans-serif; }
.stApp { background-color: #0a0a0f; }
#MainMenu, footer, header { visibility: hidden; }

.ace-header {
    background: linear-gradient(135deg, #0a0a0f 0%, #0d1a2e 50%, #0a0a0f 100%);
    border-bottom: 1px solid #1a2a4a;
    padding: 2rem 0 1.5rem 0;
    text-align: center;
    margin-bottom: 2rem;
}
.ace-logo {
    font-family: 'Space Mono', monospace;
    font-size: 3.5rem;
    font-weight: 700;
    letter-spacing: 0.3em;
    background: linear-gradient(135deg, #FFD700, #FFA500, #FFD700);
    background-size: 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmer 3s infinite;
}
@keyframes shimmer { 0% { background-position: 0% } 100% { background-position: 200% } }
.ace-subtitle { color: #a0c8e8; font-size: 0.75rem; letter-spacing: 0.4em; text-transform: uppercase; margin-top: 0.3rem; }
.ace-tagline  { color: #4a6080; font-size: 0.65rem; letter-spacing: 0.3em; text-transform: uppercase; margin-top: 0.2rem; }

.rule-box {
    background: #0d1520;
    border: 1px solid #1a3a1a;
    border-radius: 8px;
    padding: 1rem 1.5rem;
    margin-bottom: 1.5rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.72rem;
    color: #6a90b0;
    line-height: 2;
}
.rule-highlight { color: #FFD700; font-weight: 700; }

.bull-header { color: #00d4aa; font-family: 'Space Mono', monospace; font-size: 0.75rem; letter-spacing: 0.3em; margin-bottom: 1rem; }
.bear-header { color: #ff6b6b; font-family: 'Space Mono', monospace; font-size: 0.75rem; letter-spacing: 0.3em; margin-bottom: 1rem; margin-top: 2rem; }

.bull-card {
    background: #0a1a0a;
    border: 1px solid #00d4aa;
    border-radius: 8px;
    padding: 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 20px rgba(0,212,170,0.08);
}
.bear-card {
    background: #1a0a0a;
    border: 1px solid #ff6b6b;
    border-radius: 8px;
    padding: 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 20px rgba(255,107,107,0.08);
}
.holy-grail-card {
    background: #0d1a0d;
    border: 2px solid #FFD700;
    border-radius: 8px;
    padding: 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 30px rgba(255,215,0,0.15);
}

.coin-name { font-size: 1.2rem; font-weight: 700; font-family: 'Space Mono', monospace; }
.bull-name { color: #00d4aa; }
.bear-name { color: #ff6b6b; }
.gold-name { color: #FFD700; }

.metric-label { font-size: 0.58rem; letter-spacing: 0.2em; text-transform: uppercase; color: #6a90b0; margin-bottom: 2px; }
.metric-value { font-size: 0.88rem; font-family: 'Space Mono', monospace; color: #b0d0f0; }
.metric-green { color: #00d4aa; }
.metric-red   { color: #ff6b6b; }
.metric-gold  { color: #FFD700; }

.ma-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 3px;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    background: #FFD700;
    color: #000;
    margin-left: 8px;
}
.h1-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 3px;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    background: #4a90e2;
    color: #fff;
    margin-left: 8px;
}

.stat-box {
    background: #0d1520;
    border: 1px solid #1a2a3a;
    border-radius: 8px;
    padding: 1rem;
    text-align: center;
}
.stat-number { font-size: 2rem; font-weight: 700; font-family: 'Space Mono', monospace; }
.stat-label  { font-size: 0.6rem; letter-spacing: 0.3em; text-transform: uppercase; color: #6a90b0; margin-top: 0.2rem; }

.no-results {
    text-align: center;
    padding: 3rem;
    color: #6a90b0;
    font-family: 'Space Mono', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.15em;
    border: 1px dashed #1a2a3a;
    border-radius: 8px;
    line-height: 2.5;
}
.timestamp { font-family: 'Space Mono', monospace; font-size: 0.65rem; color: #4a6080; text-align: center; margin-bottom: 1.2rem; }

</style>"""

# ═══════════════════════════════════════════════════════════════════════════════
#  ACE H4 CORE — shared bar builder + detectors (rules from the Velez course notes)
# ═══════════════════════════════════════════════════════════════════════════════
import numpy as np
import pandas as pd
import requests

TZNAME = "America/Toronto"

# ── TUNABLE SETTINGS (change here, nothing else needs touching) ───────────────
FEED_DELAY_MIN   = 15     # minutes Yahoo may lag; a bar counts as closed only after end + this
NARROW_GAP_PCT   = 3.0    # Narrow State: |MA20-MA200| / MA200 <= this %
NARROW_MIN_BARS  = 5      # ...and it was narrow on at least this many of the previous 10 bars
CLEAR_BARS       = 5      # Clearing Elephant Bar must close beyond the last 5 bars' extreme
EB_MIN_RATIO     = 2.0    # elephant body >= 2x the average body of the last 20 bars ("no squinting")
EB_MIN_BODY_FRAC = 0.60   # solid bar: body >= 60% of its range
CLOSE_POS_MIN    = 67.0   # closes in the top (bottom) third = still in control (2/3 rule)
FLAT200_PCT      = 1.0    # 200sma "flat" if it moved <= this % over the last 20 bars
EB_PLUS_RISK_PCT = 4.0    # if the event stop risks more than this %, suggest the 2/3-mark stop
WIDE_PRICE_PCT   = 4.0    # Wide State: price is this % (or more) from the 20sma ...
WIDE_MA_PCT      = 6.0    # ... and the 20sma is this % (or more) from the 200sma
TAIL_FRAC        = 2 / 3  # tail bar: the tail is at least 2/3 of the bar's range
TAIL_MIN_RANGE   = 1.0    # tail bar range must be >= this x the average range of the last 20 bars
RUN_BARS         = 3      # exhausting EB comes after a run of at least this many same-color bars
FAILED_EXT_PCT   = 1.5    # Law #4: a failed retest must come within this % of the prior extreme
MIN_PRICE        = 5.0
MIN_BARS         = 215    # 200 for the MA + history for the narrow-state count


# ── BAR BUILDING ──────────────────────────────────────────────────────────────
def _prep(df):
    """Keep regular-session candles only, in Toronto time. Yahoo labels a candle by its START."""
    if df is None or len(df) == 0:
        return None
    d = df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if d.empty:
        return None
    if d.index.tz is None:
        d.index = d.index.tz_localize("UTC")
    d.index = d.index.tz_convert(TZNAME)
    d = d.between_time("09:30", "15:59")
    return d if len(d) else None


def _group(d, am_end_min, exact):
    """Group candles into two bars a day: morning (starts before 12:00) and afternoon."""
    d = d.copy()
    mins = d.index.hour * 60 + d.index.minute
    d["date"] = d.index.normalize()
    d["part"] = (mins >= 720).astype(int)
    d["sub"] = mins
    g = d.groupby(["date", "part"], sort=True).agg(
        Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"),
        Close=("Close", "last"), Volume=("Volume", "sum"),
        first_sub=("sub", "first"), last_sub=("sub", "last")).reset_index()
    g["end"] = g["date"] + pd.to_timedelta(np.where(g["part"] == 0, am_end_min, 960), unit="m")
    g["start"] = g["date"] + pd.to_timedelta(g["first_sub"], unit="m")
    g["exact"] = exact
    return g


def build_h4(h1, m30, now=None):
    """
    H4 bars like Barchart's TSX H4: a morning bar (to 12:00 ET) and an afternoon bar (12:00-4:00 ET).
    Recent days use 30-minute candles (exact 12:00 cut). Older days use hourly candles (morning bar
    then ends 12:30 — a small approximation that only touches the 200sma history).
    Bars that are not finished yet are dropped.
    """
    now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz=TZNAME)
    if now.tzinfo is None:
        now = now.tz_localize(TZNAME)
    h1p, m30p = _prep(h1), _prep(m30)
    frames, cutoff = [], None
    if m30p is not None:
        b30 = _group(m30p, 720, True)
        dates = sorted(b30["date"].unique())
        cutoff = dates[1] if len(dates) > 1 else dates[0]      # first day may be partial: skip it
        frames.append(b30[b30["date"] >= cutoff])
    if h1p is not None:
        b1 = _group(h1p, 750, False)
        if cutoff is not None:
            b1 = b1[b1["date"] < cutoff]
        frames.insert(0, b1)
    if not frames:
        return None
    bars = pd.concat(frames, ignore_index=True).sort_values("start").reset_index(drop=True)
    if bars.empty:
        return None
    delay = pd.Timedelta(minutes=FEED_DELAY_MIN)
    today = now.normalize()
    need = np.where(bars["part"] == 0, 690, 930)               # the 11:30 / 15:30 candle must be there
    finished = (bars["end"] + delay <= now) & ((bars["date"] < today) | (bars["last_sub"] >= need))
    bars = bars[finished].set_index("start")
    return bars if len(bars) else None


def add_ma(b):
    b = b.copy()
    for n in (8, 20, 200):
        b[f"ma{n}"] = b["Close"].rolling(n).mean()
    return b


def bar_label(date, part):
    return f"{pd.Timestamp(date):%a %b %d} · {'AM bar (9:30–12:00)' if part == 0 else 'PM bar (12:00–4:00)'}"


def expected_latest(now=None):
    """The most recent bar that should be closed (and published) by now: (date, part)."""
    now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz=TZNAME)
    if now.tzinfo is None:
        now = now.tz_localize(TZNAME)
    delay = pd.Timedelta(minutes=FEED_DELAY_MIN)
    for back in range(0, 9):
        day = now.normalize() - pd.Timedelta(days=back)
        if day.weekday() >= 5:
            continue
        for part, mins in ((1, 960), (0, 720)):
            if day + pd.Timedelta(minutes=mins) + delay <= now:
                return day, part
    return None


# ── HELPERS ───────────────────────────────────────────────────────────────────
def get_tsx_symbols():
    try:
        url = "https://www.tsx.com/json/company-directory/search/tsx/^*"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        data = r.json()
        excluded = ["etf", "cdr", "trust", "fund", "index", "ishares", "vanguard",
                    "horizons", "debenture", "warrant", "bond", "preferred", "reit"]
        symbols = []
        for c in data.get("results", []):
            sym = c.get("symbol", "").strip()
            name = c.get("name", "").lower()
            if not sym or "." in sym:
                continue
            if any(k in name for k in excluded):
                continue
            symbols.append(f"{sym}.TO")
        return symbols
    except Exception:
        return ["SHOP.TO", "BB.TO", "LSPD.TO", "NFI.TO", "MRE.TO", "TLRY.TO",
                "ATZ.TO", "GIL.TO", "DOL.TO", "MRU.TO", "WSP.TO", "CAE.TO"]


def sector_excluded(tk):
    try:
        info = tk.info
        sector = (info.get("sector", "") or "").lower()
        industry = (info.get("industry", "") or "").lower()
        excl_s = ["basic materials", "energy", "utilities", "real estate"]
        excl_i = ["gold", "silver", "copper", "mining", "oil", "gas", "coal", "uranium", "etf", "trust"]
        return any(s in sector for s in excl_s) or any(s in industry for s in excl_i)
    except Exception:
        return False


def latest_bar_info(symbol="RY.TO"):
    """Date/part of the newest closed H4 bar Yahoo has for a liquid reference stock."""
    import yfinance as yf
    tk = yf.Ticker(symbol)
    bars = build_h4(tk.history(period="1y", interval="1h"), tk.history(period="60d", interval="30m"))
    if bars is None:
        return None
    r = bars.iloc[-1]
    return r["date"], int(r["part"])


def _body(df):
    return (df["Close"] - df["Open"]).abs()


# ── NARROW STATE: CLEARING ELEPHANT BAR (Position +1 / -1) ────────────────────
def eval_ns(b):
    if b is None or len(b) < MIN_BARS:
        return None
    t = b.iloc[-1]
    o, h, l, c = float(t.Open), float(t.High), float(t.Low), float(t.Close)
    rng = h - l
    ma20, ma200 = float(t.ma20), float(t.ma200)
    if rng <= 0 or c < MIN_PRICE or np.isnan(ma200):
        return None

    gap = abs(ma20 - ma200) / ma200 * 100
    if gap > NARROW_GAP_PCT:
        return None
    gaps = (b["ma20"] - b["ma200"]).abs() / b["ma200"] * 100
    if int((gaps.iloc[-11:-1] <= NARROW_GAP_PCT).sum()) < NARROW_MIN_BARS:
        return None

    prev20 = b.iloc[-21:-1]
    avg_body = float(_body(prev20).mean())
    body = abs(c - o)
    if avg_body <= 0:
        return None
    eb_ratio = body / avg_body
    if eb_ratio < EB_MIN_RATIO or body / rng < EB_MIN_BODY_FRAC:
        return None

    prevn = b.iloc[-1 - CLEAR_BARS:-1]
    bull = c > o and c > float(prevn["High"].max())
    bear = c < o and c < float(prevn["Low"].min())
    if not (bull or bear):
        return None
    close_pos = (c - l) / rng * 100 if bull else (h - c) / rng * 100
    if close_pos < CLOSE_POS_MIN:
        return None

    look = prev20.iloc[::-1]
    if bull:
        hits = look["High"].values >= c
    else:
        hits = look["Low"].values <= c
    cleared = int(np.argmax(hits)) if hits.any() else len(look)

    ma200_then = float(b["ma200"].iloc[-21])
    slope200 = (ma200 - ma200_then) / ma200_then * 100
    flat200 = abs(slope200) <= FLAT200_PCT
    ma20_then = float(b["ma20"].iloc[-6])
    ma20_with = (ma20 > ma20_then) if bull else (ma20 < ma20_then)

    if bull:
        entry, stop_event = h + 0.01, l - 0.01
        stop_23 = l + rng * 2 / 3 - 0.01
    else:
        entry, stop_event = l - 0.01, h + 0.01
        stop_23 = h - rng * 2 / 3 + 0.01
    risk_pct = abs(entry - stop_event) / entry * 100
    plus = risk_pct > EB_PLUS_RISK_PCT
    stop_use = stop_23 if plus else stop_event

    ma_score = 4 if gap < 0.5 else 3 if gap < 1.0 else 2 if gap < 2.0 else 1
    eb_score = 3 if eb_ratio >= 3.5 else 2 if eb_ratio >= 2.75 else 1
    pos_score = 2 if close_pos >= 90 else 1 if close_pos >= 80 else 0
    clr_score = 2 if cleared >= 8 else 1 if cleared >= 6 else 0
    flat_score = 1 if flat200 else 0
    score = ma_score + eb_score + pos_score + clr_score + flat_score

    return {
        "direction": "BULL" if bull else "BEAR", "score": score,
        "close": round(c, 2), "volume": int(t.Volume),
        "entry": round(entry, 2), "stop_event": round(stop_event, 2), "stop_23": round(stop_23, 2),
        "stop_use": round(stop_use, 2), "stop_kind": "2/3 mark (EB Plus)" if plus else "event stop",
        "risk_pct": round(risk_pct, 2), "eb_ratio": round(eb_ratio, 1), "close_pos": round(close_pos, 1),
        "cleared": cleared, "gap": round(gap, 2), "ma20": round(ma20, 2), "ma200": round(ma200, 2),
        "flat200": flat200, "slope200": round(slope200, 2), "ma20_with": bool(ma20_with),
        "prime": bool(flat200 and cleared >= 5),
        "bar": bar_label(t["date"], int(t["part"])),
    }


# ── WIDE STATE: COUNTER-TREND REVERSALS (Position +3 / -3) ────────────────────
def _failed_extreme(b, up):
    """Law #4 (approximate): 2+ higher highs (lower lows), then a retest that fails to make a new extreme."""
    if len(b) < 24:
        return False
    w = b.iloc[-24:]
    s = w["High"] if up else w["Low"]
    ext = [(s.iloc[i:i + 5].max() if up else s.iloc[i:i + 5].min()) for i in (0, 5, 10, 15)]
    steps = sum(1 for x, y in zip(ext, ext[1:]) if (y > x if up else y < x))
    prior = max(ext) if up else min(ext)
    recent = s.iloc[-4:]
    r_ext = recent.max() if up else recent.min()
    near = abs(r_ext - prior) / prior * 100 <= FAILED_EXT_PCT
    failed = (r_ext < prior) if up else (r_ext > prior)
    return bool(steps >= 2 and near and failed)


def eval_ws(b):
    if b is None or len(b) < MIN_BARS:
        return None
    t, p = b.iloc[-1], b.iloc[-2]
    o, h, l, c = float(t.Open), float(t.High), float(t.Low), float(t.Close)
    rng = h - l
    ma20, ma200 = float(t.ma20), float(t.ma200)
    if rng <= 0 or c < MIN_PRICE or np.isnan(ma200):
        return None
    dist = (c - ma20) / ma20 * 100
    spread = (ma20 - ma200) / ma200 * 100
    up3 = c > ma20 > ma200 and dist >= WIDE_PRICE_PCT and spread >= WIDE_MA_PCT
    dn3 = c < ma20 < ma200 and dist <= -WIDE_PRICE_PCT and spread <= -WIDE_MA_PCT
    if not (up3 or dn3):
        return None

    prev20 = b.iloc[-21:-1]
    avg_body = float(_body(prev20).mean())
    avg_rng = float((prev20["High"] - prev20["Low"]).mean())
    if avg_body <= 0 or avg_rng <= 0:
        return None
    body = abs(c - o)
    upper = h - max(o, c)
    lower = min(o, c) - l
    big = rng >= avg_rng * TAIL_MIN_RANGE
    prng = float(p.High - p.Low)
    p_body = float(p.Close - p.Open)

    events = []       # (name, points, is_trigger)
    if up3:                                   # overextended rally -> look to SELL (CAS)
        if upper / rng >= TAIL_FRAC and big:
            events.append(("Topping Tail", 3 if upper / rng >= 0.8 else 2, True))
        if prng > 0 and p_body > 0 and p_body / prng >= 0.5 and p_body >= avg_body and c < o and c <= float(p.Open):
            events.append(("-180 Reversal", 2, True))
        run = 0
        for i in range(2, 12):
            r = b.iloc[-i]
            if r.Close > r.Open:
                run += 1
            else:
                break
        if c > o and body / avg_body >= EB_MIN_RATIO and body / rng >= EB_MIN_BODY_FRAC and run >= RUN_BARS:
            events.append(("Exhausting EB", 1, False))
    else:                                     # overextended drop -> look to BUY (CDB)
        if lower / rng >= TAIL_FRAC and big:
            events.append(("Bottoming Tail", 3 if lower / rng >= 0.8 else 2, True))
        if prng > 0 and p_body < 0 and abs(p_body) / prng >= 0.5 and abs(p_body) >= avg_body and c > o and c >= float(p.Open):
            events.append(("+180 Reversal", 2, True))
        run = 0
        for i in range(2, 12):
            r = b.iloc[-i]
            if r.Close < r.Open:
                run += 1
            else:
                break
        if c < o and body / avg_body >= EB_MIN_RATIO and body / rng >= EB_MIN_BODY_FRAC and run >= RUN_BARS:
            events.append(("Exhausting EB", 1, False))
    if not events:
        return None
    events.sort(key=lambda e: -e[1])
    trigger = any(e[2] for e in events)

    side = "SHORT" if up3 else "LONG"
    entry = stop = rr = None
    target = round(ma20, 2)
    if trigger:
        if side == "SHORT":
            entry, stop = l - 0.01, h + 0.01
            risk, reward = stop - entry, entry - ma20
        else:
            entry, stop = h + 0.01, l - 0.01
            risk, reward = entry - stop, ma20 - entry
        rr = round(reward / risk, 1) if risk > 0 else None

    law4 = _failed_extreme(b, up3)
    same = b.iloc[-41:-1]
    same = same[same["part"] == t["part"]].tail(10)
    vol_ratio = float(t.Volume) / float(same["Volume"].mean()) if len(same) and same["Volume"].mean() > 0 else 0.0

    adist = abs(dist)
    loc_score = 3 if adist >= 8 else 2 if adist >= 6 else 1
    ev_score = events[0][1]
    rr_score = 0 if rr is None else 2 if rr >= 3 else 1 if rr >= 2 else 0
    score = loc_score + ev_score + (2 if law4 else 0) + rr_score + (1 if vol_ratio >= 1.5 else 0)

    tail_pct = round((upper if up3 else lower) / rng * 100)
    return {
        "side": side, "position": "+3" if up3 else "-3", "events": [e[0] for e in events], "trigger": trigger,
        "score": score, "close": round(c, 2), "volume": int(t.Volume),
        "entry": None if entry is None else round(entry, 2), "stop": None if stop is None else round(stop, 2),
        "target": target, "rr": rr, "dist": round(dist, 1), "spread": round(spread, 1),
        "tail_pct": tail_pct, "law4": law4, "vol_ratio": round(vol_ratio, 1),
        "ma20": round(ma20, 2), "ma200": round(ma200, 2),
        "bar": bar_label(t["date"], int(t["part"])),
    }


# ── PER-SYMBOL PIPELINES (stage 1: cheap hourly filter, stage 2: exact 30m bars) ─
def scan_ns(symbol):
    try:
        import yfinance as yf
        tk = yf.Ticker(symbol)
        h1 = tk.history(period="1y", interval="1h")
        rough = build_h4(h1, None)
        if rough is None or len(rough) < MIN_BARS:
            return None
        rough = add_ma(rough)
        r = rough.iloc[-1]
        if np.isnan(r.ma200) or r.Close < MIN_PRICE:
            return None
        if abs(r.ma20 - r.ma200) / r.ma200 * 100 > NARROW_GAP_PCT * 1.5:
            return None
        bars = build_h4(h1, tk.history(period="60d", interval="30m"))
        res = eval_ns(add_ma(bars)) if bars is not None else None
        if res is None or sector_excluded(tk):
            return None
        res["symbol"] = symbol.replace(".TO", "")
        return res
    except Exception:
        return None


def scan_ws(symbol):
    try:
        import yfinance as yf
        tk = yf.Ticker(symbol)
        h1 = tk.history(period="1y", interval="1h")
        rough = build_h4(h1, None)
        if rough is None or len(rough) < MIN_BARS:
            return None
        rough = add_ma(rough)
        r = rough.iloc[-1]
        if np.isnan(r.ma200) or r.Close < MIN_PRICE:
            return None
        d = (r.Close - r.ma20) / r.ma20 * 100
        s = (r.ma20 - r.ma200) / r.ma200 * 100
        loose = (d >= WIDE_PRICE_PCT * 0.7 and s >= WIDE_MA_PCT * 0.7) or (d <= -WIDE_PRICE_PCT * 0.7 and s <= -WIDE_MA_PCT * 0.7)
        if not loose:
            return None
        bars = build_h4(h1, tk.history(period="60d", interval="30m"))
        res = eval_ws(add_ma(bars)) if bars is not None else None
        if res is None or sector_excluded(tk):
            return None
        res["symbol"] = symbol.replace(".TO", "")
        return res
    except Exception:
        return None


def data_check(symbol):
    """Last H4 bars + the raw candle start times Yahoo sent, to compare against Barchart."""
    import yfinance as yf
    tk = yf.Ticker(symbol)
    h1 = tk.history(period="1y", interval="1h")
    m30 = tk.history(period="60d", interval="30m")
    bars = build_h4(h1, m30)
    table = None
    if bars is not None:
        t = bars.tail(6).copy()
        table = pd.DataFrame({
            "Bar": [bar_label(d, int(p)) for d, p in zip(t["date"], t["part"])],
            "Open": t["Open"].round(2).values, "High": t["High"].round(2).values,
            "Low": t["Low"].round(2).values, "Close": t["Close"].round(2).values,
            "Volume": t["Volume"].astype(int).values})
    def times(df):
        d = _prep(df)
        if d is None:
            return []
        last = d[d.index.normalize() == d.index.normalize()[-1]]
        return [x.strftime("%H:%M") for x in last.index]
    return table, times(h1), times(m30)

# ═══════════════════════════════════════════════════════════════════════════════
#  SHARED UI
# ═══════════════════════════════════════════════════════════════════════════════
import inspect
# newer Streamlit uses width="stretch"; older versions need use_container_width=True
STRETCH = {"width": "stretch"} if "width" in inspect.signature(st.button).parameters else {"use_container_width": True}

EXTRA_CSS = """
.warn-box { background:#1a1408; border:1px solid #6a4a10; border-radius:8px; padding:0.8rem 1.2rem; margin-bottom:1.2rem;
            font-family:'Space Mono',monospace; font-size:0.7rem; color:#e0b050; line-height:1.9; text-align:center; }
.ok-box   { background:#0a1a14; border:1px solid #14503a; border-radius:8px; padding:0.8rem 1.2rem; margin-bottom:1.2rem;
            font-family:'Space Mono',monospace; font-size:0.7rem; color:#5fd0a8; line-height:1.9; text-align:center; }
.mini-badge { display:inline-block; padding:2px 8px; border-radius:3px; font-family:'Space Mono',monospace;
              font-size:0.66rem; font-weight:700; margin-left:6px; }
.watch-header { color:#e0b050; font-family:'Space Mono',monospace; font-size:0.75rem; letter-spacing:0.3em; margin:2rem 0 1rem 0; }
.sub-note { font-family:'Space Mono',monospace; font-size:0.62rem; color:#4a6080; margin:-0.4rem 0 1rem 0; letter-spacing:0.08em; }
"""


def inject_css():
    st.markdown(CSS_BASE + "<style>" + EXTRA_CSS + "</style>", unsafe_allow_html=True)


def page_header():
    st.markdown("""
<div class="ace-header">
    <div class="ace-logo">♠ACE</div>
    <div class="ace-subtitle">Accumulation Computation Engine</div>
</div>
""", unsafe_allow_html=True)


def freshness_banner():
    """Tell the user whether Yahoo already has the bar that should be closed right now."""
    try:
        exp = expected_latest()
        got = latest_bar_info()
    except Exception:
        got, exp = None, None
    if got is None or exp is None:
        st.markdown('<div class="warn-box">Could not check how fresh the data is. '
                    'Each result below shows the bar it used.</div>', unsafe_allow_html=True)
    elif (got[0], got[1]) < (exp[0], exp[1]):
        st.markdown(f'<div class="warn-box">Yahoo has not published <b>{bar_label(*exp)}</b> yet.<br>'
                    f'Results use the previous closed bar ({bar_label(*got)}). Wait a few minutes and run again.<br>'
                    f'(On a market holiday this message is normal.)</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="ok-box">Trigger bar: <b>{bar_label(*got)}</b> — closed and in the data.</div>',
                    unsafe_allow_html=True)


def run_scan(scan_fn, noun):
    progress = st.progress(0, text="Fetching TSX symbol list from TMX...")
    symbols = get_tsx_symbols()
    total = len(symbols)
    progress.progress(10, text=f"Scanning {total} TSX stocks for H4 {noun} setups (5-10 min)...")
    results, done = [], 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(scan_fn, s): s for s in symbols}
        for f in as_completed(futures):
            done += 1
            if done % 60 == 0:
                progress.progress(10 + int(done / total * 85), text=f"Progress: {done}/{total} | setups found: {len(results)}")
            try:
                r = f.result()
                if r:
                    results.append(r)
            except Exception:
                pass
    progress.progress(100, text="Scan complete!")
    time.sleep(0.5)
    progress.empty()
    return results


def score_badge(score, gold=10, green=8, blue=6):
    if score >= gold:
        bg, fg = "#FFD700", "#000"
    elif score >= green:
        bg, fg = "#00d4aa", "#000"
    elif score >= blue:
        bg, fg = "#4FC3F7", "#000"
    else:
        bg, fg = "#1a2a3a", "#6a90b0"
    return (f'<span style="background:{bg};color:{fg};padding:2px 10px;border-radius:3px;'
            f'font-family:Space Mono,monospace;font-weight:700;font-size:0.9rem">{score}</span>')


def stat_box(number, label, color_class=""):
    style = "" if color_class else ' style="color:#fff"'
    st.markdown(f'<div class="stat-box"><div class="stat-number {color_class}"{style}>{number}</div>'
                f'<div class="stat-label">{label}</div></div>', unsafe_allow_html=True)


def now_et_text():
    return pd.Timestamp.now(tz=TZNAME).strftime("%Y-%m-%d %H:%M ET")


def footer(text):
    st.markdown(f"""
<div style="text-align:center;margin-top:3rem;padding-top:1rem;border-top:1px solid #1a2a3a">
    <span style="font-family:Space Mono,monospace;font-size:0.6rem;letter-spacing:0.4em;color:#2a4060">
        {text}
    </span>
</div>
""", unsafe_allow_html=True)


def data_check_panel():
    with st.expander("Check the data against Barchart"):
        st.markdown("Compare these bars with the last closed bars on your Barchart H4 chart. "
                    "The Open/High/Low/Close should match closely (Barchart's 8:00 bar may include a few pre-market prints).")
        sym = st.text_input("Symbol", "RY.TO", key="dc_symbol")
        if st.button("Show last H4 bars", key="dc_button"):
            try:
                table, t1h, t30 = data_check(sym.strip().upper())
                if table is None:
                    st.warning("No data returned for that symbol.")
                else:
                    st.dataframe(table, hide_index=True, **STRETCH)
                st.caption(f"Yahoo hourly candle starts on the last day: {', '.join(t1h) or 'none'}")
                st.caption(f"Yahoo 30-minute candle starts on the last day: {', '.join(t30) or 'none'}")
            except Exception as e:
                st.warning(f"Could not load data: {e}")

# ═══════════════════════════════════════════════════════════════════════════════
#  ACE-H4-NS — Narrow State: Clearing Elephant Bar scanner (H4)
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(page_title="ACE H4 Narrow Scanner", page_icon="♠", layout="wide", initial_sidebar_state="collapsed")
inject_css()
page_header()

st.markdown("""
<div class="rule-box" style="text-align:center;">
    <span class="rule-highlight">TSX - NARROW STATE SCANNER - H4 TIMEFRAME</span><br>
    AM bar = 9:30–12:00 ET · PM bar = 12:00–4:00 ET · run at 12:30 PM ET for the AM bar
</div>
""", unsafe_allow_html=True)

with st.expander("Rules this scanner applies (from the course notes)"):
    st.markdown(f"""
1. **Narrow State** — MA20 and MA200 within **{NARROW_GAP_PCT}%** of each other now, and on at least **{NARROW_MIN_BARS} of the previous 10 bars**.
2. **Clearing Elephant Bar** — the closed trigger bar closes beyond the high (low) of the last **{CLEAR_BARS}** bars, body at least **{EB_MIN_RATIO}x** the average body of the last 20 bars, solid (body ≥ {int(EB_MIN_BODY_FRAC*100)}% of range).
3. **Still in control** — closes in the top (bottom) third of its range (the 2/3 rule).
4. **Prime location** — a flat 200sma (moved ≤ {FLAT200_PCT}% over 20 bars) plus the bar clearing 5+ bars = 4-lot candidate.
5. **Entry / stop** — confirmation entry 1 cent beyond the bar; stop 1 cent beyond the other end. If that risk is over {EB_PLUS_RISK_PCT}% (an Elephant Plus), the 2/3-mark stop is shown instead.
6. Sector filter: no materials, energy, utilities, real estate, gold, mining, oil and gas.

Not checked here: the 15-minute / 60-minute alignment for lot size, and your max loss per trade. Those are still your call.
""")

data_check_panel()

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    run = st.button("▶  RUN H4 TSX SCAN", type="primary", **STRETCH)

if run:
    st.session_state["h4ns_banner"] = True
    with st.spinner(""):
        freshness_banner()
        res = run_scan(scan_ns, "narrow state")
        res.sort(key=lambda x: (-x["score"], -x["eb_ratio"]))
        st.session_state["h4ns_results"] = res
        st.session_state["h4ns_time"] = now_et_text()


def render_ns_card(r):
    bull = r["direction"] == "BULL"
    card = "holy-grail-card" if r["prime"] else ("bull-card" if bull else "bear-card")
    name_cls = "gold-name" if r["prime"] else ("bull-name" if bull else "bear-name")
    col = "metric-green" if bull else "metric-red"
    emoji = "🐘" if bull else "🐻"
    prime = '<span class="mini-badge" style="background:#FFD700;color:#000">PRIME · 4 LOTS</span>' if r["prime"] else ""
    flat = f'{"Flat" if r["flat200"] else "Sloped"} ({r["slope200"]:+.1f}%)'
    side = "Entry (buy stop)" if bull else "Entry (short)"
    st.markdown(f"""<div class="{card}">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.8rem">
<span class="coin-name {name_cls}">{emoji} {r['symbol']}</span>
<div style="display:flex;align-items:center;gap:0.5rem"><span class="h1-badge">H4</span>{prime}<span class="ma-badge">MA∆ {r['gap']}%</span>{score_badge(r['score'], 10, 8, 6)}</div>
</div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.8rem;margin-bottom:0.8rem">
<div><div class="metric-label">Last close</div><div class="metric-value {col}">${r['close']:,.2f}</div></div>
<div><div class="metric-label">{side}</div><div class="metric-value">${r['entry']:,.2f}</div></div>
<div><div class="metric-label">Stop ({r['stop_kind']})</div><div class="metric-value metric-red">${r['stop_use']:,.2f}</div></div>
<div><div class="metric-label">Risk to event stop</div><div class="metric-value">{r['risk_pct']}%</div></div>
</div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.8rem;margin-bottom:0.8rem">
<div><div class="metric-label">EB size (x avg body)</div><div class="metric-value metric-gold">{r['eb_ratio']}x</div></div>
<div><div class="metric-label">Close position</div><div class="metric-value">{r['close_pos']}%</div></div>
<div><div class="metric-label">Bars cleared</div><div class="metric-value">{r['cleared']}</div></div>
<div><div class="metric-label">200sma</div><div class="metric-value">{flat}</div></div>
</div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.8rem">
<div><div class="metric-label">MA20 (H4)</div><div class="metric-value">${r['ma20']}</div></div>
<div><div class="metric-label">MA200 (H4)</div><div class="metric-value">${r['ma200']}</div></div>
<div><div class="metric-label">Bar volume</div><div class="metric-value">{r['volume']:,}</div></div>
</div>
<div class="metric-label" style="margin-top:0.8rem">Trigger bar: {r['bar']}</div>
</div>""", unsafe_allow_html=True)


def display_ns(results):
    bulls = [r for r in results if r["direction"] == "BULL"]
    bears = [r for r in results if r["direction"] == "BEAR"]
    prime = [r for r in results if r["prime"]]
    c1, c2, c3, c4 = st.columns(4)
    with c1: stat_box(len(prime), "🏆 Prime location", "metric-gold")
    with c2: stat_box(len(bulls), "🐘 Bull elephants", "metric-green")
    with c3: stat_box(len(bears), "🐻 Bear elephants", "metric-red")
    with c4: stat_box(len(results), "Total setups")
    st.markdown("<br>", unsafe_allow_html=True)

    if bulls:
        st.markdown('<div class="bull-header">🐘 BULL ELEPHANTS — LONG SETUPS</div>', unsafe_allow_html=True)
        for r in bulls:
            render_ns_card(r)
    else:
        st.markdown('<div style="color:#1a3a1a;font-family:Space Mono,monospace;font-size:0.75rem;text-align:center;padding:1rem;border:1px dashed #1a3a1a;border-radius:8px;margin-bottom:1rem">🐘 No bull elephant setups on this bar</div>', unsafe_allow_html=True)
    if bears:
        st.markdown('<div class="bear-header">🐻 BEAR ELEPHANTS — SHORT SETUPS (Questrade Margin)</div>', unsafe_allow_html=True)
        for r in bears:
            render_ns_card(r)
    else:
        st.markdown('<div style="color:#3a1a1a;font-family:Space Mono,monospace;font-size:0.75rem;text-align:center;padding:1rem;border:1px dashed #3a1a1a;border-radius:8px">🐻 No bear elephant setups on this bar</div>', unsafe_allow_html=True)
    if not results:
        st.markdown("""<div class="no-results">NO H4 NARROW-STATE SETUPS ON THIS BAR<br><br>
Either the MAs are not tight on any TSX stock<br>OR no clearing elephant bar fired from a narrow state<br><br>Patience is the strategy</div>""", unsafe_allow_html=True)


if "h4ns_results" in st.session_state:
    st.markdown(f'<div class="timestamp">Last scan: {st.session_state["h4ns_time"]}</div>', unsafe_allow_html=True)
    display_ns(st.session_state["h4ns_results"])
else:
    st.markdown("""<div class="no-results">CLICK RUN SCAN TO START<br><br>
Scans 640+ TSX stocks on the H4 chart (two bars a day)<br>
Narrow State: MA20 ≈ MA200 within 3%<br>
Clearing Elephant Bar: body 2x the average, clears the last 5 bars<br><br>
Best run at 12:30 PM ET, after the 9:30–12:00 bar closes</div>""", unsafe_allow_html=True)

footer("♠ ACE · H4 NARROW STATE · CLEARING ELEPHANT BAR · TSX · NOT FINANCIAL ADVICE")
