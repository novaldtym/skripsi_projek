# -*- coding: utf-8 -*-
"""
VERSI B — Server Flask API Ringan + 1 Halaman Web Modern (Tailwind + TradingView Lightweight Charts)
Port: 5050 (terisolasi penuh dari Dashboard Portofolio utama 5000).
"""
import os
import sys
from flask import Flask, jsonify, render_template, request, send_from_directory

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
if DEMO_DIR not in sys.path:
    sys.path.insert(0, DEMO_DIR)

import sempro_core as sc

app = Flask(__name__, template_folder=os.path.join(DEMO_DIR, "templates"))


@app.route("/")
def index():
    return render_template("demo.html")


@app.route("/api/demo/samples")
def api_samples():
    return jsonify({
        "samples": sc.list_sample_packets(),
        "bab4_metrics": sc.CANONICAL_BAB4_METRICS,
    })


@app.route("/api/demo/download/<path:filename>")
def api_download(filename):
    return send_from_directory(sc.SAMPLES_DIR, filename, as_attachment=True)


@app.route("/api/demo/infer", methods=["POST"])
def api_infer():
    try:
        if request.content_type and "multipart/form-data" in request.content_type:
            f = request.files.get("file")
            if not f:
                return jsonify({"status": "error", "message": "File CSV tidak ditemukan."}), 400
            use_prod = request.form.get("use_production_model", "false").lower() == "true"
            t_raw = request.form.get("target_idx", "")
            df_raw = sc.parse_csv_packet(f.read())
            t_idx = int(t_raw) if str(t_raw).strip().isdigit() else None
            out = sc.run_causal_inference(df_raw, target_idx=t_idx, use_production_model=use_prod)
            out["status"] = "ok"
            out["source_label"] = f"Upload CSV: {f.filename}"
            return jsonify(out)

        payload = request.get_json(force=True) or {}
        source = payload.get("source", "sample")
        use_prod = bool(payload.get("use_production_model", False))
        t_idx = payload.get("target_idx", None)

        if source == "mt5":
            df_raw = sc.fetch_mt5_realtime_packet(n_bars=1200)
            src_label = "MetaTrader 5 Real-Time Snapshot (1.200 Bar Closed)"
        else:
            fname = payload.get("filename", "")
            packets = {p["filename"]: p for p in sc.list_sample_packets()}
            if fname not in packets:
                return jsonify({"status": "error", "message": f"Sampel '{fname}' tidak ditemukan."}), 404
            df_raw = sc.parse_csv_packet(packets[fname]["path"])
            src_label = packets[fname]["title"]

        out = sc.run_causal_inference(df_raw, target_idx=t_idx, use_production_model=use_prod)
        out["status"] = "ok"
        out["source_label"] = src_label
        return jsonify(out)
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


if __name__ == "__main__":
    print("=" * 72)
    print("  DEMO SEMPRO SKRIPSI (VERSI B — TRADINGVIEW LIGHTWEIGHT CHARTS)")
    print("  Buka di browser: http://127.0.0.1:5050")
    print("=" * 72)
    app.run(host="127.0.0.1", port=5050, debug=False, threaded=True)
