with open('Desktop_App_Modern.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update get_valid_python_exe
old_candidates = """    candidates = [
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python313\\python.exe"),
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python313\\pythonw.exe"),
        shutil.which("python"),
        shutil.which("pythonw"),
        r"C:\\Program Files\\Python313\\python.exe",
        sys.executable
    ]"""

new_candidates = """    candidates = [
        sys.executable,
        shutil.which("python"),
        shutil.which("pythonw"),
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python311\\python.exe"),
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python311\\pythonw.exe"),
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python312\\python.exe"),
        os.path.expandvars(r"%LocalAppData%\\Programs\\Python\\Python313\\python.exe"),
        r"C:\\Program Files\\Python311\\python.exe",
        r"C:\\Program Files\\Python312\\python.exe",
        r"C:\\Program Files\\Python313\\python.exe",
    ]"""

if old_candidates in text:
    text = text.replace(old_candidates, new_candidates)

# 2. Update timeout in ensure_server_running
old_timeout = """    # Tunggu port terbuka maksimal 12 detik
    for _ in range(30):
        time.sleep(0.4)
        if is_port_in_use(PORT):
            print(f"[Desktop App] Backend Server berhasil menyala di port {PORT}!")
            break"""

new_timeout = """    # Tunggu port terbuka maksimal 45 detik (aman untuk laptop HDD/APU)
    for _ in range(90):
        time.sleep(0.5)
        if is_port_in_use(PORT):
            print(f"[Desktop App] Backend Server berhasil menyala di port {PORT}!")
            break"""

if old_timeout in text:
    text = text.replace(old_timeout, new_timeout)

# 3. Update spawn_backend_process with logging
old_spawn = """def spawn_backend_process():
    \"\"\"Menjalankan Web_Dashboard_Server.py sebagai background process mandiri\"\"\"
    py_exec = get_valid_python_exe()
    try:
        flags = (subprocess.CREATE_NO_WINDOW | getattr(subprocess, 'DETACHED_PROCESS', 8) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 512)) if os.name == 'nt' else 0
        proc = subprocess.Popen(
            [py_exec, SERVER_SCRIPT],
            cwd=BASE_DIR,
            creationflags=flags
        )
        return proc"""

new_spawn = """def spawn_backend_process():
    \"\"\"Menjalankan Web_Dashboard_Server.py sebagai background process mandiri\"\"\"
    py_exec = get_valid_python_exe()
    try:
        log_path = os.path.join(BASE_DIR, "web_dashboard_server.log")
        log_f = open(log_path, "a", encoding="utf-8")
        flags = (subprocess.CREATE_NO_WINDOW | getattr(subprocess, 'DETACHED_PROCESS', 8) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 512)) if os.name == 'nt' else 0
        proc = subprocess.Popen(
            [py_exec, SERVER_SCRIPT],
            cwd=BASE_DIR,
            stdout=log_f,
            stderr=subprocess.STDOUT,
            creationflags=flags
        )
        return proc"""

if old_spawn in text:
    text = text.replace(old_spawn, new_spawn)

with open('Desktop_App_Modern.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Desktop_App_Modern.py updated successfully!")

