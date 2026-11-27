# -*- coding: utf-8 -*-
"""
VERSI A — Prototipe Demo Sempro (Streamlit + Plotly Candlestick + Bar-by-Bar Replay + XAI)
Model: SKRIPSI-V31-67F (REF-31 Pure LightGBM 1-Stage 3-Class Softmax, 67 Fitur Kausal)
"""
import os
import sys
import time
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
if DEMO_DIR not in sys.path:
    sys.path.insert(0, DEMO_DIR)

import sempro_core as sc

st.set_page_config(
    page_title="Demo Sempro SKRIPSI — REF-31 (67F)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.block-container { padding-top: 1.3rem; padding-bottom: 2rem; }
.sig-card { padding: 0.9rem 1.15rem; border-radius: 12px; border: 1px solid rgba(148,163,184,0.25); background: rgba(15,23,42,0.55); }
.edge-card { padding: 0.9rem 1.15rem; border-radius: 12px; border: 1px solid rgba(56,189,248,0.28); background: rgba(15,23,42,0.75); margin-top: 0.6rem; }
</style>
""", unsafe_allow_html=True)

st.title("📊 Prototipe Inferensi AI Skripsi — LightGBM 3-Class `REF-31` (`67` Fitur Kausal)")
st.caption(
    "Program Studi S1 Informatika · UPN \"Veteran\" Yogyakarta · "
    "Versi A (Streamlit + Plotly) — Inferensi Kausal, Animasi Validasi Bar-by-Bar, TreeSHAP XAI, & Metrik Bab III–IV."
)


def build_candlestick_fig(res, reveal_steps=0):
    """Membangun grafik Plotly Candlestick dengan konteks kausal terkunci + N bar validasi ke depan."""
    dec = res["decision"]
    fwd = res["forward_validation"]
    sig = dec["signal"]
    sig_color = {"BUY": "#10b981", "SELL": "#ef4444", "STANDBY": "#f59e0b"}.get(sig, "#64748b")

    ctx_df = pd.DataFrame(res["context_candles"])
    fut_all = pd.DataFrame(res["future_candles"]) if res.get("future_candles") else pd.DataFrame()
    fut_vis = fut_all.iloc[:reveal_steps] if (reveal_steps > 0 and len(fut_all)) else pd.DataFrame()
    plot_df = pd.concat([ctx_df, fut_vis], ignore_index=True) if len(fut_vis) else ctx_df

    n_bars = len(plot_df)
    sig_idx = len(ctx_df) - 1
    x_idx = list(range(n_bars))
    time_labels = pd.to_datetime(plot_df["time"]).dt.strftime("%d %b %H:%M").tolist()
    step_tick = max(1, n_bars // 7)
    tickvals = list(range(0, n_bars, step_tick))
    if sig_idx not in tickvals:
        tickvals = sorted(set(tickvals + [sig_idx]))
    ticktext = [time_labels[i] for i in tickvals]

    # Kunci rentang sumbu-Y agar chart tidak melonjak-lonjak saat animasi berjalan
    y_vals = [float(plot_df["low"].min()), float(plot_df["high"].max()), float(res["close_price"])]
    if sig in ("BUY", "SELL"):
        y_vals.extend([float(dec["sl_price"]), float(dec["tp_price"])])
    if len(fut_all):
        y_vals.extend([float(fut_all["low"].min()), float(fut_all["high"].max())])
    y_min, y_max = min(y_vals), max(y_vals)
    y_pad = max((y_max - y_min) * 0.08, 3.0)

    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=x_idx,
        open=plot_df["open"],
        high=plot_df["high"],
        low=plot_df["low"],
        close=plot_df["close"],
        text=plot_df["time"],
        name="XAUUSD M15",
        increasing_line_color="#10b981",
        decreasing_line_color="#ef4444",
    ))

    # Garis vertikal titik keputusan model (Causal Cutoff t)
    fig.add_vline(x=sig_idx, line_width=2, line_dash="dot", line_color="#38bdf8")
    fig.add_annotation(
        x=sig_idx, y=res["close_price"],
        text=f" {sig} @ ${res['close_price']:.2f}",
        showarrow=True, arrowhead=2, font=dict(color="#ffffff", size=12),
        bgcolor=sig_color, borderpad=4,
    )

    if sig in ("BUY", "SELL"):
        fig.add_hline(y=res["close_price"], line_dash="solid", line_color="#94a3b8", annotation_text="Entry")
        fig.add_hline(y=dec["sl_price"], line_dash="dash", line_color="#ef4444", annotation_text=f"B1 SL ${dec['sl_price']:.2f}")
        fig.add_hline(y=dec["tp_price"], line_dash="dash", line_color="#10b981", annotation_text=f"Dyn TP ${dec['tp_price']:.2f}")

    if len(fut_vis):
        fig.add_vrect(
            x0=sig_idx, x1=n_bars - 1,
            fillcolor="rgba(56, 189, 248, 0.08)", layer="below", line_width=0,
            annotation_text=f"Replay Masa Depan: +{len(fut_vis)}/{len(fut_all)} Bar",
            annotation_position="top left",
        )
        ex_off = fwd.get("exit_bar_offset")
        if ex_off and reveal_steps >= int(ex_off) and fwd.get("exit_time") and fwd.get("exit_price"):
            ex_col = "#10b981" if fwd["status"] == "TP_HIT" else "#ef4444"
            fig.add_trace(go.Scatter(
                x=[sig_idx + int(ex_off)], y=[fwd["exit_price"]],
                mode="markers+text", text=[f"{fwd['status']} (+{ex_off} bar)"], textposition="top center",
                marker=dict(size=14, color=ex_col, symbol="diamond"), name=fwd["status"],
            ))

    fig.update_layout(
        height=460,
        margin=dict(l=10, r=10, t=25, b=10),
        xaxis=dict(tickmode="array", tickvals=tickvals, ticktext=ticktext, rangeslider=dict(visible=False)),
        yaxis=dict(range=[y_min - y_pad, y_max + y_pad]),
        template="plotly_dark",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def get_step_status_banner(fwd, reveal_steps):
    if not fwd["has_future"]:
        return ("info", "📡 **Mode Real-Time:** Bar masa depan belum terbentuk di pasar — keluaran di atas adalah proyeksi probabilitas kondisi saat ini.")
    if reveal_steps == 0:
        return ("info", "🔒 **Jendela Validasi Terkunci (Bar +0):** Model memutuskan sinyal **tanpa melihat lilin masa depan**. Klik **`▶️ Putar Animasi ke TP/SL`** atau geser slider di bawah untuk melihat pergerakan harga.")
    ex_off = fwd.get("exit_bar_offset")
    if ex_off and reveal_steps >= int(ex_off):
        if fwd["status"] == "TP_HIT":
            return ("success", f"✅ **TP TERCAPAI pada bar +{ex_off}** (`{fwd['exit_time']}` @ `${fwd['exit_price']:.2f}`) -> Net **`+${fwd['pnl_usd']:.2f}`** (`0.01` lot)")
        if fwd["status"] == "SL_HIT":
            return ("error", f"🛑 **SL TERSENTUH pada bar +{ex_off}** (`{fwd['exit_time']}` @ `${fwd['exit_price']:.2f}`) -> Net **`-${abs(fwd['pnl_usd']):.2f}`** (`0.01` lot)")
    if fwd["status"] == "STANDBY_NO_TRADE":
        return ("warning", f"🛡️ **STANDBY (Tanpa Transaksi):** Hingga bar **`+{reveal_steps}`**, sistem tetap menahan diri karena tidak memenuhi syarat Edge >= 5%.")
    return ("info", f"⏳ **Simulasi Berjalan (Bar +{reveal_steps}/{fwd['bars_available']}):** Harga belum menyentuh garis TP maupun SL (maks horizon 48 bar).")


# =============================================================================
# SIDEBAR: DATA INPUT & KONFIGURASI ZERO-LEAKAGE
# =============================================================================
with st.sidebar:
    st.header("1. Sumber Data Uji")
    data_mode = st.radio(
        "Pilih sumber data:",
        [
            "Paket Sampel CSV Kanonikal (Offline)",
            "Upload File CSV Sendiri",
            "Live Snapshot MetaTrader 5 (Real-Time)",
        ],
    )

    st.header("2. Model & Anti-Leakage")
    model_choice = st.radio(
        "Pilih bobot model:",
        [
            "Canonical 5K OOS (Train <= 03 Sep 2026)",
            "Production V31 (Train s.d. 26 Nov 2026)",
        ],
        help="Canonical OOS dipakai untuk 4 sampel Sep–Nov 2026 (100% bebas data leakage). Production V31 dipakai untuk Live Snapshot MT5 terbaru.",
    )
    use_prod = model_choice.startswith("Production")

    df_raw = None
    dataset_key = ""

    if data_mode.startswith("Paket Sampel"):
        packets = sc.list_sample_packets()
        if not packets:
            st.error("Belum ada paket sampel CSV di demo_sempro/sample_packets/.")
            st.stop()
        labels = [f"[{p['badge']}] {p['title']}" for p in packets]
        pick_idx = st.selectbox("Pilih kasus uji:", range(len(packets)), format_func=lambda i: labels[i])
        selected_meta = packets[pick_idx]
        dataset_key = f"sample::{selected_meta['filename']}"
        st.info(selected_meta["desc"])
        df_raw = sc.parse_csv_packet(selected_meta["path"])
        with open(selected_meta["path"], "rb") as f_dl:
            st.download_button(
                "⬇️ Unduh File CSV Ini",
                data=f_dl.read(),
                file_name=selected_meta["filename"],
                mime="text/csv",
                use_container_width=True,
            )

    elif data_mode.startswith("Upload"):
        up = st.file_uploader("Unggah CSV OHLCV M15 (XAUUSD + opsional DXY)", type=["csv"])
        if up is None:
            st.warning("Silakan unggah file CSV (minimal 150 baris kolom time, open, high, low, close).")
            st.stop()
        dataset_key = f"upload::{up.name}::{up.size}"
        df_raw = sc.parse_csv_packet(up.getvalue())

    else:
        if "mt5_live_df" not in st.session_state or st.button("🔄 Ambil Ulang Data MT5 Sekarang", use_container_width=True):
            try:
                with st.spinner("Mengambil 1.200 bar M15 XAUUSD + DXY tertutup dari MetaTrader 5..."):
                    st.session_state["mt5_live_df"] = sc.fetch_mt5_realtime_packet(n_bars=1200)
            except Exception as exc:
                st.error(f"MT5 tidak tersedia / offline: {exc}")
                st.info("Gunakan 'Paket Sampel CSV Kanonikal' untuk demo deterministik bebas kendala koneksi.")
                st.stop()
        df_raw = st.session_state["mt5_live_df"]
        dataset_key = f"mt5::{df_raw['time'].iloc[-1]}"

    default_t = sc.resolve_default_target_idx(df_raw)

    # Reset state cleanly when user switches dataset/sample
    if st.session_state.get("active_dataset_key") != dataset_key:
        st.session_state["active_dataset_key"] = dataset_key
        st.session_state["cutoff_t"] = int(default_t)
        st.session_state["anim_step_val"] = 0

    st.header("3. Titik Evaluasi Sinyal (Cutoff t)")
    st.caption(
        f"Default kasus uji ini berada pada **bar ke-{default_t}** (`{df_raw['time'].iloc[default_t]}`). "
        "Menggeser `t` akan memindahkan titik waktu prediksi model ke lilin lain (bukan menjalankan animasi TP/SL)."
    )
    if st.button("🎯 Reset ke Titik Kasus Sampel", use_container_width=True):
        st.session_state["cutoff_t"] = int(default_t)
        st.session_state["anim_step_val"] = 0

    min_t = min(120, len(df_raw) - 1)
    max_t = len(df_raw) - 1
    target_idx = st.slider(
        "Indeks Bar Evaluasi (Causal Cutoff t):",
        min_value=min_t,
        max_value=max_t,
        key="cutoff_t",
        help="Model hanya membaca baris 0..t. Untuk animasi jalan ke depan menuju TP/SL, gunakan kontrol Putar Animasi di atas chart.",
    )

# =============================================================================
# RUN STRICT CAUSAL INFERENCE
# =============================================================================
with st.spinner("Mengekstrak 67 fitur kausal & menjalankan inferensi LightGBM 3-Class..."):
    res = sc.run_causal_inference(df_raw, target_idx=target_idx, use_production_model=use_prod)

dec = res["decision"]
fwd = res["forward_validation"]
sig = dec["signal"]
sig_color = {"BUY": "#10b981", "SELL": "#ef4444", "STANDBY": "#f59e0b"}.get(sig, "#64748b")

st.markdown(
    f"<div class='sig-card' style='border-left: 6px solid {sig_color};'>"
    f"<b>Model Aktif:</b> {res['model_label']} &nbsp;|&nbsp; "
    f"<b>Waktu Lilin Keputusan:</b> <code>{res['signal_time']}</code> (Bar #{res['target_idx']}) &nbsp;|&nbsp; "
    f"<b>Data Kausal Terbaca:</b> {res['causal_bars_used']} bar (Zero Lookahead)"
    f"</div>",
    unsafe_allow_html=True,
)
st.write("")

# =============================================================================
# ROW 1: 4 METRIC CARDS
# =============================================================================
c1, c2, c3, c4 = st.columns(4)
c1.metric("Keputusan DSS AI", sig, f"Edge |Buy-Sell| = {dec['edge_pct']:.1f}%")
c2.metric("Probabilitas Buy / Sell / Noise", f"{dec['buy_pct']:.1f}% / {dec['sell_pct']:.1f}%", f"Noise: {dec['noise_pct']:.1f}%")
if sig in ("BUY", "SELL"):
    c3.metric("B1 Zone-SL / Dynamic TP", f"-${dec['sl_usd']:.2f} / +${dec['tp_usd']:.2f}", f"R:R 1:{dec['rr_ratio']:.2f} @ ${res['close_price']:.2f}")
else:
    c3.metric("Manajemen Risiko (Gate)", "NO ENTRY", f"GK Ratio={dec['gk_vol_ratio']:.2f} | SL ref -${dec['sl_usd']:.2f}")

cur_step = int(st.session_state.get("anim_step_val", 0)) if fwd["has_future"] else 0
if not fwd["has_future"]:
    c4.metric("Validasi Forward (48 Bar)", "REAL-TIME BAR", "Proyeksi sinyal bar terbaru")
elif cur_step == 0:
    c4.metric("Validasi Forward (48 Bar)", "TERKUNCI (BAR +0)", "Klik Putar Animasi di chart")
elif fwd.get("exit_bar_offset") and cur_step >= int(fwd["exit_bar_offset"]):
    c4.metric(f"Hasil Aktual (Bar +{fwd['exit_bar_offset']})", fwd["status"], f"Net: ${fwd['pnl_usd']:+.2f} (0.01 lot)")
else:
    c4.metric("Replay Berjalan", f"Bar +{cur_step} / {fwd['bars_available']}", "Menuju target TP/SL (H<=48)")

# =============================================================================
# ROW 2: PLOTLY CANDLESTICK + ANIMASI REPLAY + EDGE CARD + XAI
# =============================================================================
col_chart, col_xai = st.columns([3, 2])

with col_chart:
    st.subheader("Grafik Candlestick M15 XAUUSD & Simulasi Validasi 48 Bar")

    def _on_anim_slider_change():
        st.session_state["anim_step_val"] = int(st.session_state.get("anim_slider_ui", 0))

    play_clicked = False
    if fwd["has_future"]:
        max_fut = int(fwd["bars_available"])
        b_col1, b_col2, b_col3 = st.columns([1.4, 1.0, 2.2])
        with b_col1:
            play_clicked = st.button("▶️ Putar Animasi ke TP/SL", use_container_width=True, type="primary")
        with b_col2:
            if st.button("⏹️ Reset Bar +0", use_container_width=True):
                st.session_state["anim_step_val"] = 0
                st.rerun()
        with b_col3:
            st.slider(
                "Geser Langkah Masa Depan (Bar ke-):",
                min_value=0,
                max_value=max_fut,
                value=min(int(st.session_state.get("anim_step_val", 0)), max_fut),
                key="anim_slider_ui",
                on_change=_on_anim_slider_change,
                label_visibility="collapsed",
            )
        cur_step = int(st.session_state.get("anim_step_val", 0))
    else:
        st.info("📡 **Snapshot Real-Time MT5:** Menampilkan `90` lilin M15 tertutup terakhir beserta proyeksi Entry, `B1 SL`, dan `Dyn TP`. Belum ada lilin masa depan.")

    status_box = st.empty()
    chart_box = st.empty()

    if play_clicked and fwd["has_future"]:
        stop_at = int(fwd["exit_bar_offset"]) if fwd.get("exit_bar_offset") else int(fwd["bars_available"])
        for s_i in range(1, stop_at + 1):
            st.session_state["anim_step_val"] = s_i
            lvl, msg = get_step_status_banner(fwd, s_i)
            getattr(status_box, lvl)(msg)
            chart_box.plotly_chart(build_candlestick_fig(res, reveal_steps=s_i), use_container_width=True, key=f"anim_plot_{s_i}")
            time.sleep(0.16)
        st.rerun()
    else:
        lvl, msg = get_step_status_banner(fwd, cur_step)
        getattr(status_box, lvl)(msg)
        chart_box.plotly_chart(build_candlestick_fig(res, reveal_steps=cur_step), use_container_width=True, key="static_plot")

    # Card khusus penjelasan Edge >= 5% (Selective Prediction) tepat di dekat chart
    edge_ok = dec["edge_pct"] >= 5.0
    p_dir_ok = (dec["buy_pct"] >= 36.0) if dec["buy_pct"] >= dec["sell_pct"] else (dec["sell_pct"] >= 35.0)
    gate_badge = "✅ LOLOS GERBANG SELEKSI" if (edge_ok and p_dir_ok) else "🛡️ DITAHAN -> STANDBY (ABSTAIN)"
    st.markdown(
        f"<div class='edge-card'>"
        f"<b>📏 Aturan Keputusan <code>Edge >= 5%</code> (<i>Selective Prediction with Reject Option</i> — Chow, 1970)</b><br>"
        f"<span style='font-size:0.9rem;'>"
        f"• <b>Rumus Edge:</b> <code>Edge = |P(Buy) - P(Sell)|</code> &nbsp;=&nbsp; "
        f"<code>|{dec['buy_pct']:.1f}% - {dec['sell_pct']:.1f}%| = <b>{dec['edge_pct']:.1f}%</b></code> "
        f"&nbsp;(Ambang minimal <code>5.0%</code>) -> <b>{gate_badge}</b><br>"
        f"• <b>Syarat BUY:</b> <code>P(Buy) - P(Sell) &ge; 5%</code> <b>dan</b> <code>P(Buy) &ge; 36%</code> &nbsp;|&nbsp; "
        f"<b>Syarat SELL:</b> <code>P(Sell) - P(Buy) &ge; 5%</code> <b>dan</b> <code>P(Sell) &ge; 35%</code><br>"
        f"• Jika selisih &lt; 5% (kubu naik &amp; turun berimbang/ragu), model otomatis memilih <b>STANDBY</b> untuk melindungi modal dari pasar <i>chop</i>."
        f"</span></div>",
        unsafe_allow_html=True,
    )

with col_xai:
    st.subheader("Transparansi AI: Probabilitas & Top-10 Kontribusi Fitur")
    fig_p = go.Figure(go.Bar(
        x=[dec["buy_pct"], dec["sell_pct"], dec["noise_pct"]],
        y=["BUY (Kelas 1)", "SELL (Kelas 2)", "NOISE (Kelas 0)"],
        orientation="h",
        marker_color=["#10b981", "#ef4444", "#64748b"],
        text=[f"{dec['buy_pct']:.1f}%", f"{dec['sell_pct']:.1f}%", f"{dec['noise_pct']:.1f}%"],
        textposition="auto",
    ))
    fig_p.update_layout(height=155, margin=dict(l=5, r=15, t=10, b=10), template="plotly_dark", xaxis=dict(range=[0, 100]))
    st.plotly_chart(fig_p, use_container_width=True)

    tf_list = res["top_features"]
    if tf_list:
        tf_df = pd.DataFrame(tf_list).iloc[::-1]
        colors = ["#10b981" if v >= 0 else "#ef4444" for v in tf_df["contribution"]]
        fig_x = go.Figure(go.Bar(
            x=tf_df["contribution"],
            y=[f"{r['feature']} ({r['domain']})" for _, r in tf_df.iterrows()],
            orientation="h",
            marker_color=colors,
            text=[f"{v:+.3f}" for v in tf_df["contribution"]],
            textposition="outside",
        ))
        fig_x.update_layout(
            title=f"TreeSHAP Lokal pada Bar Ini -> {tf_list[0]['target_class']}",
            height=305,
            margin=dict(l=5, r=35, t=32, b=10),
            template="plotly_dark",
        )
        st.plotly_chart(fig_x, use_container_width=True)
        st.caption(
            "💡 **Cara Baca TreeSHAP Lokal:** Ini bukan bobot global tetap, melainkan dorongan fitur **khusus pada bar `t` ini** "
            "(**Hijau `+`** = menaikkan peluang kelas target; **Merah `-`** = menahan peluang kelas target)."
        )
    else:
        st.info("TreeSHAP detail tersedia penuh pada mode model Canonical 5K OOS (LightGBM Booster).")

# =============================================================================
# ROW 3: DETAIL FITUR & METODOLOGI LENGKAP BAB III–IV SKRIPSI (REF-31)
# =============================================================================
tab_xai, tab_bab4, tab_meth = st.tabs([
    "🔬 Nilai Aktual Top-10 Fitur Kausal",
    "📑 Rekap Hasil Uji Bab IV (Canonical 5K OOS)",
    "📘 Metodologi Dataset, Ground Truth, Tuning & Dummy (Prior)",
])

with tab_xai:
    if res["top_features"]:
        show_df = pd.DataFrame(res["top_features"])[
            ["rank", "feature", "domain", "value", "contribution", "description"]
        ].rename(columns={
            "rank": "#", "feature": "Nama Fitur", "domain": "Pilar Domain",
            "value": "Nilai Saat Bar Tutup", "contribution": "Kontribusi Log-Odds", "description": "Penjelasan Kausal",
        })
        st.dataframe(show_df, use_container_width=True, hide_index=True)
    st.code(dec["reason"], language="text")

with tab_bab4:
    m = sc.CANONICAL_BAB4_METRICS
    p = m["partition"]
    w = m["wfa_20k"]
    st.markdown(
        f"- **Partisi Dataset Kanonikal (`56.670` Bar Total):** Train `{p['train_bars']:,}` ({p['train_pct']}%) · "
        f"Purge `{p['purge_bars']}` ({p['purge_pct']}%) · **Canonical 5K OOS `{p['oos_bars']:,}` ({p['oos_pct']}%, `{p['oos_range']}`)** · Forward Buffer `{p['buffer_bars']}`.\n"
        f"- **Validasi Sekunder Multirezim (`20K WFA`, `Fold 4 = Canonical 5K`, Eksekusi `Sim C open[t+1]`):** `{w['folds_pos']}` · `{w['months_green']}` · `{w['trades']:,}` trade · WR `{w['wr']}%` · PnL **`+${w['pnl']:,.2f}`** · **Controlled Permutation Test (`N=5.000`): unggul `{w['perm_beat_pct']:.1f}%` (`p = {w['perm_p_value']:.4f}`)**."
    )
    col_b1, col_b2 = st.columns(2)
    with col_b1:
        st.markdown("**Tabel 4.2 — Benchmark 5 Algoritma (`Canonical 5K OOS`)**")
        st.dataframe(pd.DataFrame(m["benchmark_5k"]), use_container_width=True, hide_index=True)
        st.caption(
            "**Penjelasan `Dummy (Prior)`:** Baseline naif (*zero-intelligence*) yang sama sekali tidak membaca 67 fitur, "
            "hanya menebak konstan mengikuti proporsi kelas mayoritas latih (`Acc 32,28%`, `Macro F1 16,27%`, `OvR-AUC 0,5000`). "
            "Dipakai untuk membuktikan `LightGBM Tuned REF-31` (`OvR 0,5489`, `F1 37,19%`) benar-benar belajar pola prediktif nyata."
        )
    with col_b2:
        st.markdown("**Tabel 4.3 — Uji Ablasi LODO (`67` Fitur vs Buang Domain)**")
        st.dataframe(pd.DataFrame(m["lodo_ablation"]), use_container_width=True, hide_index=True)

with tab_meth:
    st.markdown("### 1. Standar Partisi Dataset Kronologis (`56.670` Bar Total — Tunggal & Konsisten)")
    st.markdown("""
Berbeda dari data non-waktu yang memakai split acak `80:20`, data deret waktu (*time-series*) wajib memakai **pemisahan kronologis berurutan (*chronological split*)** agar masa depan tidak bocor ke data latih:
- **Total Snapshot Kanonikal:** **TEPAT `56.670` bar M15** (`2024-07-01 00:00:00` s.d. `2026-11-23 00:00:00` waktu server MT5):
  1. **Data Latih (`Training Set`):** **`51.526` bar (`90,92%`)** — indeks `0 .. 51.525` (`2024-07-01 00:00` s.d. `2026-09-03 22:30`).
  2. **Jeda Isolasi (`Purging Buffer`):** **`96` bar (`0,17%`)** — indeks `51.526 .. 51.621` (`2026-09-03 22:45` s.d. `2026-09-06 23:30`) sebagai penyangga $2 \\times H = 96$ bar agar label data latih terakhir tidak tumpang tindih dengan awal data uji.
  3. **Data Uji Kanonikal (`Canonical 5K OOS`):** **TEPAT `5.000` bar (`8,82%`)** — indeks `51.622 .. 56.621` (`2026-09-06 23:45:00` s.d. `2026-11-20 11:00:00`). Benchmark utama Tabel 4.2 & Ablasi LODO seluruhnya menguji tepat `5.000` bar ini.
  4. **Forward Horizon Buffer:** **`48` bar (`0,08%`)** — indeks `56.622 .. 56.669` (`2026-11-20 11:15` s.d. `2026-11-23 00:00`), dipakai semata-mata untuk menghitung *ground truth* bar terakhir `5K OOS`.
- **Validasi Sekunder (`20K WFA 4-Fold`):** Evaluasi 4 lipatan berurutan (`Jan–Nov 2026`, `4 × 5.000` bar, di mana Fold 4 berimpit dengan `Canonical 5K OOS`) pada eksekusi kausal `Sim C (open[t+1] + spread aktual + $0,20 slippage)` mencatat **`10/11` bulan hijau** dan **`+$1.663,93`** (`p = 0,0202` pada *Controlled Direction-Permutation Test*).
""")

    st.markdown("### 2. Pengertian `Label Ground-Truth` & Aturan *Path-Dependent Triple-Barrier* (`H = 48`)")
    st.info(
        "**Apa itu `label ground-truth`?** Secara sederhana, *ground truth* adalah **jawaban kunci / fakta historis sebenarnya** yang terjadi di pasar setelah sebuah lilin ditutup, "
        "bukan hasil tebakan model AI. Dalam skripsi ini, *ground truth* ditentukan secara ketat (*path-dependent*) dalam jendela **`48` bar ke depan (`12` jam)**:\n"
        "- **Kelas 1 (`BUY`):** Harga menyentuh batas atas **`+TP`** (`1.5× SL`) **lebih dulu sebelum menyentuh `-SL`**.\n"
        "- **Kelas 2 (`SELL`):** Harga menyentuh batas bawah **`-TP`** **lebih dulu sebelum menyentuh `+SL`**.\n"
        "- **Kelas 0 (`NOISE`):** Tidak ada arah yang menyentuh TP duluan sebelum SL (misalnya terkena SL duluan lalu bolak-balik).\n"
        "- **Konsekuensi Ketat:** Jika pada pasar nyata harga menyentuh **`SL` lebih dulu**, maka prediksi **otomatis dinilai GAGAL/SALAH**, meskipun setelah menyentuh SL harganya tiba-tiba berbalik menuju TP."
    )

    st.markdown("### 3. Transparansi Hyperparameter `LightGBM Baseline` vs `LightGBM Tuned REF-31`")
    st.dataframe(pd.DataFrame(sc.CANONICAL_BAB4_METRICS["hyperparams_table"]), use_container_width=True, hide_index=True)
