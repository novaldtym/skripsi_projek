# Laboratorium Backtest Bersih (100% Zero-Leakage)

Folder ini **KHUSUS** untuk riset, audit, dan backtest model yang **terbukti bebas data leakage**.

## Aturan Wajib
1. **Dilarang Keras Memuat Model Produksi `full_tr`** (`model_m15_skripsi_v27.pkl`, `model_m15_pro_v27.pkl`, dll. di root) untuk backtest ke masa lalu.
2. Gunakan `anti_leakage_guard.py` (`assert_zero_leakage_model`) atau latih ulang model di dalam tiap *fold* Walk-Forward dengan **purge minimal 96 bar M15 (24 jam)** sebelum jendela OOS.
3. Konvensi penamaan:
   - `BACKTEST_ZEROLEAK_*.py` : Simulasi OOS / Walk-Forward multi-fold bebas kebocoran.
   - `AUDIT_*.py` : Skrip pembuktian forensik / pemeriksaan kesesuaian rumus dan deal MT5.
4. Uji **minimal 4 Fold Walk-Forward** (misal 20.000 bar OOS), bukan 1 jendela pendek saja.
