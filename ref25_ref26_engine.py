# -*- coding: utf-8 -*-
"""
Shared Canonical Feature & Dual-Engine Inference Module for:
  - [REF-25] SKRIPSI-V25: Pure LightGBM ZoneLGBM_DynRR (Base Akademis Resmi - 100% Lingkup Judul)
  - [REF-26] PRO-V26: Heterogeneous 3-Family Ensemble (LightGBM + XGBoost + PyTorch MLP) Zone_DynRR

Zero Leakage Guarantees:
  - Semua H1/H4/DXY diselaraskan secara kausal (backward merge_asof).
  - Fitur struktur/swing/POV hanya membaca bar <= t (dalam live bot dipanggil pada bar tertutup iloc[-2]).
  - Tidak ada ketergantungan ke folder scratch/.
"""
import os
import numpy as np
import pandas as pd
import real_macro_pipeline as rmp

try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except ImportError:
    torch = None
    nn = None
    HAS_TORCH = False

JUNK_DROP_FEATURES = {
    "Session_Asia", "ATR_14", "Macro_Post_Event_Decay",
    "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth",
    "Overextension_EMA9", "BB_Pos"
}

POV_EXTRA_COLS = [
    "Entry_Dist_Floor_ATR", "Entry_Dist_Ceil_ATR",
    "Buy_SL_Depth_Floor", "Sell_SL_Depth_Ceil",
    "Buy_TP_Headroom", "Sell_TP_Headroom",
    "Post_Sweep_Bull_Conf", "Post_Sweep_Bear_Conf",
    "Clean_Pullback_Bull", "Clean_Pullback_Bear",
    "HTF_H4_H1_Concordance", "Channel_MidAir_Trap",
]


def _add_causal_pov_features(df, sl_ref=6.50, tp_ref=8.50):
    out = df.copy()
    c = out["close"].values.astype(float)
    o = out["open"].values.astype(float)
    h = out["high"].values.astype(float)
    l = out["low"].values.astype(float)
    if "ATR_14_Abs" in out.columns:
        atr = np.maximum(out["ATR_14_Abs"].values.astype(float), 0.20)
    else:
        atr = np.maximum((out["high"] - out["low"]).rolling(14, min_periods=1).mean().values.astype(float), 0.20)

    s_l = pd.Series(l)
    s_h = pd.Series(h)
    sw_lo24 = s_l.shift(1).rolling(24, min_periods=3).min().fillna(s_l).values
    sw_hi24 = s_h.shift(1).rolling(24, min_periods=3).max().fillna(s_h).values
    sw_lo48 = s_l.shift(1).rolling(48, min_periods=5).min().fillna(pd.Series(sw_lo24)).values
    sw_hi48 = s_h.shift(1).rolling(48, min_periods=5).max().fillna(pd.Series(sw_hi24)).values

    dist_proj_l = out["Dist_Projected_Lower"].values.astype(float) if "Dist_Projected_Lower" in out.columns else (c - sw_lo24) / atr
    dist_proj_u = out["Dist_Projected_Upper"].values.astype(float) if "Dist_Projected_Upper" in out.columns else (sw_hi24 - c) / atr
    proj_l = c - dist_proj_l * atr
    proj_u = c + dist_proj_u * atr

    near_floor = np.where((proj_l < c) & (proj_l > sw_lo48), 0.5 * (proj_l + sw_lo24), sw_lo24)
    near_ceil  = np.where((proj_u > c) & (proj_u < sw_hi48), 0.5 * (proj_u + sw_hi24), sw_hi24)

    out["Entry_Dist_Floor_ATR"] = np.clip((c - near_floor) / atr, -3.0, 6.0)
    out["Entry_Dist_Ceil_ATR"]  = np.clip((near_ceil - c) / atr, -3.0, 6.0)
    out["Buy_SL_Depth_Floor"]   = np.clip((sw_lo24 - (c - sl_ref)) / atr, -5.0, 5.0)
    out["Sell_SL_Depth_Ceil"]   = np.clip(((c + sl_ref) - sw_hi24) / atr, -5.0, 5.0)
    out["Buy_TP_Headroom"]      = np.clip((sw_hi48 - (c + tp_ref)) / atr, -5.0, 5.0)
    out["Sell_TP_Headroom"]     = np.clip(((c - tp_ref) - sw_lo48) / atr, -5.0, 5.0)

    swept_low_3b = pd.Series((l < sw_lo24).astype(float)).rolling(3, min_periods=1).max().values
    swept_hi_3b  = pd.Series((h > sw_hi24).astype(float)).rolling(3, min_periods=1).max().values
    lo_wick = np.maximum(0.0, np.minimum(o, c) - l) / np.maximum(h - l, 1e-6)
    up_wick = np.maximum(0.0, h - np.maximum(o, c)) / np.maximum(h - l, 1e-6)
    is_bull_c = (c > o).astype(float)
    is_bear_c = (c < o).astype(float)
    out["Post_Sweep_Bull_Conf"] = np.clip(swept_low_3b * (0.5 * is_bull_c + lo_wick) * (c >= sw_lo24 - 0.3 * atr).astype(float), 0.0, 2.0)
    out["Post_Sweep_Bear_Conf"] = np.clip(swept_hi_3b  * (0.5 * is_bear_c + up_wick) * (c <= sw_hi24 + 0.3 * atr).astype(float), 0.0, 2.0)

    h1_s = out["H1_Trend_Strength"].values.astype(float) if "H1_Trend_Strength" in out.columns else np.zeros(len(out))
    h4_b = out["Trend_H4_Bull"].values.astype(float) if "Trend_H4_Bull" in out.columns else np.zeros(len(out))
    sl_pos = out["Slanted_Position"].values.astype(float) if "Slanted_Position" in out.columns else np.full(len(out), 0.5)
    ema21_d = out["EMA_21_Dist_ATR"].values.astype(float) if "EMA_21_Dist_ATR" in out.columns else np.zeros(len(out))

    out["Clean_Pullback_Bull"] = np.clip(np.maximum(0.0, h1_s) * np.maximum(0.0, 0.55 - sl_pos) * (1.0 - np.clip(ema21_d, -1.0, 2.0) / 2.0), 0.0, 4.0)
    out["Clean_Pullback_Bear"] = np.clip(np.maximum(0.0, -h1_s) * np.maximum(0.0, sl_pos - 0.45) * (1.0 + np.clip(ema21_d, -2.0, 1.0) / 2.0), 0.0, 4.0)
    out["HTF_H4_H1_Concordance"] = np.clip(0.5 * (np.tanh(100.0 * h1_s) + np.tanh(100.0 * h4_b)), -1.0, 1.0)
    out["Channel_MidAir_Trap"] = np.clip(1.0 - 2.0 * np.abs(sl_pos - 0.5), 0.0, 1.0) * np.clip(np.minimum(out["Entry_Dist_Floor_ATR"], out["Entry_Dist_Ceil_ATR"]), 0.0, 3.0)

    for col in POV_EXTRA_COLS:
        out[col] = pd.Series(out[col]).replace([np.inf, -np.inf], np.nan).fillna(0.0).values
    return out


def extract_ref25_ref26_features(df_m15, df_h1=None, df_h4=None, df_dxy=None):
    """
    Membangun matriks fitur lengkap + Zone-SL adaptif ATR untuk REF-25 & REF-26.
    Mengembalikan: (df_feat, feature_list, zone_sl_buy_usd, zone_sl_sell_usd, atr_val_usd)
    """
    b = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy).copy()
    c = b["close"].astype(float)
    o = b["open"].astype(float)
    h = b["high"].astype(float)
    l = b["low"].astype(float)
    v = np.maximum(b["tick_volume"].astype(float), 1.0)
    idx = b.index
    atr_v = np.maximum(b["ATR_Pct"].astype(float) * c, 1e-6)

    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    b["VarRatio_4_16"] = np.clip(
        r4.rolling(64, min_periods=16).var().fillna(4e-8) /
        (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)),
        0.1, 4.0
    )

    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    b["GK_Vol_Ratio"] = np.clip(
        np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) /
        (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9),
        0.1, 6.0
    )

    h1_val = b["H1_Trend_Strength"].values.astype(float)
    h4_val = b["Trend_H4_Bull"].values.astype(float)
    same_sign = (np.sign(h1_val) == np.sign(h4_val)).astype(float)
    b["MTF_Trend_Align"] = np.clip(np.sign(h1_val) * np.sqrt(np.abs(h1_val) * np.abs(h4_val)) * 100.0 * same_sign, -6.0, 6.0)
    tp_p = (h + l + c) / 3.0
    vwap = (
        pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() /
        np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    )
    b["VWAP_Session_Z"] = np.clip((c - vwap) / atr_v, -8.0, 8.0)

    abs_chg1 = c.diff().abs().fillna(0.0)
    b["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)

    sw_lo8 = l.rolling(8, min_periods=1).min()
    sw_hi8 = h.rolling(8, min_periods=1).max()
    sw_lo20 = l.rolling(20, min_periods=1).min()
    sw_hi20 = h.rolling(20, min_periods=1).max()

    zsl_b = np.clip((c - sw_lo8) + 0.30 * atr_v, np.maximum(0.80 * atr_v, 2.5), 2.2 * atr_v)
    zsl_s = np.clip((sw_hi8 - c) + 0.30 * atr_v, np.maximum(0.80 * atr_v, 2.5), 2.2 * atr_v)

    b["Zone_SL_Pct_B"] = np.clip(zsl_b / c * 100.0, 0.01, 5.0)
    b["Zone_SL_Pct_S"] = np.clip(zsl_s / c * 100.0, 0.01, 5.0)
    b["Zone_SL_Buy_USD"] = zsl_b
    b["Zone_SL_Sell_USD"] = zsl_s
    b["Zone_Clearance_Buy"]  = np.clip((sw_hi20 - c) / np.maximum(zsl_b, 0.5), 0.0, 6.0)
    b["Zone_Clearance_Sell"] = np.clip((c - sw_lo20) / np.maximum(zsl_s, 0.5), 0.0, 6.0)

    prev5_lo = l.shift(1).rolling(6, min_periods=2).min()
    prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min()
    prev20_hi = h.shift(1).rolling(20, min_periods=5).max()

    b["Bull_Sweep_Rec6"]  = np.clip((prev5_lo - l) / atr_v, -2.0, 4.0) * (c > prev5_lo).astype(float)
    b["Bear_Sweep_Rec6"]  = np.clip((h - prev5_hi) / atr_v, -2.0, 4.0) * (c < prev5_hi).astype(float)
    b["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_v, -2.0, 4.0) * (c > prev20_lo).astype(float)
    b["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_v, -2.0, 4.0) * (c < prev20_hi).astype(float)
    b["Body_ATR_Signed"]  = np.clip((c - o) / atr_v, -4.0, 4.0)
    b["LoWick_ATR"]       = np.clip((np.minimum(o, c) - l) / atr_v, 0.0, 4.0)
    b["UpWick_ATR"]       = np.clip((h - np.maximum(o, c)) / atr_v, 0.0, 4.0)

    b = _add_causal_pov_features(b)
    b["DXY_XAU_BetaDiverg"] = (
        np.clip((b["XAU_Return_1"] + b["DXY_Return_1"]) * 100.0, -3.0, 3.0)
        if "DXY_Return_1" in b.columns else 0.0
    )

    feats = [
        col for col in list(dict.fromkeys(
            [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_DROP_FEATURES]
            + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"]
            + list(rmp.PRO_INSTITUTIONAL_8)
            + POV_EXTRA_COLS
            + [
                "ATR_Pct", "DXY_XAU_BetaDiverg", "Zone_SL_Pct_B", "Zone_SL_Pct_S",
                "Zone_Clearance_Buy", "Zone_Clearance_Sell", "Bull_Sweep_Rec6", "Bear_Sweep_Rec6",
                "Bull_Sweep_Rec20", "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR",
                "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"
            ]
        )) if col in b.columns
    ]

    for col in feats:
        b[col] = b[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

    return b, feats, zsl_b.values, zsl_s.values, atr_v.values


_TorchBase = nn.Module if HAS_TORCH else object


class TorchMLP(_TorchBase):
    def __init__(self, d_in, d_out=3):
        if not HAS_TORCH:
            raise RuntimeError("PyTorch tidak terpasang di environment ini.")
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(d_in, 48), nn.BatchNorm1d(48), nn.SiLU(), nn.Dropout(0.30),
            nn.Linear(48, 24), nn.SiLU(), nn.Dropout(0.20),
            nn.Linear(24, d_out)
        )

    def forward(self, x):
        return self.net(x)


class DualStageDynRRBundle:
    """
    Kontainer resmi produksi untuk:
      - REF-25 (SKRIPSI-V25): Pure LightGBM Stage-1 + Stage-2 DynRR
      - REF-26 (PRO-V26): Heterogeneous Ensemble (LGBM+XGB+TorchMLP Stage-1, LGBM+XGB Stage-2 DynRR)
    Kompatibel dengan pemanggilan .predict_proba(X) maupun .decide_trade(df_feats, row_idx=-2).
    """
    def __init__(
        self,
        model_id,
        ref_id,
        feature_cols,
        stage1_lgbm,
        stage2_lgbm_dict,
        rr_list=(1.0, 1.5, 2.0),
        margin_thr=0.08,
        ev_thr=0.80,
        gk_min=0.75,
        friction=0.35,
        stage1_xgb=None,
        stage1_mlp_state=None,
        stage1_mlp_scaler=None,
        stage2_xgb_dict=None,
        weights_s1=(1.0, 0.0, 0.0),
        weights_s2=(1.0, 0.0),
        metadata=None,
    ):
        self.model_id = model_id
        self.ref_id = ref_id
        self.feature_cols = list(feature_cols)
        self.n_features_in_ = len(self.feature_cols)
        self.stage1_lgbm = stage1_lgbm
        self.stage2_lgbm_dict = stage2_lgbm_dict
        self.rr_list = list(rr_list)
        self.margin_thr = float(margin_thr)
        self.ev_thr = float(ev_thr)
        self.gk_min = float(gk_min)
        self.friction = float(friction)
        self.stage1_xgb = stage1_xgb
        self.stage1_mlp_state = stage1_mlp_state
        self.stage1_mlp_scaler = stage1_mlp_scaler
        self.stage2_xgb_dict = stage2_xgb_dict or {}
        self.weights_s1 = weights_s1
        self.weights_s2 = weights_s2
        self.metadata = metadata or {}
        self._mlp_cached = None

    def _get_mlp(self):
        if self.stage1_mlp_state is None or not HAS_TORCH:
            return None
        if self._mlp_cached is None:
            net = TorchMLP(self.n_features_in_, 3)
            net.load_state_dict(self.stage1_mlp_state)
            net.eval()
            self._mlp_cached = net
        return self._mlp_cached

    def predict_proba(self, X):
        Xarr = X[self.feature_cols].values.astype(float) if isinstance(X, pd.DataFrame) else np.asarray(X, dtype=float)
        if Xarr.ndim == 1:
            Xarr = Xarr.reshape(1, -1)
        p1 = self.stage1_lgbm.predict_proba(Xarr)
        w1, w2, w3 = self.weights_s1
        if self.stage1_xgb is None or w2 <= 0:
            return p1
        p2 = self.stage1_xgb.predict_proba(Xarr)
        net = self._get_mlp()
        if net is not None and self.stage1_mlp_scaler is not None and w3 > 0:
            Xs = self.stage1_mlp_scaler.transform(Xarr)
            with torch.no_grad():
                p3 = torch.softmax(net(torch.tensor(Xs, dtype=torch.float32)), dim=1).numpy()
            return w1 * p1 + w2 * p2 + w3 * p3
        return (w1 * p1 + w2 * p2) / (w1 + w2)

    def decide_trade(self, df_feats, row_idx=-2):
        """Evaluasi penuh Stage-1 + Stage-2 DynRR + LowVol Chop Gate pada baris df_feats.iloc[row_idx]."""
        row_df = df_feats.iloc[row_idx:row_idx + 1] if row_idx != -1 else df_feats.iloc[-1:]
        X1 = row_df[self.feature_cols].values.astype(float)
        p_s1 = self.predict_proba(X1)[0]
        p_noise, p_buy, p_sell = float(p_s1[0]), float(p_s1[1]), float(p_s1[2])

        gk_val = float(row_df["GK_Vol_Ratio"].iloc[0]) if "GK_Vol_Ratio" in row_df.columns else 1.0
        zsl_b = float(row_df["Zone_SL_Buy_USD"].iloc[0])
        zsl_s = float(row_df["Zone_SL_Sell_USD"].iloc[0])
        c_px  = float(row_df["close"].iloc[0])
        atr_u = float(row_df["ATR_Pct"].iloc[0]) * c_px

        dir_sig = 1 if (p_buy - p_sell) >= self.margin_thr else (-1 if (p_sell - p_buy) >= self.margin_thr else 0)
        if dir_sig == 0:
            return {
                "signal": "STANDBY", "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
                "noise_pct": p_noise * 100.0, "best_ev": -99.0, "chosen_rr": 1.5,
                "tp_usd": 8.50, "sl_usd": 6.50, "gk_vol": gk_val,
                "reason": f"STANDBY (Selisih Buy-Sell < {self.margin_thr*100:.0f}%)"
            }

        Xm = np.column_stack([X1, p_s1.reshape(1, 3), np.array([[1.0 if dir_sig == 1 else 0.0]])])
        best_ev = -1e9
        best_rr = 1.5
        best_tp = 8.50
        best_sl = 6.50
        sl_u = zsl_b if dir_sig == 1 else zsl_s

        w2_l, w2_x = self.weights_s2
        for rr in self.rr_list:
            tp_u = max(sl_u * rr, 1.0 * atr_u)
            pm_l = float(self.stage2_lgbm_dict[rr].predict_proba(Xm)[0, 1])
            if rr in self.stage2_xgb_dict and w2_x > 0:
                pm_x = float(self.stage2_xgb_dict[rr].predict_proba(Xm)[0, 1])
                pm = (w2_l * pm_l + w2_x * pm_x) / (w2_l + w2_x)
            else:
                pm = pm_l
            ev = pm * tp_u - (1.0 - pm) * sl_u - self.friction
            if ev > best_ev:
                best_ev = ev
                best_rr = rr
                best_tp = tp_u
                best_sl = sl_u

        if gk_val < self.gk_min:
            return {
                "signal": "STANDBY", "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
                "noise_pct": p_noise * 100.0, "best_ev": best_ev, "chosen_rr": best_rr,
                "tp_usd": best_tp, "sl_usd": best_sl, "gk_vol": gk_val,
                "reason": f"CHOP GUARD (GK_Vol={gk_val:.2f} < {self.gk_min:.2f}, EV=${best_ev:+.2f})"
            }

        if best_ev < self.ev_thr:
            return {
                "signal": "STANDBY", "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
                "noise_pct": p_noise * 100.0, "best_ev": best_ev, "chosen_rr": best_rr,
                "tp_usd": best_tp, "sl_usd": best_sl, "gk_vol": gk_val,
                "reason": f"STANDBY EV RENDAH (EV=${best_ev:+.2f} < +${self.ev_thr:.2f}, RR 1:{best_rr})"
            }

        sig_txt = "BUY" if dir_sig == 1 else "SELL"
        return {
            "signal": sig_txt, "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
            "noise_pct": p_noise * 100.0, "best_ev": best_ev, "chosen_rr": best_rr,
            "tp_usd": round(best_tp, 2), "sl_usd": round(best_sl, 2), "gk_vol": gk_val,
            "reason": f"[{sig_txt}] {self.model_id} | Prob {max(p_buy,p_sell)*100:.1f}% | EV=+${best_ev:.2f} | Zone-SL -${best_sl:.2f} | TP +${best_tp:.2f} (1:{best_rr})"
        }


NEW_DXY_12_COLS = [
    "DXY_Struct_Bias", "DXY_Dist_Support", "DXY_Dist_Resistance", "DXY_RSI_14",
    "DXY_H1_Trend_Z", "DXY_H4_Trend_Z", "XAU_DXY_Corr24", "XAU_DXY_Decouple_Z",
    "DXY_ATR_Impulse_6", "DXY_Sweep_High_Rec12", "DXY_Sweep_Low_Rec12", "DXY_BB_Pos_20",
]


def _build_htf_dxy_trend_z(htf_df, target_idx, col_name):
    if htf_df is None or len(htf_df) < 5:
        return np.zeros(len(target_idx), dtype=float)
    hc = htf_df["close"].astype(float).shift(1)
    hh = htf_df["high"].astype(float).shift(1)
    hl = htf_df["low"].astype(float).shift(1)
    hpc = hc.shift(1)
    htr = pd.concat([hh - hl, (hh - hpc).abs(), (hl - hpc).abs()], axis=1).max(axis=1)
    hatr = htr.ewm(alpha=1.0 / 14.0, adjust=False).mean() + 1e-6
    hema = hc.ewm(span=20, adjust=False).mean()
    hz = ((hc - hema) / hatr).fillna(0.0)
    ms = pd.merge_asof(
        pd.DataFrame({"time": target_idx}).sort_values("time"),
        pd.DataFrame({"dt": htf_df.index, col_name: hz.values}).sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[col_name]
    return ms.reindex(target_idx).fillna(0.0).values


def extract_ref27_ref28_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_dxy_h1=None, df_dxy_h4=None):
    """
    Membangun matriks fitur NewDXY-97F (85 Non-DXY + 12 Upgraded Causal DXY)
    beserta Scale-Invariant Zone-SL (Opsi 1: cap=1.5*ATR, floor=max(0.75*ATR, $2.50))
    untuk REF-27 (SKRIPSI-V27) & REF-28 (PRO-V28).
    """
    b_base, fcols94, _, _, atr_v = extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
    old_dxy = [c for c in fcols94 if "DXY" in c and not c.startswith("Macro_")]
    non_dxy_85 = [c for c in fcols94 if c not in old_dxy]

    idx = b_base.index
    b = b_base.copy()

    if df_dxy is not None and len(df_dxy) > 5:
        dxy_al = pd.merge_asof(
            pd.DataFrame({"time": idx}).sort_values("time"),
            df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
            left_on="time", right_on="dt", direction="backward",
        ).set_index("time")
        dc = dxy_al["close"].ffill().fillna(100.0).astype(float)
        dh = dxy_al["high"].ffill().fillna(100.0).astype(float)
        dl = dxy_al["low"].ffill().fillna(100.0).astype(float)
    else:
        dc = pd.Series(100.0, index=idx)
        dh = dc.copy()
        dl = dc.copy()

    dpc = dc.shift(1).fillna(dc)
    dtr = pd.concat([dh - dl, (dh - dpc).abs(), (dl - dpc).abs()], axis=1).max(axis=1)
    datr = dtr.ewm(alpha=1.0 / 14.0, adjust=False).mean() + 1e-6

    if df_dxy_h1 is None and df_dxy is not None and len(df_dxy) > 20:
        df_dxy_h1 = df_dxy.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    if df_dxy_h4 is None and df_dxy is not None and len(df_dxy) > 40:
        df_dxy_h4 = df_dxy.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()

    b["DXY_H1_Trend_Z"] = _build_htf_dxy_trend_z(df_dxy_h1, idx, "DXY_H1_Trend_Z")
    b["DXY_H4_Trend_Z"] = _build_htf_dxy_trend_z(df_dxy_h4, idx, "DXY_H4_Trend_Z")

    xret1 = b["close"].astype(float).pct_change(1).fillna(0.0)
    dret1 = dc.pct_change(1).fillna(0.0)
    b["XAU_DXY_Corr24"] = xret1.rolling(24, min_periods=8).corr(dret1).fillna(-0.3).clip(-1.0, 1.0).values
    xret6 = b["close"].astype(float).pct_change(6).fillna(0.0)
    dret6 = dc.pct_change(6).fillna(0.0)
    xvol6 = xret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    dvol6 = dret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    b["XAU_DXY_Decouple_Z"] = ((xret6 / xvol6) + (dret6 / dvol6)).clip(-5.0, 5.0).values

    b["DXY_ATR_Impulse_6"] = ((dc - dc.shift(6).fillna(dc)) / datr).clip(-5.0, 5.0).values
    dsw_h = dh.shift(1).rolling(20, min_periods=5).max()
    dsw_l = dl.shift(1).rolling(20, min_periods=5).min()
    b["DXY_Sweep_High_Rec12"] = ((dh > dsw_h) & (dc < dsw_h)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values
    b["DXY_Sweep_Low_Rec12"]  = ((dl < dsw_l) & (dc > dsw_l)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values
    dsma20 = dc.rolling(20, min_periods=5).mean()
    dstd20 = dc.rolling(20, min_periods=5).std() + 1e-6
    b["DXY_BB_Pos_20"] = ((dc - (dsma20 - 2.0 * dstd20)) / (4.0 * dstd20)).clip(-0.5, 1.5).fillna(0.5).values

    fcols_97 = non_dxy_85 + NEW_DXY_12_COLS
    for col in fcols_97:
        b[col] = b[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

    c_arr = b["close"].values.astype(float)
    sw_lo8 = b["low"].rolling(8, min_periods=1).min().values.astype(float)
    sw_hi8 = b["high"].rolling(8, min_periods=1).max().values.astype(float)
    lower = np.clip(np.maximum(0.75 * atr_v, 2.5), 2.5, 12.0)
    upper = np.clip(np.maximum(1.50 * atr_v, lower), lower, 16.0)
    zsl_b_v27 = np.clip((c_arr - sw_lo8) + 0.30 * atr_v, lower, upper)
    zsl_s_v27 = np.clip((sw_hi8 - c_arr) + 0.30 * atr_v, lower, upper)
    b["Zone_SL_Buy_USD_V27"] = zsl_b_v27
    b["Zone_SL_Sell_USD_V27"] = zsl_s_v27

    return b, fcols_97, zsl_b_v27, zsl_s_v27, atr_v


def _traverse_flat_trees_multiclass(Xarr, split_feat, threshold, default_left, left, right, leaf, tree_starts, num_classes, base_raw=0.0):
    """Evaluator pohon Pure NumPy (Zero C++ DLL, Zero AVX crash, lintas semua CPU & Python)."""
    n_samples = Xarr.shape[0]
    num_trees = len(tree_starts) - 1
    out = np.zeros((n_samples, num_classes), dtype=np.float64)
    for s in range(n_samples):
        row = Xarr[s]
        raw = np.full(num_classes, base_raw, dtype=np.float64)
        for t in range(num_trees):
            c = t % num_classes
            curr = int(tree_starts[t])
            while split_feat[curr] != -1:
                val = row[split_feat[curr]]
                if np.isnan(val):
                    curr = int(left[curr]) if default_left[curr] else int(right[curr])
                elif val <= threshold[curr]:
                    curr = int(left[curr])
                else:
                    curr = int(right[curr])
            raw[c] += leaf[curr]
        raw -= np.max(raw)
        exp_r = np.exp(raw)
        out[s] = exp_r / np.sum(exp_r)
    return out


class _PortableLGBMWrapper:
    """Wrapper LightGBM 100% Pure NumPy (Zero C++ DLL / Zero Access Violation)."""
    def __init__(self, split_feat, threshold, default_left, left, right, leaf, tree_starts, num_classes=3):
        self.split_feat = np.asarray(split_feat, dtype=np.int32)
        self.threshold = np.asarray(threshold, dtype=np.float64)
        self.default_left = np.asarray(default_left, dtype=bool)
        self.left = np.asarray(left, dtype=np.int32)
        self.right = np.asarray(right, dtype=np.int32)
        self.leaf = np.asarray(leaf, dtype=np.float64)
        self.tree_starts = np.asarray(tree_starts, dtype=np.int32)
        self.num_classes = int(num_classes)
        self.classes_ = np.arange(self.num_classes, dtype=np.int32)

    @classmethod
    def from_model_str(cls, model_str):
        import lightgbm as lgb
        bst = lgb.Booster(model_str=model_str)
        dump = bst.dump_model()
        num_classes = int(dump.get("num_class", dump.get("num_tree_per_iteration", 3)))
        sf, th, dl, lf, rt, lv = [], [], [], [], [], []
        starts = [0]

        def walk(node):
            idx = len(sf)
            sf.append(-1); th.append(0.0); dl.append(True); lf.append(-1); rt.append(-1); lv.append(0.0)
            if "leaf_value" in node:
                lv[idx] = float(node["leaf_value"])
            else:
                sf[idx] = int(node["split_feature"])
                th[idx] = float(node["threshold"])
                dl[idx] = bool(node.get("default_left", True))
                lf[idx] = walk(node["left_child"])
                rt[idx] = walk(node["right_child"])
            return idx

        for ti in dump["tree_info"]:
            walk(ti["tree_structure"])
            starts.append(len(sf))
        return cls(sf, th, dl, lf, rt, lv, starts, num_classes=num_classes)

    def predict_proba(self, X):
        Xarr = np.asarray(X, dtype=np.float64)
        if Xarr.ndim == 1:
            Xarr = Xarr.reshape(1, -1)
        return _traverse_flat_trees_multiclass(
            Xarr, self.split_feat, self.threshold, self.default_left,
            self.left, self.right, self.leaf, self.tree_starts, self.num_classes, base_raw=0.0
        )


class _PortableXGBWrapper:
    """Wrapper XGBoost 100% Pure NumPy (Zero C++ DLL / Zero Access Violation)."""
    def __init__(self, split_feat, threshold, default_left, left, right, leaf, tree_starts, num_classes=3, base_raw=0.0):
        self.split_feat = np.asarray(split_feat, dtype=np.int32)
        self.threshold = np.asarray(threshold, dtype=np.float32)
        self.default_left = np.asarray(default_left, dtype=bool)
        self.left = np.asarray(left, dtype=np.int32)
        self.right = np.asarray(right, dtype=np.int32)
        self.leaf = np.asarray(leaf, dtype=np.float64)
        self.tree_starts = np.asarray(tree_starts, dtype=np.int32)
        self.num_classes = int(num_classes)
        self.classes_ = np.arange(self.num_classes, dtype=np.int32)
        br = np.asarray(base_raw, dtype=np.float64)
        self.base_raw = br if br.size == self.num_classes else np.full(self.num_classes, float(br.flat[0]), dtype=np.float64)

    @classmethod
    def from_raw_bytes(cls, raw_json_bytes):
        import json as _json
        import xgboost as xgb
        bst = xgb.Booster()
        bst.load_model(bytearray(raw_json_bytes))
        raw_cfg = _json.loads(raw_json_bytes.decode("utf-8"))
        mp = raw_cfg.get("learner", {}).get("learner_model_param", {})
        num_classes = int(mp.get("num_class", 3))
        bs_parts = [p.strip() for p in str(mp.get("base_score", "0.0")).strip("[]").split(",") if p.strip()]
        base_vec = [float(p) for p in bs_parts] if bs_parts else [0.0]
        dumps = bst.get_dump(dump_format="json")
        sf, th, dl, lf, rt, lv = [], [], [], [], [], []
        starts = [0]

        def walk(node):
            idx = len(sf)
            sf.append(-1); th.append(0.0); dl.append(True); lf.append(-1); rt.append(-1); lv.append(0.0)
            if "leaf" in node:
                lv[idx] = float(node["leaf"])
            else:
                sp = str(node["split"])
                sf[idx] = int(sp[1:]) if sp.startswith("f") else int(sp)
                th[idx] = float(node["split_condition"])
                yes_id, no_id, miss_id = node["yes"], node["no"], node.get("missing", node["yes"])
                dl[idx] = (miss_id == yes_id)
                cmap = {ch["nodeid"]: ch for ch in node["children"]}
                lf[idx] = walk(cmap[yes_id])
                rt[idx] = walk(cmap[no_id])
            return idx

        for d_str in dumps:
            walk(_json.loads(d_str))
            starts.append(len(sf))
        return cls(sf, th, dl, lf, rt, lv, starts, num_classes=num_classes, base_raw=base_vec)

    def predict_proba(self, X):
        Xarr = np.asarray(X, dtype=np.float32)
        if Xarr.ndim == 1:
            Xarr = Xarr.reshape(1, -1)
        n_samples = Xarr.shape[0]
        num_trees = len(self.tree_starts) - 1
        out = np.zeros((n_samples, self.num_classes), dtype=np.float64)
        for s in range(n_samples):
            row = Xarr[s]
            raw = self.base_raw.copy()
            for t in range(num_trees):
                c = t % self.num_classes
                curr = int(self.tree_starts[t])
                while self.split_feat[curr] != -1:
                    val = row[self.split_feat[curr]]
                    if np.isnan(val):
                        curr = int(self.left[curr]) if self.default_left[curr] else int(self.right[curr])
                    elif val < self.threshold[curr]:
                        curr = int(self.left[curr])
                    else:
                        curr = int(self.right[curr])
                raw[c] += self.leaf[curr]
            raw -= np.max(raw)
            exp_r = np.exp(raw)
            out[s] = exp_r / np.sum(exp_r)
        return out


class SingleStageScaleInvBundle:
    """
    Kontainer resmi produksi 1-Stage Selective Classification (R:R 1:2.0, Opsi 1 Scale-Inv) untuk:
      - REF-27 (SKRIPSI-V27): Pure LightGBM (NewDXY-97F)
      - REF-28 (PRO-V28): Ensemble 60% LightGBM + 40% XGBoost (NewDXY-97F)
    """
    def __init__(
        self,
        model_id,
        ref_id,
        feature_cols,
        stage1_lgbm,
        stage1_xgb=None,
        weights_s1=(1.0, 0.0),
        rr=2.0,
        margin_thr=0.08,
        gk_min=0.85,
        friction=0.35,
        metadata=None,
    ):
        self.model_id = model_id
        self.ref_id = ref_id
        self.feature_cols = list(feature_cols)
        self.n_features_in_ = len(self.feature_cols)
        self.stage1_lgbm = stage1_lgbm
        self.stage1_xgb = stage1_xgb
        self.weights_s1 = weights_s1
        self.rr = float(rr)
        self.margin_thr = float(margin_thr)
        self.gk_min = float(gk_min)
        self.friction = float(friction)
        self.classes_ = np.array([0, 1, 2], dtype=np.int32)
        self.metadata = metadata or {}
        
        # Ekstrak model string agar 100% kebal cross-version Python/LightGBM DLL
        self.lgb_model_str = None
        self._booster = None
        try:
            if hasattr(stage1_lgbm, "booster_"):
                self.lgb_model_str = stage1_lgbm.booster_.model_to_string()
            elif hasattr(stage1_lgbm, "_Booster"):
                self.lgb_model_str = stage1_lgbm._Booster.model_to_string()
            elif hasattr(stage1_lgbm, "model_to_string"):
                self.lgb_model_str = stage1_lgbm.model_to_string()
        except Exception:
            pass

    def __getstate__(self):
        state = self.__dict__.copy()
        state["_booster"] = None  # C++ pointer tidak boleh di-pickle
        if not state.get("lgb_model_str"):
            try:
                if hasattr(self.stage1_lgbm, "booster_"):
                    state["lgb_model_str"] = self.stage1_lgbm.booster_.model_to_string()
                elif hasattr(self.stage1_lgbm, "_Booster"):
                    state["lgb_model_str"] = self.stage1_lgbm._Booster.model_to_string()
            except Exception:
                pass
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        self._booster = None
        if state.get("lgb_model_str"):
            try:
                import lightgbm as _lgb
                self._booster = _lgb.Booster(model_str=state["lgb_model_str"])
            except Exception:
                self._booster = None

    def predict_proba(self, X):
        Xarr = X[self.feature_cols].values.astype(float) if isinstance(X, pd.DataFrame) else np.asarray(X, dtype=float)
        if Xarr.ndim == 1:
            Xarr = Xarr.reshape(1, -1)
        
        # Evaluasi LightGBM: utamakan native booster lokal bebas crash C-API
        p1 = None
        if hasattr(self, "_booster") and self._booster is not None:
            try:
                p1 = self._booster.predict(Xarr)
            except Exception:
                p1 = None
        if p1 is None and hasattr(self, "lgb_model_str") and self.lgb_model_str:
            try:
                import lightgbm as _lgb
                self._booster = _lgb.Booster(model_str=self.lgb_model_str)
                p1 = self._booster.predict(Xarr)
            except Exception:
                p1 = None
        if p1 is None:
            p1 = self.stage1_lgbm.predict_proba(Xarr)

        w1, w2 = self.weights_s1
        if self.stage1_xgb is None or w2 <= 0:
            return p1
        p2 = self.stage1_xgb.predict_proba(Xarr)
        return (w1 * p1 + w2 * p2) / (w1 + w2)

    def decide_trade(self, df_feats, row_idx=-2):
        row_df = df_feats.iloc[row_idx:row_idx + 1] if row_idx != -1 else df_feats.iloc[-1:]
        X1 = row_df[self.feature_cols].values.astype(float)
        p_s1 = self.predict_proba(X1)[0]
        p_noise, p_buy, p_sell = float(p_s1[0]), float(p_s1[1]), float(p_s1[2])

        gk_val = float(row_df["GK_Vol_Ratio"].iloc[0]) if "GK_Vol_Ratio" in row_df.columns else 1.0
        zsl_b = float(row_df["Zone_SL_Buy_USD_V27"].iloc[0]) if "Zone_SL_Buy_USD_V27" in row_df.columns else float(row_df["Zone_SL_Buy_USD"].iloc[0])
        zsl_s = float(row_df["Zone_SL_Sell_USD_V27"].iloc[0]) if "Zone_SL_Sell_USD_V27" in row_df.columns else float(row_df["Zone_SL_Sell_USD"].iloc[0])
        c_px  = float(row_df["close"].iloc[0])
        atr_u = float(row_df["ATR_Pct"].iloc[0]) * c_px

        dir_sig = 1 if (p_buy - p_sell) >= self.margin_thr else (-1 if (p_sell - p_buy) >= self.margin_thr else 0)
        sl_ref = zsl_b if dir_sig >= 0 else zsl_s
        tp_ref = max(sl_ref * self.rr, 1.0 * atr_u)
        denom = max(p_buy + p_sell, 1e-6)
        p_win_est = max(p_buy, p_sell) / denom * 0.55 if dir_sig != 0 else 0.0
        ev_est = p_win_est * tp_ref - (1.0 - p_win_est) * sl_ref - self.friction

        if gk_val < self.gk_min:
            return {
                "signal": "STANDBY", "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
                "noise_pct": p_noise * 100.0, "best_ev": round(ev_est, 2), "chosen_rr": self.rr,
                "tp_usd": round(tp_ref, 2), "sl_usd": round(sl_ref, 2), "gk_vol": gk_val,
                "reason": f"CHOP GUARD ({self.ref_id} GK_Vol={gk_val:.2f} < {self.gk_min:.2f})"
            }

        if dir_sig == 0:
            return {
                "signal": "STANDBY", "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
                "noise_pct": p_noise * 100.0, "best_ev": round(ev_est, 2), "chosen_rr": self.rr,
                "tp_usd": round(tp_ref, 2), "sl_usd": round(sl_ref, 2), "gk_vol": gk_val,
                "reason": f"STANDBY ({self.ref_id} |Buy-Sell| < {self.margin_thr*100:.0f}%)"
            }

        sig_txt = "BUY" if dir_sig == 1 else "SELL"
        return {
            "signal": sig_txt, "buy_pct": p_buy * 100.0, "sell_pct": p_sell * 100.0,
            "noise_pct": p_noise * 100.0, "best_ev": round(ev_est, 2), "chosen_rr": self.rr,
            "tp_usd": round(tp_ref, 2), "sl_usd": round(sl_ref, 2), "gk_vol": gk_val,
            "reason": f"[{sig_txt}] {self.model_id} | Prob {max(p_buy,p_sell)*100:.1f}% | Margin {abs(p_buy-p_sell)*100:.1f}% | Zone-SL -${sl_ref:.2f} | TP +${tp_ref:.2f} (1:{self.rr:.1f})"
        }

