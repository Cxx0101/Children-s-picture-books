param($file,$voice,$dest)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$type=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$s=$type::new()
try {
$s.Voice=$type::AllVoices | Where-Object DisplayName -eq $voice | Select-Object -First 1
if ($s.Voice.DisplayName -ne $voice){throw 'Voice unavailable'}
$op=$s.SynthesizeTextToStreamAsync([IO.File]::ReadAllText($file))
$async=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'} | Select-Object -First 1
$task=$async.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]).Invoke($null,@($op))
$stream=[IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($task.GetAwaiter().GetResult())
$f=[IO.File]::Create($dest)
try {$stream.CopyTo($f)} finally {$f.Dispose(); $stream.Dispose()}
} finally {$s.Dispose()}
