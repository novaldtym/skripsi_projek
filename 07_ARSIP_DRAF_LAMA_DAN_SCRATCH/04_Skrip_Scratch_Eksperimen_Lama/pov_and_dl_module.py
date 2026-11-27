"""
REUSABLE MODULE FOR SUITE 2:
1. Causal Human Trader POV Structural Shield Features (SL Shielding, TP Headroom, Post-Sweep Pullback).
2. Strictly Causal 24-Bar Rolling Sequence Tensor Builder [N, L=24, C=16] (ZERO future scaling).
3. PyTorch Dual-Stream 1D-CNN + BiGRU + Tabular Context Fusion Neural Net with Purged Early Stopping.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

POV_EXTRA_COLS = [
    "Entry_Dist_Floor_ATR", "Entry_Dist_Ceil_ATR",
    "Buy_SL_Depth_Floor", "Sell_SL_Depth_Ceil",
    "Buy_TP_Headroom", "Sell_TP_Headroom",
    "Post_Sweep_Bull_Conf", "Post_Sweep_Bear_Conf",
    "Clean_Pullback_Bull", "Clean_Pullback_Bear",
    "HTF_H4_H1_Concordance", "Channel_MidAir_Trap",
]

def add_human_trader_pov_features(df, sl_ref=6.50, tp_ref=8.50):
    """
    Adds 100% causal Human Trader / SMC Point-Of-View features:
    - Is SL shielded behind structural support / channel floor or exposed mid-air?
    - Does TP sit inside open room before opposing resistance/channel ceiling?
    - Did price just sweep & stabilize at floor/ceiling vs chasing mid-channel?
    """
    out = df.copy()
    c = out["close"].values.astype(float)
    o = out["open"].values.astype(float)
    h = out["high"].values.astype(float)
    l = out["low"].values.astype(float)
    atr = np.maximum(out["ATR_14_Abs"].values.astype(float), 0.20) if "ATR_14_Abs" in out.columns else np.maximum((out["high"] - out["low"]).rolling(14, min_periods=1).mean().values.astype(float), 0.20)

    # Causal swing floor/ceiling strictly past <= i-1
    s_l = pd.Series(l); s_h = pd.Series(h)
    sw_lo24 = s_l.shift(1).rolling(24, min_periods=3).min().fillna(s_l).values
    sw_hi24 = s_h.shift(1).rolling(24, min_periods=3).max().fillna(s_h).values
    sw_lo48 = s_l.shift(1).rolling(48, min_periods=5).min().fillna(pd.Series(sw_lo24)).values
    sw_hi48 = s_h.shift(1).rolling(48, min_periods=5).max().fillna(pd.Series(sw_hi24)).values

    # Lower/upper projected slanted rays already computed strictly causally in rmp!
    dist_proj_l = out["Dist_Projected_Lower"].values.astype(float) if "Dist_Projected_Lower" in out.columns else (c - sw_lo24) / atr
    dist_proj_u = out["Dist_Projected_Upper"].values.astype(float) if "Dist_Projected_Upper" in out.columns else (sw_hi24 - c) / atr
    proj_l = c - dist_proj_l * atr
    proj_u = c + dist_proj_u * atr

    # Nearest structural floor (blend of projected ascending floor & recent 24-bar swing low)
    near_floor = np.where((proj_l < c) & (proj_l > sw_lo48), 0.5 * (proj_l + sw_lo24), sw_lo24)
    near_ceil  = np.where((proj_u > c) & (proj_u < sw_hi48), 0.5 * (proj_u + sw_hi24), sw_hi24)

    out["Entry_Dist_Floor_ATR"] = np.clip((c - near_floor) / atr, -3.0, 6.0)
    out["Entry_Dist_Ceil_ATR"]  = np.clip((near_ceil - c) / atr, -3.0, 6.0)

    # SL shielding: Positive = swing low/floor is ABOVE (c - sl_ref) or floor barely violated; Wait:
    # Actually consider BOTH:
    # If buying at support (c ~= near_floor), then (c - sl_ref) is FAR below near_floor -> near_floor - (c - sl_ref) = +sl_ref > 0 (SL sits well below floor!).
    # If chasing +$5 above support (blue circle in screenshot!), near_floor = c - 5, sl = c - 6.5 -> near_floor - (c - 6.5) = +1.5 (barely shielded, normal sweep breaks floor AND hits SL!).
    # What if using major 48-bar low? sw_lo48 - (c - sl_ref): positive = SL sits strictly BELOW major 48-bar low! Negative = major 48-bar low is even lower -> exposed!
    out["Buy_SL_Depth_Floor"] = np.clip((sw_lo24 - (c - sl_ref)) / atr, -5.0, 5.0)
    out["Sell_SL_Depth_Ceil"] = np.clip(((c + sl_ref) - sw_hi24) / atr, -5.0, 5.0)

    # TP headroom before opposing wall
    out["Buy_TP_Headroom"]  = np.clip((sw_hi48 - (c + tp_ref)) / atr, -5.0, 5.0)
    out["Sell_TP_Headroom"] = np.clip(((c - tp_ref) - sw_lo48) / atr, -5.0, 5.0)

    # Post-Sweep Confirmation (swept past low in last 3 bars, now rejecting upward)
    swept_low_3b = pd.Series((l < sw_lo24).astype(float)).rolling(3, min_periods=1).max().values
    swept_hi_3b  = pd.Series((h > sw_hi24).astype(float)).rolling(3, min_periods=1).max().values
    lo_wick = np.maximum(0.0, np.minimum(o, c) - l) / np.maximum(h - l, 1e-6)
    up_wick = np.maximum(0.0, h - np.maximum(o, c)) / np.maximum(h - l, 1e-6)
    is_bull_c = (c > o).astype(float)
    is_bear_c = (c < o).astype(float)
    out["Post_Sweep_Bull_Conf"] = np.clip(swept_low_3b * (0.5 * is_bull_c + lo_wick) * (c >= sw_lo24 - 0.3 * atr).astype(float), 0.0, 2.0)
    out["Post_Sweep_Bear_Conf"] = np.clip(swept_hi_3b  * (0.5 * is_bear_c + up_wick) * (c <= sw_hi24 + 0.3 * atr).astype(float), 0.0, 2.0)

    # Clean pullback aligned with H1 & H4 trend (Discount Buy in Uptrend, Premium Sell in Downtrend)
    h1_s = out["H1_Trend_Strength"].values.astype(float) if "H1_Trend_Strength" in out.columns else np.zeros(len(out))
    h4_b = out["Trend_H4_Bull"].values.astype(float) if "Trend_H4_Bull" in out.columns else np.zeros(len(out))
    sl_pos = out["Slanted_Position"].values.astype(float) if "Slanted_Position" in out.columns else np.full(len(out), 0.5)
    ema21_d = out["EMA_21_Dist_ATR"].values.astype(float) if "EMA_21_Dist_ATR" in out.columns else np.zeros(len(out))

    out["Clean_Pullback_Bull"] = np.clip(np.maximum(0.0, h1_s) * np.maximum(0.0, 0.55 - sl_pos) * (1.0 - np.clip(ema21_d, -1.0, 2.0) / 2.0), 0.0, 4.0)
    out["Clean_Pullback_Bear"] = np.clip(np.maximum(0.0, -h1_s) * np.maximum(0.0, sl_pos - 0.45) * (1.0 + np.clip(ema21_d, -2.0, 1.0) / 2.0), 0.0, 4.0)
    out["HTF_H4_H1_Concordance"] = np.clip(np.tanh(h1_s) * (2.0 * h4_b - 1.0), -1.0, 1.0)
    # Anti-mid-air trap: 1 when right in dead middle of channel [0.35, 0.65] far from both S&R
    out["Channel_MidAir_Trap"] = np.clip(1.0 - 2.0 * np.abs(sl_pos - 0.5), 0.0, 1.0) * np.clip(np.minimum(out["Entry_Dist_Floor_ATR"], out["Entry_Dist_Ceil_ATR"]), 0.0, 3.0)

    for col in POV_EXTRA_COLS:
        out[col] = pd.Series(out[col]).replace([np.inf, -np.inf], np.nan).fillna(0.0).values
    return out


def build_causal_sequence_tensor(df, seq_len=24):
    """
    Strictly causal rolling sequence tensor [N, seq_len, 16] for Deep Learning (1D-CNN + BiGRU).
    Every bar s in [i - seq_len + 1 .. i] is scaled ONLY by causal quantities at bar i (close[i], atr[i]),
    NEVER using future mean/std!
    """
    n = len(df)
    o = df["open"].values.astype(np.float32)
    h = df["high"].values.astype(np.float32)
    l = df["low"].values.astype(np.float32)
    c = df["close"].values.astype(np.float32)
    atr = np.maximum(df["ATR_14_Abs"].values.astype(np.float32), 0.25)

    # Bar-local stationary features (scale-invariant across 2023 $1900 and 2026 $4400 Gold!)
    rng = np.maximum(h - l, 1e-5)
    body_r = np.clip((c - o) / rng, -1.0, 1.0)
    lo_w_r = np.clip((np.minimum(o, c) - l) / rng, 0.0, 1.0)
    up_w_r = np.clip((h - np.maximum(o, c)) / rng, 0.0, 1.0)
    vol_r  = np.clip(np.log1p(df["Volume_Ratio"].values.astype(np.float32)), 0.0, 3.0)
    ret1_z = np.clip(np.diff(c, prepend=c[0]) / atr, -4.0, 4.0)
    ema21  = np.clip(df["EMA_21_Dist_ATR"].values.astype(np.float32), -5.0, 5.0)
    rsi_n  = np.clip((df["RSI_14"].values.astype(np.float32) - 50.0) / 50.0, -1.0, 1.0)
    vwap_z = np.clip(df["VWAP_Session_Z"].values.astype(np.float32), -5.0, 5.0)
    dxy_r1 = np.clip(df["DXY_Return_1"].values.astype(np.float32) * 500.0, -4.0, 4.0)
    hsin   = df["Hour_Sin"].values.astype(np.float32)
    hcos   = df["Hour_Cos"].values.astype(np.float32)

    # Causal projection levels at bar i
    dl = df["Dist_Projected_Lower"].values.astype(np.float32) if "Dist_Projected_Lower" in df.columns else np.ones(n, dtype=np.float32)
    du = df["Dist_Projected_Upper"].values.astype(np.float32) if "Dist_Projected_Upper" in df.columns else np.ones(n, dtype=np.float32)
    proj_l = c - dl * atr
    proj_u = c + du * atr

    static_ch = np.stack([body_r, lo_w_r, up_w_r, vol_r, ret1_z, ema21, rsi_n, vwap_z, dxy_r1, hsin, hcos], axis=1)  # [N, 11]

    # Sliding window indices without python per-row loop where possible
    X_seq = np.zeros((n, seq_len, 16), dtype=np.float32)
    for lag in range(seq_len):
        shift = seq_len - 1 - lag
        idx = np.maximum(0, np.arange(n) - shift)
        # Anchor relative to bar i's close & atr!
        X_seq[:, lag, 0] = np.clip((o[idx] - c) / atr, -8.0, 8.0)
        X_seq[:, lag, 1] = np.clip((h[idx] - c) / atr, -8.0, 8.0)
        X_seq[:, lag, 2] = np.clip((l[idx] - c) / atr, -8.0, 8.0)
        X_seq[:, lag, 3] = np.clip((c[idx] - c) / atr, -8.0, 8.0)
        X_seq[:, lag, 4:15] = static_ch[idx]
        # Bar position relative to bar-i projected floor/ceiling channel
        ch_w = np.maximum(proj_u - proj_l, atr)
        X_seq[:, lag, 15] = np.clip((c[idx] - proj_l) / ch_w, -1.5, 2.5)
    return np.nan_to_num(X_seq, nan=0.0, posinf=4.0, neginf=-4.0)


class HybridSeqDataset(Dataset):
    def __init__(self, x_seq, x_tab, y, sample_w=None):
        self.seq = torch.from_numpy(x_seq)
        self.tab = torch.from_numpy(x_tab.astype(np.float32))
        self.y = torch.from_numpy(y.astype(np.int64))
        self.w = torch.from_numpy(sample_w.astype(np.float32)) if sample_w is not None else torch.ones(len(y), dtype=np.float32)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return self.seq[idx], self.tab[idx], self.y[idx], self.w[idx]


class CNNBiGRUFusionNet(nn.Module):
    """
    Literature-grounded Intraday Financial Deep Learning Architecture:
    - Stream 1: Multi-scale 1D-CNN (kernel=3 & 5) extracts local candlestick motifs (sweep, pinbar, engulf)
                followed by Bidirectional GRU + Temporal Attention pooling for sequence trajectory.
    - Stream 2: LayerNorm + Residual MLP encoding Macro, DXY, H1/H4 MTF, & Human Trader POV Tabular Context.
    - Fusion Head: Joint calibrated classifier (Hold / Buy / Sell) with heavy Dropout + Weight Decay.
    """
    def __init__(self, seq_channels=16, tab_dim=80, hidden=64, dropout=0.35):
        super().__init__()
        self.conv_k3 = nn.Conv1d(seq_channels, hidden // 2, kernel_size=3, padding=1)
        self.conv_k5 = nn.Conv1d(seq_channels, hidden // 2, kernel_size=5, padding=2)
        self.bn_seq = nn.BatchNorm1d(hidden)
        self.act = nn.SiLU()
        self.drop_seq = nn.Dropout(dropout * 0.7)
        self.gru = nn.GRU(hidden, hidden // 2, num_layers=1, batch_first=True, bidirectional=True)
        self.attn_proj = nn.Linear(hidden, 1)

        self.tab_net = nn.Sequential(
            nn.LayerNorm(tab_dim),
            nn.Linear(tab_dim, hidden),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden, hidden // 2),
            nn.SiLU(),
        )
        fused_dim = hidden + (hidden // 2)
        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(fused_dim, 48),
            nn.SiLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(48, 3),
        )

    def forward(self, x_seq, x_tab):
        # x_seq: [B, L, C] -> [B, C, L]
        xs = x_seq.transpose(1, 2)
        c3 = self.conv_k3(xs)
        c5 = self.conv_k5(xs)
        xc = self.act(self.bn_seq(torch.cat([c3, c5], dim=1)))
        xc = self.drop_seq(xc).transpose(1, 2)  # [B, L, H]
        gru_out, _ = self.gru(xc)               # [B, L, H]
        attn_w = torch.softmax(self.attn_proj(gru_out), dim=1)
        seq_ctx = (gru_out * attn_w).sum(dim=1) # [B, H]

        tab_ctx = self.tab_net(x_tab)
        return self.head(torch.cat([seq_ctx, tab_ctx], dim=1))


def train_eval_dl_fold(seq_tr, tab_tr, y_tr, w_tr, seq_va, tab_va, y_va, seq_oo=None, tab_oo=None,
                       epochs=12, batch_size=512, lr=1.2e-3, seed=42, tab_clip=6.0, patience=4):
    torch.manual_seed(seed)
    np.random.seed(seed)
    # Strictly causal scaler fit ONLY on training fold!
    mu = np.mean(tab_tr, axis=0, keepdims=True)
    sd = np.maximum(np.std(tab_tr, axis=0, keepdims=True), 1e-5)
    t_tr = np.clip((tab_tr - mu) / sd, -tab_clip, tab_clip).astype(np.float32)
    t_va = np.clip((tab_va - mu) / sd, -tab_clip, tab_clip).astype(np.float32)
    t_oo = np.clip((tab_oo - mu) / sd, -tab_clip, tab_clip).astype(np.float32) if tab_oo is not None else None

    seq_tr_t = torch.from_numpy(seq_tr)
    tab_tr_t = torch.from_numpy(t_tr)
    y_tr_t   = torch.from_numpy(y_tr.astype(np.int64))
    w_tr_t   = torch.from_numpy(w_tr.astype(np.float32)) if w_tr is not None else torch.ones(len(y_tr), dtype=np.float32)
    seq_va_t = torch.from_numpy(seq_va)
    tab_va_t = torch.from_numpy(t_va)
    y_va_t   = torch.from_numpy(y_va.astype(np.int64))

    model = CNNBiGRUFusionNet(seq_channels=seq_tr.shape[2], tab_dim=t_tr.shape[1], hidden=64, dropout=0.35)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=2e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs, eta_min=1e-4)
    crit = nn.CrossEntropyLoss(reduction="none", label_smoothing=0.03)
    crit_va = nn.CrossEntropyLoss(label_smoothing=0.03)

    best_loss = 1e9
    best_va_probs = None
    best_state = None
    no_imp = 0
    n_tr = len(y_tr)
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(n_tr)
        for i0 in range(0, n_tr, batch_size):
            idx = perm[i0 : i0 + batch_size]
            opt.zero_grad()
            logits = model(seq_tr_t[idx], tab_tr_t[idx])
            loss = (crit(logits, y_tr_t[idx]) * w_tr_t[idx]).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()

        model.eval()
        with torch.no_grad():
            va_logits = []
            for i0 in range(0, len(seq_va), 2048):
                va_logits.append(model(seq_va_t[i0:i0+2048], tab_va_t[i0:i0+2048]))
            va_logits = torch.cat(va_logits, dim=0)
            va_loss = float(crit_va(va_logits, y_va_t))
            if va_loss < best_loss - 1e-4:
                best_loss = va_loss
                best_va_probs = torch.softmax(va_logits, dim=1).numpy()
                best_state = {k: v.clone() for k, v in model.state_dict().items()}
                no_imp = 0
            else:
                no_imp += 1
                if no_imp >= patience:
                    break

    if best_state is not None:
        model.load_state_dict(best_state)
    oo_probs = None
    if seq_oo is not None and t_oo is not None:
        seq_oo_t = torch.from_numpy(seq_oo)
        tab_oo_t = torch.from_numpy(t_oo)
        model.eval()
        with torch.no_grad():
            oo_logits = []
            for i0 in range(0, len(seq_oo), 2048):
                oo_logits.append(model(seq_oo_t[i0:i0+2048], tab_oo_t[i0:i0+2048]))
            oo_probs = torch.softmax(torch.cat(oo_logits, dim=0), dim=1).numpy()
    return best_va_probs, oo_probs, best_loss

