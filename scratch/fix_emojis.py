for fpath in [
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot.py",
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py",
    r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot.py",
    r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"
]:
    with open(fpath, "r", encoding="utf-8") as f:
        c = f.read()
    c = c.replace("✅", "[OK]")
    c = c.replace("❌", "[ERROR]")
    c = c.replace("🛡️", "[GUARD]")
    c = c.replace("🟢", "[BUY]")
    c = c.replace("🔴", "[SELL]")
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(c)
print("Replaced emojis with ASCII tags!")

