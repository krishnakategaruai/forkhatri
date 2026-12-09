# Makes the voice lines with the Indian English voice built into Windows (Heera). Replace any WAV with a real recording.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$synth.Voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object { $_.DisplayName -match 'Heera' } | Select-Object -First 1
$out = Join-Path $PSScriptRoot 'voice'
$lines = @{
  family = @('Last month they all went for darshan. Nobody told me.', "Then my daughter in law showed me our own women's circle.", 'The date, the timings, the seats, all there. So I pressed Join.', 'Even our questions were answered before leaving.', 'Now the samaj meeting notice reaches me too.', "And those who couldn't come, came along.", 'Milavn. Your samaj, close to you.')
  genz = @('New city. Zero plans.', 'Turns out, my people were nearby.', "Sunday cricket? I'm in.", 'Founders, over chai.', 'Hampi, next weekend.', 'Stop scrolling. Show up.')
}
foreach ($v in $lines.Keys) {
  $synth.Options.SpeakingRate = if ($v -eq 'genz') { 1.08 } else { 0.9 }
  $i = 0
  foreach ($line in $lines[$v]) {
    $task = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($synth.SynthesizeTextToStreamAsync($line)))
    $task.Wait()
    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($task.Result)
    $file = [System.IO.File]::Create((Join-Path $out "$v-$i.wav")); $stream.CopyTo($file); $file.Close()
    $i++
  }
}
"voice: $($synth.Voice.DisplayName)"
