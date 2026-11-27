# -*- coding: utf-8 -*-
"""
KODE 03: PELATIHAN MODEL LIGHTGBM TUNED (REF-27) & PENYIMPANAN PREDIKSI PROBABILITAS
"""

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

P_LGBM_M = dict(
    objective="multiclass",
    num_class=3,
    n_estimators=220,
    learning_rate=0.025,
    max_depth=4,
    num_leaves=16,
    min_child_samples=70,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.6,
    reg_alpha=2.0,
    reg_lambda=6.0,
    min_split_gain=0.02,
    n_jobs=-1,
    verbose=-1,
    random_state=42
)

def train_and_predict_ref27(X_train, y_train, X_oos, y_oos):
    """
    Melatih model LightGBM Tuned (REF-27) pada data latih
    dan menghitung probabilitas bersyarat Softmax pada data uji OOS.
    """
    clf_27 = LGBMClassifier(**P_LGBM_M)
    clf_27.fit(X_train, y_train)
    
    # Probabilitas Softmax: Shape (N_OOS, 3) -> [P(Noise), P(Buy), P(Sell)]
    probs_oos = clf_27.predict_proba(X_oos)
    
    # Metrik Klasifikasi Murni
    yp = np.argmax(probs_oos, axis=1)
    msk = np.isin(y_oos, [1, 2])
    yd = (y_oos[msk] == 1).astype(int)
    pd_ = probs_oos[msk, 1] / np.maximum(probs_oos[msk, 1] + probs_oos[msk, 2], 1e-9)
    
    y_ohe = np.eye(3)[y_oos]
    brier = round(float(np.mean(np.sum((probs_oos - y_ohe) ** 2, axis=1))), 4)
    
    metrics = {
        "model": "LightGBM Tuned REF-27 (Usulan Skripsi)",
        "accuracy": round(accuracy_score(y_oos, yp) * 100.0, 2),
        "macro_f1": round(f1_score(y_oos, yp, average="macro") * 100.0, 2),
        "ovr_auc": round(roc_auc_score(y_oos, probs_oos, multi_class="ovr", average="macro"), 4),
        "directional_auc": round(roc_auc_score(yd, pd_), 4),
        "log_loss": round(log_loss(y_oos, np.clip(probs_oos, 1e-6, 1 - 1e-6)), 4),
        "brier_score": brier
    }
    
    return clf_27, probs_oos, metrics
