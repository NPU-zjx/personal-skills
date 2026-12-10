param(
  [Parameter(Mandatory=$true)][ValidateSet('Diagnose','Inspect','Screenshot','Invoke','SetText')][string]$Action,
  [Parameter(Mandatory=$true)][string]$ProcessName,
  [string]$WindowTitle='*',
  [string]$Name,
  [string]$AutomationId,
  [string]$ControlType,
  [string]$Text,
  [string]$OutputPath,
  [ValidateRange(1,2000)][int]$MaxItems=300
)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$appProcesses=@(Get-Process -Name $ProcessName -ErrorAction SilentlyContinue)
$handleWindows=@($appProcesses | Where-Object {$_.MainWindowHandle -ne 0})
$windows=@($handleWindows | Where-Object {
  $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like $WindowTitle
})
if($Action -eq 'Diagnose'){
  [pscustomobject]@{
    ProcessName=$ProcessName
    ExecutionSession=[System.Diagnostics.Process]::GetCurrentProcess().SessionId
    ProcessCount=$appProcesses.Count
    ProcessSessions=@($appProcesses | Select-Object -ExpandProperty SessionId -Unique)
    WindowHandleCount=$handleWindows.Count
    MatchingWindowCount=$windows.Count
    Windows=@($handleWindows | Select-Object Id,SessionId,MainWindowTitle)
  } | ConvertTo-Json -Depth 4
  return
}
if($windows.Count -eq 0){
  if($handleWindows.Count -gt 0){throw 'Window handles exist but WindowTitle did not match. Refine the title filter.'}
  if($appProcesses.Count -gt 0){throw "Found $($appProcesses.Count) app processes but no accessible main window handles. This may be a sandbox/desktop-access or session restriction, or a background-only app. Run Diagnose. If permitted, retry a read-only Inspect through the execution tool's approved desktop/host permission channel; do not infer that the app is closed."}
  throw 'No app processes visible to this execution environment. Check the process name and desktop/session access.'
}
if($windows.Count -ne 1){
  $windows | Select-Object Id,ProcessName,MainWindowTitle | Format-Table | Out-Host
  throw "Expected one matching window; found $($windows.Count). Refine ProcessName/WindowTitle."
}
$window=[System.Windows.Automation.AutomationElement]::FromHandle($windows[0].MainWindowHandle)
if($Action -eq 'Screenshot'){
  if(-not $OutputPath -or -not [System.IO.Path]::IsPathRooted($OutputPath)){throw 'Screenshot requires an absolute OutputPath.'}
  if(Test-Path -LiteralPath $OutputPath){throw 'OutputPath already exists; choose a new file.'}
  $parent=Split-Path -Parent $OutputPath
  if(-not (Test-Path -LiteralPath $parent -PathType Container)){throw 'Output directory must already exist.'}
  Add-Type -AssemblyName System.Windows.Forms
  Add-Type -AssemblyName System.Drawing
  Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class DesktopSkillNative { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }' -ErrorAction SilentlyContinue
  [DesktopSkillNative]::SetProcessDPIAware() | Out-Null
  if(-not [DesktopSkillNative]::SetForegroundWindow($windows[0].MainWindowHandle)){throw 'Could not focus target window.'}
  Start-Sleep -Milliseconds 400
  $bounds=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bitmap=New-Object System.Drawing.Bitmap $bounds.Width,$bounds.Height
  $graphics=[System.Drawing.Graphics]::FromImage($bitmap)
  try{
    $graphics.CopyFromScreen($bounds.Location,[System.Drawing.Point]::Empty,$bounds.Size)
    $bitmap.Save($OutputPath,[System.Drawing.Imaging.ImageFormat]::Png)
  }finally{$graphics.Dispose();$bitmap.Dispose()}
  Write-Output "Saved screenshot: $OutputPath"
  return
}
$nodes=$window.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
if($Action -eq 'Inspect'){
  $rows=@()
  foreach($node in $nodes){
    try{
      $c=$node.Current
      if($c.IsOffscreen -or (-not $c.Name -and -not $c.AutomationId)){continue}
      $rows+=[pscustomobject]@{Name=$c.Name;AutomationId=$c.AutomationId;ControlType=$c.ControlType.ProgrammaticName.Replace('ControlType.','');Bounds=$c.BoundingRectangle.ToString()}
      if($rows.Count -ge $MaxItems){break}
    }catch [System.Windows.Automation.ElementNotAvailableException] {continue}
  }
  ConvertTo-Json -InputObject $rows -Depth 3
  return
}
if(-not $Name -and -not $AutomationId){throw 'Specify AutomationId or Name for an action.'}
$matches=@(foreach($node in $nodes){
  try{
    $c=$node.Current
    if($c.IsOffscreen){continue}
    if($AutomationId -and $c.AutomationId -cne $AutomationId){continue}
    if($Name -and $c.Name -cne $Name){continue}
    if($ControlType -and $c.ControlType.ProgrammaticName -ne "ControlType.$ControlType"){continue}
    $node
  }catch [System.Windows.Automation.ElementNotAvailableException] {continue}
})
if($matches.Count -ne 1){throw "Expected one visible control; found $($matches.Count). Refine the selector."}
$target=$matches[0]
if(-not $target.Current.IsEnabled){throw 'Target control is disabled.'}
$pattern=$null
if($Action -eq 'SetText'){
  if($target.Current.IsPassword){throw 'Password controls must be handled by the user.'}
  if(-not $PSBoundParameters.ContainsKey('Text')){throw 'SetText requires Text.'}
  if(-not $target.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$pattern)){throw 'Target has no supported ValuePattern.'}
  if($pattern.Current.IsReadOnly){throw 'Target is read-only.'}
  $pattern.SetValue($Text)
  Write-Output 'Text set; verify the form before continuing.'
}elseif($target.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern,[ref]$pattern)){
  $pattern.Invoke();Write-Output 'Invoke sent; verify the resulting UI.'
}elseif($target.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern,[ref]$pattern)){
  $pattern.Select();Write-Output 'Selection sent; verify the resulting UI.'
}elseif($target.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern,[ref]$pattern)){
  $pattern.Expand();Write-Output 'Expand sent; inspect the opened menu.'
}else{throw 'No supported action pattern. Inspect the UI or use an available screenshot-based tool.'}
