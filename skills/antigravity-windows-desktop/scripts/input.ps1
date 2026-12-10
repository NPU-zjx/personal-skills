param(
 [Parameter(Mandatory=$true)][ValidateSet('Focus','Click','Keys','Paste','Scroll')][string]$Action,
 [Parameter(Mandatory=$true)][string]$ProcessName,
 [Parameter(Mandatory=$true)][string]$WindowTitle,
 [int]$X,[int]$Y,[string]$Keys,[string]$Text,[int]$Delta=0
)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName UIAutomationClient
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class DesktopInput {
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int cmd);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint x,uint y,uint d,UIntPtr e);
}
'@
[DesktopInput]::SetProcessDPIAware() | Out-Null
$targets=@(Get-Process -Name $ProcessName -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like $WindowTitle})
if($targets.Count -ne 1){throw "Expected one matching window, got $($targets.Count). Inspect and refine WindowTitle."}
$handle=$targets[0].MainWindowHandle
if([DesktopInput]::IsIconic($handle)){
 if($Action -ne 'Focus'){throw 'Window is minimized. Focus it, then take a new screenshot before input.'}
 [DesktopInput]::ShowWindow($handle,9) | Out-Null
}
[DesktopInput]::SetForegroundWindow($handle) | Out-Null
Start-Sleep -Milliseconds 250
function Assert-Focus {if([DesktopInput]::GetForegroundWindow() -ne $handle){throw 'Target is not the foreground window; no input sent.'}}
Assert-Focus
if($Action -eq 'Focus'){Write-Output 'Target focused; inspect/screenshot before input.';return}
if($Action -in @('Click','Scroll')){
 if(-not $PSBoundParameters.ContainsKey('X') -or -not $PSBoundParameters.ContainsKey('Y')){throw 'X and Y from a current screenshot/UIA are required.'}
 $element=[System.Windows.Automation.AutomationElement]::FromHandle($handle)
 $b=$element.Current.BoundingRectangle
 if($X -lt $b.Left -or $X -ge $b.Right -or $Y -lt $b.Top -or $Y -ge $b.Bottom){throw 'Coordinates fall outside target window.'}
 if(-not [DesktopInput]::SetCursorPos($X,$Y)){throw 'Could not position cursor.'}
 Assert-Focus
}
switch($Action){
 'Click' {
  [DesktopInput]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
  [DesktopInput]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
 }
 'Scroll' {
  if(-not $PSBoundParameters.ContainsKey('Delta') -or $Delta -eq 0 -or [Math]::Abs([long]$Delta) -gt 1920){throw 'Use a nonzero Delta between -1920 and 1920.'}
  $bits=[BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$Delta),0)
  [DesktopInput]::mouse_event(0x800,0,0,$bits,[UIntPtr]::Zero)
 }
 'Keys' {
  if(-not $PSBoundParameters.ContainsKey('Keys') -or -not $Keys){throw 'Keys is required (Windows Forms SendKeys syntax).'}
  Assert-Focus
  [System.Windows.Forms.SendKeys]::SendWait($Keys)
 }
 'Paste' {
  if(-not $PSBoundParameters.ContainsKey('Text') -or $Text.Length -eq 0){throw 'Nonempty Text is required.'}
  $ready=$false
  for($attempt=0;$attempt -lt 10;$attempt++){
   try{[System.Windows.Forms.Clipboard]::SetText($Text);$ready=$true;break}
   catch{Start-Sleep -Milliseconds 150}
  }
  if(-not $ready){throw 'Clipboard is busy; no paste sent.'}
  Assert-Focus
  [System.Windows.Forms.SendKeys]::SendWait('^v')
 }
}
Write-Output 'Input sent; inspect the page and verify the result.'
