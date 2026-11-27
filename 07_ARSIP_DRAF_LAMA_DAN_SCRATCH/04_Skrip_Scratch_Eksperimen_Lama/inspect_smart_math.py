import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import joblib

# Mari kita bedah isi trade dari Baseline vs Smart Regime di OOS
# Jalankan ulang logic dan simpan detail per trade
from scratch.test_smart_regime_execution import *

print("Menganalisis dekomposisi matematika Baseline vs Smart Regime...")
