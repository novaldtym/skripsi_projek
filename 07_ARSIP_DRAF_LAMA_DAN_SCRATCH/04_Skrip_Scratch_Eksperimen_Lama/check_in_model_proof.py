"""
Cek bukti bahwa kecerdasan benar-benar ada di dalam model (Feature Importance LightGBM)
"""
import numpy as np, pandas as pd
from lightgbm import LGBMClassifier
from test_pure_in_model_zero_filter import clf, FEATURES_65

imp = clf.feature_importances_
df_imp = pd.DataFrame({'Fitur': FEATURES_65, 'Importance': imp}).sort_values('Importance', ascending=False)
print("\n🏆 TOP 20 FITUR PALING BERPERAN DI DALAM MODEL (IN-MODEL INTELLIGENCE):")
print("="*65)
print(df_imp.head(25).to_string(index=False))
print("="*65)

# Cek fitur-fitur spesifik yang ditanyakan user:
macro_cols = ['DXY_Trend', 'Trend_H1_Bull', 'Trend_H4_Bull', 'Session_London', 'Session_Asia', 'Volume_Ratio', 'RSI_14']
print("\n🔍 Kontribusi Fitur Makro, Sesi, & Volume yang diserap Model:")
print(df_imp[df_imp['Fitur'].isin(macro_cols)].to_string(index=False))
