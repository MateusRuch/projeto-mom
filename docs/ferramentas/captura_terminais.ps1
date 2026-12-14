# Captura as janelas AGENTE-1, AGENTE-2 e PRODUTOR em uma unica imagem (montagem).
# Uso: powershell -File captura_terminais.ps1 -Destino logs\terminal_dist.png

param([Parameter(Mandatory = $true)][string]$Destino)

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

Add-Type @"
using System;
using System.Runtime.InteropServices;
public struct RECT { public int Left, Top, Right, Bottom; }
public class Win32 {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int h2, bool repaint);
}
"@

[Win32]::SetProcessDPIAware() | Out-Null

$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$W = $screen.Width
$H = $screen.Height

function Titulo-Janela([string]$trecho) {
    $p = Get-Process cmd -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -like "*$trecho*" } |
        Select-Object -First 1
    return $p.MainWindowHandle
}

$h1 = Titulo-Janela "AGENTE-1"
$h2 = Titulo-Janela "AGENTE-2"
$hp = Titulo-Janela "PRODUTOR"

if (-not $h1 -or -not $h2 -or -not $hp) {
    Write-Error "Janela nao encontrada (AGENTE-1=$h1 AGENTE-2=$h2 PRODUTOR=$hp)"
    exit 1
}

# arruma as janelas sem sobreposicao: agentes em cima, produtor embaixo
[Win32]::MoveWindow($h1, 0, 0, [int]($W / 2), [int]($H / 2), $true) | Out-Null
[Win32]::MoveWindow($h2, [int]($W / 2), 0, [int]($W / 2), [int]($H / 2), $true) | Out-Null
[Win32]::MoveWindow($hp, 0, [int]($H / 2), $W, [int]($H / 2 - 48), $true) | Out-Null
Start-Sleep -Milliseconds 700

function Capturar-Janela([IntPtr]$handle, [string]$arquivo) {
    $r = New-Object RECT
    [Win32]::GetWindowRect($handle, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left
    $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
    $g.Dispose()
    $bmp.Save($arquivo, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Host "capturado: $arquivo"
}

$tmp = "$env:TEMP\mom_shots"
New-Item -ItemType Directory -Force $tmp | Out-Null
Capturar-Janela $h1 "$tmp\a1.png"
Capturar-Janela $h2 "$tmp\a2.png"
Capturar-Janela $hp "$tmp\prod.png"

# montagem: agentes lado a lado, produtor embaixo
$i1 = [System.Drawing.Image]::FromFile("$tmp\a1.png")
$i2 = [System.Drawing.Image]::FromFile("$tmp\a2.png")
$i3 = [System.Drawing.Image]::FromFile("$tmp\prod.png")

$canvas = New-Object System.Drawing.Bitmap(($i1.Width + $i2.Width), ($i1.Height + $i3.Height))
$g = [System.Drawing.Graphics]::FromImage($canvas)
$g.Clear([System.Drawing.Color]::White)
$g.DrawImage($i1, 0, 0)
$g.DrawImage($i2, $i1.Width, 0)
$g.DrawImage($i3, 0, $i1.Height)
$g.Dispose()
$canvas.Save($Destino, [System.Drawing.Imaging.ImageFormat]::Png)
$canvas.Dispose()
$i1.Dispose(); $i2.Dispose(); $i3.Dispose()

Write-Host "montagem salva em: $Destino"
