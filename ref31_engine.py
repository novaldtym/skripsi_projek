# -*- coding: utf-8 -*-
"""
Shared Canonical Feature & Inference Engine for REF-31 (Core-67F):
  1. SKRIPSI-V31-67F: 1-Model 3-Class Softmax LightGBM (67F + B1 R:R 1:1.5 + CD6 + H=48)
  2. PRO-V31-67F    : Dual Binary LightGBM (P_BUY & P_SELL, 67F + B1 R:R 1:1.5 + CD6 + H=48)

Zero Leakage & Clean Isolation Guarantees:
  - 67 Fitur Unik = 32 Mikrostruktur M15/SMC/Momentum + 13 MTF H1/H4 & Rentang + 12 DXY Kausal + 10 Makro/GK/Sesi.
  - Semua H1/H4/DXY diselaraskan secara kausal (backward merge_asof).
  - Pure NumPy tree evaluator (zero C++ DLL / AVX crash saat runtime server).
"""
import numpy as np
import real_macro_pipeline as rmp
import ref29_pro_engine as r29

CORE_67_COLS = list(dict.fromkeys(
    [x for x in rmp.FEATS_SKRIPSI_65 if x not in r29.JUNK_DROP_FEATURES and "DXY" not in x]
    + r29.NEW_DXY_12_COLS
    + [
        "GK_Vol_Ratio",
        "VarRatio_4_16",
        "MTF_Trend_Align",
        "HTF_H4_H1_Concordance",
        "VWAP_Session_Z",
        "Dist_PDH",
        "Dist_PDL",
        "ATR_Pct",
    ]
))


def extract_ref31_67_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_dxy_h1=None, df_dxy_h4=None):
    """
    Membangun matriks 67 fitur kanonikal REF-31 serta B1 Zone-SL
    (max(1.2 * Zone_SL_V27, $10.00)) untuk SKRIPSI-V31-67F dan PRO-V31-67F.
    """
    b, _, zb_orig, zs_orig, atr_u = r29.extract_ref27_ref28_features(
        df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
    )
    missing = [c for c in CORE_67_COLS if c not in b.columns]
    if missing:
        raise ValueError(f"Missing REF-31 features: {missing}")

    for col in CORE_67_COLS:
        b[col] = b[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

    sl_b1_buy = np.maximum(1.2 * zb_orig, 10.0)
    sl_b1_sell = np.maximum(1.2 * zs_orig, 10.0)
    b["Zone_SL_Buy_USD_V31"] = sl_b1_buy
    b["Zone_SL_Sell_USD_V31"] = sl_b1_sell
    return b, list(CORE_67_COLS), sl_b1_buy, sl_b1_sell, atr_u


class _PortableMulticlassLGBMWrapper:
    """Wrapper LightGBM Multiclass 100% Pure NumPy (Zero C++ DLL / Zero AVX Crash)."""
    def __init__(self, split_feat, threshold, default_left, left, right, leaf, tree_starts, num_classes=3, n_features_in=67):
        self.split_feat = np.asarray(split_feat, dtype=np.int32)
        self.threshold = np.asarray(threshold, dtype=np.float64)
        self.default_left = np.asarray(default_left, dtype=bool)
        self.left = np.asarray(left, dtype=np.int32)
        self.right = np.asarray(right, dtype=np.int32)
        self.leaf = np.asarray(leaf, dtype=np.float64)
        self.tree_starts = np.asarray(tree_starts, dtype=np.int32)
        self.num_classes = int(num_classes)
        self.n_features_in_ = int(n_features_in)
        self.classes_ = np.arange(self.num_classes, dtype=np.int32)

    @classmethod
    def from_estimator(cls, lgbm_clf):
        dump = lgbm_clf.booster_.dump_model()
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

        num_cls = int(dump.get("num_class", 3))
        n_f = int(getattr(lgbm_clf, "n_features_in_", dump.get("max_feature_idx", 66) + 1))
        return cls(sf, th, dl, lf, rt, lv, starts, num_classes=num_cls, n_features_in=n_f)

    def predict_proba(self, X):
        arr = np.asarray(X.values if hasattr(X, "values") else X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        n = arr.shape[0]
        n_trees = len(self.tree_starts) - 1
        out = np.zeros((n, self.num_classes), dtype=np.float64)
        sf, th, dl, lf, rt, lv, ts = (
            self.split_feat, self.threshold, self.default_left, self.left, self.right, self.leaf, self.tree_starts
        )
        nc = self.num_classes
        for s in range(n):
            row = arr[s]
            raw = np.zeros(nc, dtype=np.float64)
            for t in range(n_trees):
                c = t % nc
                cur = ts[t]
                while sf[cur] != -1:
                    val = row[sf[cur]]
                    if np.isnan(val):
                        cur = lf[cur] if dl[cur] else rt[cur]
                    elif val <= th[cur]:
                        cur = lf[cur]
                    else:
                        cur = rt[cur]
                raw[c] += lv[cur]
            raw -= np.max(raw)
            ex = np.exp(raw)
            out[s] = ex / np.sum(ex)
        return out


def _decide_b1_trade(pb, ps, sl_b, sl_s, atr, vr, mtf, gk, tag_prefix,
                     em=0.05, p_buy_min=0.36, p_sell_min=0.35,
                     last_loss_dir=0, streak_losses=0, bars_since_last_loss=999,
                     noise_override=None):
    diff = pb - ps
    if noise_override is None:
        noise_pct = max(0.0, 100.0 - max(pb, ps) * 100.0)
    else:
        noise_pct = float(noise_override) * 100.0

    sig = "STANDBY"
    reason = f"STANDBY ({tag_prefix} |Buy-Sell|={abs(diff)*100:.1f}% < 5% atau P_Buy={pb*100:.1f}%<36% / P_Sell={ps*100:.1f}%<35%)"

    if diff >= em and pb >= p_buy_min:
        sig = "BUY"
    elif -diff >= em and ps >= p_sell_min:
        sig = "SELL"

    if sig != "STANDBY":
        s_dir = 1 if sig == "BUY" else -1
        if s_dir == last_loss_dir and streak_losses >= 2 and bars_since_last_loss < 6:
            sig = "STANDBY"
            reason = f"COOLDOWN 6-BAR ({tag_prefix} Streak {streak_losses}x SL, elapsed={bars_since_last_loss}/6 bar)"

    sl_usd = float(sl_b if sig == "BUY" else (sl_s if sig == "SELL" else 0.5 * (sl_b + sl_s)))
    tp_usd = max(sl_usd * 1.5, atr)
    dyn_tag = "Base1.5"
    if sig != "STANDBY":
        s_dir = 1 if sig == "BUY" else -1
        aligned = (s_dir == 1 and mtf > 0) or (s_dir == -1 and mtf < 0)
        if vr >= 1.05 and aligned and abs(diff) >= 0.08:
            tp_usd = max(tp_usd, sl_usd * 1.65)
            dyn_tag = "TrendBoost1.65"
        elif gk < 0.70 and not aligned:
            tp_usd = min(tp_usd, sl_usd * 1.25)
            dyn_tag = "ChopLock1.25"
        reason = f"[{sig}] {tag_prefix} | P={max(pb, ps)*100:.1f}% Edge={abs(diff)*100:.1f}% | B1-SL -${sl_usd:.2f} TP +${tp_usd:.2f} (1:{tp_usd/max(sl_usd,1e-9):.2f} {dyn_tag})"

    return {
        "signal": sig,
        "buy_pct": pb * 100.0,
        "sell_pct": ps * 100.0,
        "noise_pct": noise_pct,
        "sl_usd": round(sl_usd, 2),
        "tp_usd": round(tp_usd, 2),
        "reason": reason,
    }


class SkripsiV31MulticlassBundle:
    """
    Bundel Kanonikal Skripsi REF-31 (1-Model 3-Class Softmax LightGBM 67F):
      - B1 Zone-SL (max(1.2 * Zone_SL_V27, $10.00))
      - DynRR 1.50 / 1.65 / 1.25 + Cooldown 6-Bar + Horizon H=48
    """
    def __init__(self, clf_3class, feature_cols, margin_thr=0.05, p_buy_min=0.36, p_sell_min=0.35, h_max=48):
        self.clf_3class = clf_3class
        self.feature_cols = list(feature_cols)
        self.margin_thr = float(margin_thr)
        self.p_buy_min = float(p_buy_min)
        self.p_sell_min = float(p_sell_min)
        self.h_max = int(h_max)

    def predict_proba(self, df_row):
        X = df_row[self.feature_cols].values.astype(float) if hasattr(df_row, "columns") else np.asarray(df_row, dtype=float)
        return self.clf_3class.predict_proba(X)

    def decide_trade(self, df_feats, row_idx=-2, last_loss_dir=0, streak_losses=0, bars_since_last_loss=999):
        row = df_feats.iloc[row_idx:row_idx + 1] if row_idx != -1 else df_feats.iloc[-1:]
        pr = self.predict_proba(row)[0]
        p0, pb, ps = float(pr[0]), float(pr[1]), float(pr[2])
        r0 = df_feats.iloc[row_idx]
        sl_b = float(r0.get("Zone_SL_Buy_USD_V31", 12.0))
        sl_s = float(r0.get("Zone_SL_Sell_USD_V31", 12.0))
        atr = float(r0.get("ATR_14", 5.0))
        if "ATR_Pct" in df_feats.columns:
            atr = float(r0["ATR_Pct"]) * float(r0["close"])
        vr = float(r0.get("VarRatio_4_16", 1.0))
        mtf = float(r0.get("MTF_Trend_Align", 0.0))
        gk = float(r0.get("GK_Vol_Ratio", 1.0))
        return _decide_b1_trade(
            pb, ps, sl_b, sl_s, atr, vr, mtf, gk, "SKRIPSI-V31-67F",
            em=self.margin_thr, p_buy_min=self.p_buy_min, p_sell_min=self.p_sell_min,
            last_loss_dir=last_loss_dir, streak_losses=streak_losses,
            bars_since_last_loss=bars_since_last_loss, noise_override=p0
        )


class ProV31DualBinaryBundle:
    """
    Bundel Kanonikal PRO-V31-67F (Dual Binary LightGBM 67F):
      - 2 Model Biner Terpisah (clf_buy & clf_sell) pada 67 Fitur
      - B1 Zone-SL + DynRR + 2-Strike Cooldown 6-Bar + Horizon H=48
    """
    def __init__(self, clf_buy, clf_sell, feature_cols, margin_thr=0.05, p_buy_min=0.36, p_sell_min=0.35, h_max=48):
        self.clf_buy = clf_buy
        self.clf_sell = clf_sell
        self.feature_cols = list(feature_cols)
        self.margin_thr = float(margin_thr)
        self.p_buy_min = float(p_buy_min)
        self.p_sell_min = float(p_sell_min)
        self.h_max = int(h_max)

    def predict_buy_sell(self, df_row):
        X = df_row[self.feature_cols].values.astype(float) if hasattr(df_row, "columns") else np.asarray(df_row, dtype=float)
        pb = float(self.clf_buy.predict_proba(X)[0, 1])
        ps = float(self.clf_sell.predict_proba(X)[0, 1])
        return pb, ps

    def decide_trade(self, df_feats, row_idx=-2, last_loss_dir=0, streak_losses=0, bars_since_last_loss=999):
        row = df_feats.iloc[row_idx:row_idx + 1] if row_idx != -1 else df_feats.iloc[-1:]
        pb, ps = self.predict_buy_sell(row)
        r0 = df_feats.iloc[row_idx]
        sl_b = float(r0.get("Zone_SL_Buy_USD_V31", 12.0))
        sl_s = float(r0.get("Zone_SL_Sell_USD_V31", 12.0))
        atr = float(r0.get("ATR_14", 5.0))
        if "ATR_Pct" in df_feats.columns:
            atr = float(r0["ATR_Pct"]) * float(r0["close"])
        vr = float(r0.get("VarRatio_4_16", 1.0))
        mtf = float(r0.get("MTF_Trend_Align", 0.0))
        gk = float(r0.get("GK_Vol_Ratio", 1.0))
        return _decide_b1_trade(
            pb, ps, sl_b, sl_s, atr, vr, mtf, gk, "PRO-V31-67F",
            em=self.margin_thr, p_buy_min=self.p_buy_min, p_sell_min=self.p_sell_min,
            last_loss_dir=last_loss_dir, streak_losses=streak_losses,
            bars_since_last_loss=bars_since_last_loss, noise_override=None
        )
