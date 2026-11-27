
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date '2026-10-26 05:00:00')} |
Select-Object TimeCreated, ProviderName, Id, LevelDisplayName, Message |
ConvertTo-Json -Depth 2
