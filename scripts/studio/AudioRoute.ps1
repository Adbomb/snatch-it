# Звук Studio — в VB-Audio Virtual Cable (задача владельца 2026-12-01: владелец Studio не слышит, запись — только с
# «CABLE Output»). Без сторонних программ: Windows Core Audio (IMMDeviceEnumerator) и внутренний API Windows для
# «Громкость приложений» (IAudioPolicyConfigFactory, как в EarTrumpet; Windows 10 21H2+ / 11).
# Использование (обычные права):
#   . .\AudioRoute.ps1; Get-RenderDevices            — устройства вывода, * — системное по умолчанию
#   Set-StudioToCable                                 — RobloxStudioBeta.exe (все запущенные процессы) → CABLE Input
#   Set-StudioToDefault                               — Studio снова в системное устройство (владелец тестирует сам)
#   Set-SystemDefault "Razer"                         — системный вывод по умолчанию (VB-Cable при установке
#                                                       сам становится по умолчанию — вернуть наушники владельца)
# Назначение запоминается Windows для приложения; после обновления Studio (новый путь exe) — запустить снова.

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

public static class AudioRoute {
	[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumeratorCom {}
	[ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
	interface IMMDeviceEnumerator {
		int EnumAudioEndpoints(int flow, int mask, out IMMDeviceCollection devices);
		int GetDefaultAudioEndpoint(int flow, int role, out IMMDevice device);
	}
	[ComImport, Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
	interface IMMDeviceCollection { int GetCount(out int n); int Item(int i, out IMMDevice d); }
	[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
	interface IMMDevice {
		int Activate(ref Guid iid, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o);
		int OpenPropertyStore(int access, out IPropertyStore store);
		int GetId([MarshalAs(UnmanagedType.LPWStr)] out string id);
	}
	[ComImport, Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
	interface IPropertyStore { int GetCount(out int c); int GetAt(int i, out PROPERTYKEY k); int GetValue(ref PROPERTYKEY k, out PROPVARIANT v); }
	[StructLayout(LayoutKind.Sequential)] struct PROPERTYKEY { public Guid fmtid; public int pid; }
	[StructLayout(LayoutKind.Sequential)] struct PROPVARIANT { public short vt; short r1, r2, r3; public IntPtr p; IntPtr p2; }

	static string Name(IMMDevice d) {
		IPropertyStore s; d.OpenPropertyStore(0, out s);
		PROPERTYKEY k = new PROPERTYKEY { fmtid = new Guid("a45c254e-df1c-4efd-8020-67d146a850e0"), pid = 14 };
		PROPVARIANT v; s.GetValue(ref k, out v);
		return Marshal.PtrToStringUni(v.p);
	}

	// Устройства вывода (flow 0) или записи (flow 1): "id|имя|default"
	public static List<string> Render() { return Devices(0); }
	public static List<string> Devices(int flow) {
		var e = (IMMDeviceEnumerator)new MMDeviceEnumeratorCom();
		IMMDevice def; e.GetDefaultAudioEndpoint(flow, 1, out def); string defId; def.GetId(out defId);
		IMMDeviceCollection c; e.EnumAudioEndpoints(flow, 1, out c); int n; c.GetCount(out n);
		var list = new List<string>();
		for (int i = 0; i < n; i++) { IMMDevice d; c.Item(i, out d); string id; d.GetId(out id); list.Add(id + "|" + Name(d) + "|" + (id == defId ? "default" : "")); }
		return list;
	}

	[Guid("ab3d4648-e242-459f-b02f-541c70306324"), InterfaceType(ComInterfaceType.InterfaceIsIInspectable)]
	interface IAudioPolicyConfigFactory {
		int a1(); int a2(); int a3(); int a4(); int a5(); int a6(); int a7(); int a8(); int a9(); int a10();
		int a11(); int a12(); int a13(); int a14(); int a15(); int a16(); int a17(); int a18(); int a19();
		[PreserveSig] int SetPersistedDefaultAudioEndpoint(uint pid, int flow, int role, IntPtr deviceId);
		[PreserveSig] int GetPersistedDefaultAudioEndpoint(uint pid, int flow, int role, [MarshalAs(UnmanagedType.HString)] out string deviceId);
		[PreserveSig] int ClearAllPersistedApplicationDefaultEndpoints();
	}
	[DllImport("combase.dll")] static extern int WindowsCreateString([MarshalAs(UnmanagedType.LPWStr)] string s, int len, out IntPtr h);
	[DllImport("combase.dll")] static extern int WindowsDeleteString(IntPtr h);
	[DllImport("combase.dll")] static extern int RoGetActivationFactory(IntPtr cls, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object f);

	static IAudioPolicyConfigFactory Factory() {
		IntPtr cls; string name = "Windows.Media.Internal.AudioPolicyConfig";
		WindowsCreateString(name, name.Length, out cls);
		Guid iid = typeof(IAudioPolicyConfigFactory).GUID; object f;
		int hr = RoGetActivationFactory(cls, ref iid, out f);
		WindowsDeleteString(cls);
		if (hr != 0) throw new Exception("RoGetActivationFactory 0x" + hr.ToString("X"));
		return (IAudioPolicyConfigFactory)f;
	}

	// Системное устройство вывода по умолчанию (все роли) — IPolicyConfig, как в «Параметры → Звук».
	[ComImport, Guid("870af99c-171d-4f9e-af0d-e63df40c2bc9")] class PolicyConfigClient {}
	[ComImport, Guid("f8679f50-850a-41cf-9c72-430f290290c8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
	interface IPolicyConfig {
		int a1(); int a2(); int a3(); int a4(); int a5(); int a6(); int a7(); int a8(); int a9(); int a10();
		[PreserveSig] int SetDefaultEndpoint([MarshalAs(UnmanagedType.LPWStr)] string id, int role);
	}
	public static int SetDefault(string mmId) {
		var pc = (IPolicyConfig)new PolicyConfigClient();
		int hr = 0;
		for (int role = 0; role < 3; role++) hr |= pc.SetDefaultEndpoint(mmId, role);
		return hr;
	}

	// Процесс pid → устройство вывода mmId (консоль и мультимедиа).
	public static string SetApp(uint pid, string mmId) {
		var f = Factory();
		string full = @"\\?\SWD#MMDEVAPI#" + mmId + "#{e6327cad-dcec-4949-ae8a-991e976a79d2}";
		IntPtr h; WindowsCreateString(full, full.Length, out h);
		int a = f.SetPersistedDefaultAudioEndpoint(pid, 0, 0, h);
		int b = f.SetPersistedDefaultAudioEndpoint(pid, 0, 1, h);
		WindowsDeleteString(h);
		string got; f.GetPersistedDefaultAudioEndpoint(pid, 0, 1, out got);
		return "hr " + a + "/" + b + " now " + got;
	}

	// Процесс pid → снова системное устройство вывода (пустой id = «По умолчанию» в «Громкость приложений»).
	public static string ResetApp(uint pid) {
		var f = Factory();
		int a = f.SetPersistedDefaultAudioEndpoint(pid, 0, 0, IntPtr.Zero);
		int b = f.SetPersistedDefaultAudioEndpoint(pid, 0, 1, IntPtr.Zero);
		string got; f.GetPersistedDefaultAudioEndpoint(pid, 0, 1, out got);
		return "hr " + a + "/" + b + " now " + (string.IsNullOrEmpty(got) ? "по умолчанию" : got);
	}
}
'@

function Get-RenderDevices { [AudioRoute]::Render() | ForEach-Object { $p = $_ -split '\|'; [pscustomobject]@{ Name = $p[1]; Default = $p[2]; Id = $p[0] } } }

function Get-CaptureDevices { [AudioRoute]::Devices(1) | ForEach-Object { $p = $_ -split '\|'; [pscustomobject]@{ Name = $p[1]; Default = $p[2]; Id = $p[0] } } }

function Set-SystemDefault([string]$match, [switch]$Capture) {
	$all = if ($Capture) { Get-CaptureDevices } else { Get-RenderDevices }
	$d = $all | Where-Object { $_.Name -match $match } | Select-Object -First 1
	if (-not $d) { throw "нет устройства: $match" }
	"{0}: hr {1}" -f $d.Name, [AudioRoute]::SetDefault($d.Id)
}

function Set-StudioToDefault {
	Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | ForEach-Object {
		"{0} → по умолчанию: {1}" -f $_.Id, [AudioRoute]::ResetApp([uint32]$_.Id)
	}
}

function Set-StudioToCable {
	$cable = Get-RenderDevices | Where-Object { $_.Name -match "VB-Audio Virtual Cable" -and $_.Name -notmatch "16 Ch" } | Select-Object -First 1
	if (-not $cable) { throw "CABLE Input не найден" }
	Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | ForEach-Object {
		"{0} → {1}: {2}" -f $_.Id, $cable.Name, [AudioRoute]::SetApp([uint32]$_.Id, $cable.Id)
	}
}
