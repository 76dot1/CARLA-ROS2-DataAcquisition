# M4-only, process-local Engine INI. No installed config or engine binary writes.
function Get-M4Town02EngineConfig {
    param([Parameter(Mandatory)][string]$Root)
    $source=Join-Path $Root 'CarlaUE4/Config/DefaultEngine.ini'
    $content=[IO.File]::ReadAllText($source)
    $sectionPattern='(?ms)^\[/Script/EngineSettings.GameMapsSettings\]\r?\n.*?(?=^\[|\z)'
    $sections=[regex]::Matches($content,$sectionPattern)
    if($sections.Count -ne 1){throw 'M4_MAP_SETTINGS_SECTION_REQUIRED'}
    $section=$sections[0].Value
    foreach($key in @('GameDefaultMap','ServerDefaultMap')){
        $pattern='(?m)^'+$key+'=[^\r\n]*'
        if([regex]::Matches($section,$pattern).Count -ne 1){throw ('M4_MAP_KEY_NOT_UNIQUE:'+ $key)}
        $section=[regex]::Replace($section,$pattern,($key+'=/Game/Carla/Maps/Town02.Town02'))
    }
    $updated=$content.Substring(0,$sections[0].Index)+$section+$content.Substring($sections[0].Index+$sections[0].Length)
    [pscustomobject]@{Source=$source;SourceSha256=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash;
        Content=$updated;ChangedKeys=@('GameDefaultMap','ServerDefaultMap');ExpectedMap='Town02';
        Support='UE4 EngineIni command-line file override; actual CARLA initial map NOT_VERIFIED'}
}
