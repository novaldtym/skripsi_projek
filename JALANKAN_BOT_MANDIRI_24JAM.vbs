' =============================================================================
' QUANTLGB — LAUNCHER MANDIRI 24 JAM (BEBAS ANTIGRAVITY / STANDALONE WINDOWS)
' Menjalankan Supervisor Bot 24 Jam & Desktop App tanpa membuka Antigravity IDE.
' 100% Bebas Jendela Hitam CMD (WindowStyle = 0).
' Menutup Antigravity TIDAK AKAN menghentikan robot trading & web server ini!
' =============================================================================

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

Dim pywExe
pywExe = WshShell.ExpandEnvironmentStrings("%USERPROFILE%\AppData\Local\Programs\Python\Python313\pythonw.exe")
If Not fso.FileExists(pywExe) Then
    pywExe = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe")
End If
If Not fso.FileExists(pywExe) Then
    pywExe = "C:\Program Files\Python313\pythonw.exe"
End If
If Not fso.FileExists(pywExe) Then
    pywExe = "pythonw.exe"
End If

WshShell.CurrentDirectory = "D:\SKRIPSI INFORMATIKA"

' 1. Jalankan Supervisor Trading Bot 24 Jam di Background (otomatis jaga MT5, Server, & Bot M15)
WshShell.Run """" & pywExe & """ ""D:\SKRIPSI INFORMATIKA\Supervisor_Trading_Bot.py""", 0, False

' Beri jeda 3 detik agar port dan server inisialisasi
WScript.Sleep 3000

' 2. Buka Aplikasi Desktop QuantLGB Modern
WshShell.Run """" & pywExe & """ ""D:\SKRIPSI INFORMATIKA\Desktop_App_Modern.py""", 0, False
