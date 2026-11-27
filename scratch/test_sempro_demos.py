import sys
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\demo_sempro")
import sempro_core as sc
import app_web_tv

pkts = sc.list_sample_packets()
print("SAMPLES:", len(pkts))
for p in pkts:
    df = sc.parse_csv_packet(p["path"])
    r = sc.run_causal_inference(df, use_production_model=False)
    top1 = r["top_features"][0]
    print(f"CORE_OK {p['filename']} | {r['decision']['signal']} | Top1={top1['feature']} ({top1['contribution']:+.3f}) | Val={r['forward_validation']['status']}")

df_mt5 = sc.fetch_mt5_realtime_packet(n_bars=1200)
r_mt5 = sc.run_causal_inference(df_mt5, use_production_model=True)
print(f"MT5_LIVE_OK: {r_mt5['signal_time']} | {r_mt5['decision']['signal']} | Buy={r_mt5['decision']['buy_pct']}% Sell={r_mt5['decision']['sell_pct']}%")

client = app_web_tv.app.test_client()
assert client.get("/").status_code == 200
assert client.get("/api/demo/samples").status_code == 200
r_inf = client.post("/api/demo/infer", json={"source": "sample", "filename": pkts[0]["filename"], "use_production_model": False})
assert r_inf.status_code == 200 and r_inf.get_json()["status"] == "ok"
print("FLASK_TEST_CLIENT_OK:", r_inf.get_json()["decision"]["signal"])
