import os

target = """if __name__ == '__main__':"""

replacement = """@app.route('/api/sync/push', methods=['POST'])
def api_sync_push():
    \"\"\"Endpoint Auto-Sync: menerima paket update zip dari PC utama dan mengekstraknya otomatis\"\"\"
    try:
        import zipfile
        import io
        if 'package' in request.files:
            file_storage = request.files['package']
            zip_bytes = file_storage.read()
        else:
            zip_bytes = request.get_data()

        if not zip_bytes:
            return jsonify({"status": "error", "message": "Paket kosong"}), 400

        updated_files = []
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
            for member in z.namelist():
                if '..' in member or member.startswith('/') or member.startswith('\\\\'):
                    continue
                target = os.path.join(BASE_DIR, member)
                if member.endswith('/'):
                    os.makedirs(target, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(member) as src, open(target, 'wb') as dst:
                    shutil.copyfileobj(src, dst)
                updated_files.append(member)

        print(f"[Auto-Sync] Menerima update {len(updated_files)} file dari PC!")
        return jsonify({
            "status": "success",
            "message": f"Berhasil memperbarui {len(updated_files)} file!",
            "updated_files": updated_files
        })
    except Exception as e:
        print(f"[Auto-Sync] Error menerima paket: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':"""

for path in ['Web_Dashboard_Server.py', 'mempermudah/Web_Dashboard_Server.py']:
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            c = f.read()
        c_norm = c.replace('\r\n', '\n')
        t_norm = target.replace('\r\n', '\n')
        r_norm = replacement.replace('\r\n', '\n')
        if t_norm in c_norm:
            c_norm = c_norm.replace(t_norm, r_norm)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(c_norm)
            print(f"Updated {path}")
        else:
            print(f"Target not found in {path}")

