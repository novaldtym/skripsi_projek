' Script VBS untuk menjalankan Web Dashboard Server di latar belakang (Background)
' 100% Bebas Jendela Hitam CMD (WindowStyle = 0).
' Menutup Antigravity IDE TIDAK AKAN menghentikan web monitoring ini!

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

Dim pyExe
pyExe = WshShell.ExpandEnvironmentStrings("%USERPROFILE%\AppData\Local\Programs\Python\Python313\python.exe")
If Not fso.FileExists(pyExe) Then
    pyExe = WshShell.ExpandEnvironmentStrings("%LocalAppData%\Programs\Python\Python313\python.exe")
End If
If Not fso.FileExists(pyExe) Then
    pyExe = "C:\Program Files\Python313\python.exe"
End If
If Not fso.FileExists(pyExe) Then
    pyExe = "python.exe"
End If

WshShell.CurrentDirectory = "D:\SKRIPSI INFORMATIKA"
WshShell.Run "cmd.exe /c """"" & pyExe & """ ""D:\SKRIPSI INFORMATIKA\Web_Dashboard_Server.py""""", 0, False
