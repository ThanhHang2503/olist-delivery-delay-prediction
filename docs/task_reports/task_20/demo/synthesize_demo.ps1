$ErrorActionPreference = 'Stop'
$build = Join-Path $PSScriptRoot '.build'
$target = Join-Path $build 'narration'
New-Item -ItemType Directory -Force $target | Out-Null
$cues = Get-Content -LiteralPath (Join-Path $build 'narration.json') -Raw -Encoding utf8 | ConvertFrom-Json
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo -ArgumentList (
    24000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono
)
try {
    $voice.SelectVoice('Microsoft An')
    $voice.Volume = 95
    for ($i = 0; $i -lt $cues.Length; $i++) {
        $cue = $cues[$i]
        $file = Join-Path $target ('{0:00}.wav' -f $i)
        $duration = $cue.end - $cue.start
        for ($rate = -1; $rate -le 2; $rate++) {
            $voice.Rate = $rate
            $voice.SetOutputToWaveFile($file, $format)
            $voice.Speak($cue.text)
            $voice.SetOutputToNull()
            if ((Get-Item -LiteralPath $file).Length -lt $duration * 48000) { break }
        }
        if ((Get-Item -LiteralPath $file).Length -ge $duration * 48000) {
            throw "Lời đọc đoạn $i dài hơn $duration giây."
        }
    }
} finally {
    $voice.Dispose()
}
