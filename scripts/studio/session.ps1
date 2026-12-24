# Начало сессии со Studio в фоне (владелец 2026-12-02): окно Studio — на виртуальном мониторе, звук Studio — в
# «CABLE Input». После каждого перезапуска Studio окно открывается развёрнутым на основном мониторе (или свёрнутым),
# а назначение звука сбрасывается (оно привязано к процессу) — скрипт возвращает и то и другое без ручной работы.
# Окно НЕ выводится на передний план и не получает фокус: развёрнутое или свёрнутое — показывается без активации
# (ShowWindow SW_SHOWNOACTIVATE), затем ставится на весь виртуальный монитор (SetWindowPos SWP_NOACTIVATE).
# Виртуальный монитор — экран не основной (Virtual Display Driver, 1920×1080 справа от основного); его можно задать.
# Запуск:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\studio\session.ps1          — один раз
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\studio\session.ps1 -Watch   — следить (раз в 5 с):
#       новый процесс Studio → звук в CABLE; окно свёрнуто или не на виртуальном мониторе → вернуть. Второй экземпляр
#       не стартует (именованный мьютекс). Журнал — %TEMP%\snatch-it-session.log.
# Из сессии Claude -Watch запускается отдельным процессом (Invoke-CimMethod Win32_Process Create), как rojo-serve.ps1.
# Экран телефона для снимков (D119): файл %TEMP%\snatch-it-window.txt со строкой «ширина высота» — окно такого размера в
#   углу виртуального монитора, тоже без фокуса; вид игры = окно минус панели Studio (сверять по ViewportSize). Файл
#   убрали — окно снова на весь монитор. Меняет наблюдатель, раз в 5 с.
# Зависит от scripts\studio\AudioRoute.ps1.
param(
	[switch]$Watch,
	[int]$Every = 5
)
$ErrorActionPreference = "Continue"
$log = Join-Path $env:TEMP "snatch-it-session.log"
function Say([string]$text) {
	$line = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + "  " + $text
	Write-Host $line # не в вывод функции: иначе строка подмешается в возвращаемое значение (Invoke-Session)
	Add-Content -Path $log -Value $line -Encoding UTF8
}

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class SessionWin {
	[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
	[DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
	[DllImport("user32.dll")] public static extern bool IsZoomed(IntPtr h);
	[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
	[DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, uint flags);
	[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
	[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
	public struct RECT { public int L, T, R, B; }
}
"@
[SessionWin]::SetProcessDPIAware() | Out-Null
. (Join-Path $PSScriptRoot "AudioRoute.ps1")

$SW_SHOWNOACTIVATE = 4
$SWP = 0x0010 -bor 0x0004 -bor 0x0200  # SWP_NOACTIVATE | SWP_NOZORDER | SWP_NOOWNERZORDER

# Виртуальный монитор: не основной экран (если их несколько — самый правый).
function Get-VirtualScreen {
	# Screen кэширует список экранов до сообщения WM_DISPLAYCHANGE, а у наблюдателя нет цикла сообщений: без сброса
	# кэша он всегда видит экраны со своего запуска (2026-12-08: физический монитор уснул, наблюдатель уводил окно на
	# несуществующий 2560,0). Сбрасываем кэш каждый раз.
	$field = [System.Windows.Forms.Screen].GetField("screens", [System.Reflection.BindingFlags]"NonPublic,Static")
	if ($field) { $field.SetValue($null, $null) }
	$screens = [System.Windows.Forms.Screen]::AllScreens | Where-Object { -not $_.Primary }
	if (-not $screens) { return $null }
	return ($screens | Sort-Object { $_.Bounds.X } -Descending | Select-Object -First 1).Bounds
}

function Get-StudioWindow {
	Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue |
		Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like "*Roblox Studio*" } |
		Select-Object -First 1
}

# Окно Studio — на весь виртуальный монитор, без активации. true — уже было на месте.
function Set-StudioWindow($proc, $bounds) {
	$h = $proc.MainWindowHandle
	$r = New-Object SessionWin+RECT
	[SessionWin]::GetWindowRect($h, [ref]$r) | Out-Null
	$iconic = [SessionWin]::IsIconic($h)
	$inside = -not $iconic -and $r.L -ge ($bounds.X - 16) -and $r.T -ge ($bounds.Y - 16) -and
		$r.R -le ($bounds.Right + 16) -and $r.B -le ($bounds.Bottom + 16) -and
		($r.R - $r.L) -ge ($bounds.Width - 32)
	if ($inside) { return $true }
	$front = [SessionWin]::GetForegroundWindow()
	if ($iconic -or [SessionWin]::IsZoomed($h)) {
		# свёрнутое или развёрнутое на другом мониторе — в обычное состояние без активации
		[SessionWin]::ShowWindow($h, $SW_SHOWNOACTIVATE) | Out-Null
		Start-Sleep -Milliseconds 300
	}
	[SessionWin]::SetWindowPos($h, [IntPtr]::Zero, $bounds.X, $bounds.Y, $bounds.Width, $bounds.Height, $SWP) | Out-Null
	$activated = ([SessionWin]::GetForegroundWindow() -eq $h) -and ($front -ne $h)
	Say ("окно Studio → виртуальный монитор {0},{1} {2}×{3} (было {4},{5}–{6},{7}{8}){9}" -f $bounds.X, $bounds.Y,
		$bounds.Width, $bounds.Height, $r.L, $r.T, $r.R, $r.B, $(if ($iconic) { ", свёрнуто" } else { "" }),
		$(if ($activated) { " — ВНИМАНИЕ: окно получило фокус" } else { "" }))
	return $false
}

function Invoke-Session([int]$lastPid) {
	$bounds = Get-VirtualScreen
	if (-not $bounds) {
		if (-not $script:noScreen) { Say "виртуального монитора нет — окно не переносится" }  # раз, не каждые 5 с
		$script:noScreen = $true
		return $lastPid
	}
	if ($script:noScreen) { Say "виртуальный монитор снова есть" }
	$sizeFile = Join-Path $env:TEMP "snatch-it-window.txt"
	if (Test-Path $sizeFile) {
		$want = (Get-Content $sizeFile -TotalCount 1) -split "\s+"
		if ($want.Count -ge 2 -and [int]$want[0] -gt 400 -and [int]$want[1] -gt 300) {
			$bounds = New-Object System.Drawing.Rectangle $bounds.X, $bounds.Y,
				([Math]::Min([int]$want[0], $bounds.Width)), ([Math]::Min([int]$want[1], $bounds.Height))
		}
	}
	$script:noScreen = $false
	$proc = Get-StudioWindow
	if (-not $proc) { return $lastPid }
	if ($proc.Id -ne $lastPid) {
		Set-StudioToCable | ForEach-Object { Say ("звук Studio: " + $_) }
	}
	Set-StudioWindow $proc $bounds | Out-Null
	return $proc.Id
}

if (-not $Watch) {
	$pidNow = Invoke-Session 0
	if ($pidNow -eq 0) { Say "Studio не запущена" }
	exit 0
}

$created = $false
$mutex = New-Object System.Threading.Mutex($true, "Local\snatch-it-session-watch", [ref]$created)
if (-not $created) { "Наблюдатель уже запущен."; exit 0 }
Say "наблюдатель запущен (раз в $Every с)"
$last = 0
while ($true) {
	try { $last = Invoke-Session $last } catch { Say ("ошибка: " + $_.Exception.Message) }
	Start-Sleep -Seconds $Every
}
