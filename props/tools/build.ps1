<#
Builds @KeybroNZProps on a Windows PC with DayZ Tools installed.

    powershell -ExecutionPolicy Bypass -File build.ps1 -Out E:\aotearoa_props
    powershell -ExecutionPolicy Bypass -File build.ps1 -Out E:\aotearoa_props -Key "C:\path\Keybro.biprivatekey"

Turns the .jpg pictures into .paa, binarizes the models and packs the mod into OUT\build\@KeybroNZProps, with the loot
list in OUT\server. That is the layout the map's pack_mod.py reads: add OUT to AOTEAROA_NZ_PACKS.
-Vanilla is the folder that holds DayZ's unpacked DZ folder. Without it: P:, then the DayZ Tools project folder.
#>
param(
	[Parameter(Mandatory = $true)][string]$Out,
	[string]$Key = "",
	[string]$Tools = "",
	[string]$Vanilla = ""
)
$ErrorActionPreference = "Stop"
$name = "KeybroNZProps"
$props = (Resolve-Path "$PSScriptRoot\..").Path
$source = Join-Path $props $name
if (-not $Tools) { $Tools = "${env:ProgramFiles(x86)}\Steam\steamapps\common\DayZ Tools" }

$toPaa = "$Tools\Bin\ImageToPAA\ImageToPAA.exe"
$binarize = "$Tools\Bin\Binarize\binarize.exe"
$cfgConvert = "$Tools\Bin\CfgConvert\CfgConvert.exe"
$signTool = "$Tools\Bin\DsUtils\DSSignFile.exe"
foreach ($exe in $toPaa, $binarize, $cfgConvert) {
	if (-not (Test-Path $exe)) { throw "Can't find $exe. Pass -Tools with your DayZ Tools folder." }
}

# Everything is made in a scratch folder, so the repository stays as it is.
$work = Join-Path $Out "_work"
$stage = Join-Path $work $name
$bin = Join-Path $work "bin\$name"
if (Test-Path $work) { Remove-Item $work -Recurse -Force }
New-Item -ItemType Directory -Force $work, "$bin\data" | Out-Null
Copy-Item $source $stage -Recurse

Write-Host "Pictures"
Add-Type -AssemblyName System.Drawing
foreach ($jpg in Get-ChildItem "$stage\data" -Filter *.jpg) {
	$png = [IO.Path]::ChangeExtension($jpg.FullName, ".png")
	$paa = [IO.Path]::ChangeExtension($jpg.FullName, ".paa")
	$image = [Drawing.Image]::FromFile($jpg.FullName)
	$image.Save($png, [Drawing.Imaging.ImageFormat]::Png)
	$image.Dispose()
	& $toPaa $png $paa | Out-Null
	if (-not (Test-Path $paa)) { throw "ImageToPAA made nothing from $($jpg.Name)" }
	Remove-Item $png, $jpg.FullName
}

Write-Host "Models"
if (-not $Vanilla) {
	$settings = Get-Content "$Tools\settings.ini" -ErrorAction SilentlyContinue
	$project = $settings | Where-Object { $_ -match '^path=' } | ForEach-Object { $_.Substring(5) }
	$Vanilla = @("P:\") + $project | Where-Object { Test-Path "$_\DZ\data\data\penetration\wood.rvmat" } | Select-Object -First 1
	if (-not $Vanilla) { throw "Can't find the unpacked DZ folder. Pass -Vanilla with the folder that holds it." }
}
foreach ($stem in "wood", "iron", "plastic") {
	foreach ($ext in "rvmat", "bisurf") {
		$file = "dz\data\data\penetration\$stem.$ext"
		if (Test-Path "$Vanilla\$file") {
			New-Item -ItemType Directory -Force (Split-Path "$work\$file") | Out-Null
			Copy-Item "$Vanilla\$file" "$work\$file"
		}
	}
}
Push-Location $work
& $binarize "-targetBonesInterval=56" "-maxProcesses=8" "-always" "-silent" "-addon=$work" "-textures=$work\tex" "-binpath=$Tools\Bin\Binarize" "$stage\data" "$bin\data" "*.p3d" | Out-File "$work\binarize.log"
Pop-Location
if (Select-String -Path "$work\binarize.log" -Pattern "not loaded" -Quiet) { throw "binarize could not load a material. See $work\binarize.log" }
foreach ($p3d in Get-ChildItem "$stage\data" -Filter *.p3d) {
	$built = Join-Path "$bin\data" $p3d.Name
	if (-not (Test-Path $built)) { throw "$($p3d.Name) was not binarized. See $work\binarize.log" }
	if ([Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($built)[0..3]) -ne "ODOL") { throw "$($p3d.Name) is not a binarized model" }
	Copy-Item $built $p3d.FullName -Force
}
Remove-Item "$stage\data\model.cfg"

Write-Host "Config"
& $cfgConvert -bin -dst "$stage\config.bin" "$stage\config.cpp" | Out-Null
if (-not (Test-Path "$stage\config.bin")) { throw "config.cpp has an error" }
Remove-Item "$stage\config.cpp"

Write-Host "Packing"
$mod = Join-Path $Out "build\@$name"
if (Test-Path $mod) { Remove-Item $mod -Recurse -Force }
New-Item -ItemType Directory -Force "$mod\addons", "$mod\keys", "$Out\server" | Out-Null
$pbo = "$mod\addons\$name.pbo"
$files = Get-ChildItem $stage -Recurse -File | Where-Object { $_.Name -ne "mod.cpp" } |
	ForEach-Object { [pscustomobject]@{ Name = $_.FullName.Substring($stage.Length + 1); Path = $_.FullName } } | Sort-Object Name
$latin = [Text.Encoding]::GetEncoding(28591)
$stream = New-Object IO.MemoryStream
$w = New-Object IO.BinaryWriter($stream)
function Text($s) { $w.Write($latin.GetBytes($s)); $w.Write([byte]0) }
function Numbers($values) { foreach ($v in $values) { $w.Write([uint32]$v) } }
Text ""; Numbers 0x56657273, 0, 0, 0, 0
Text "prefix"; Text $name; Text ""
foreach ($f in $files) { Text $f.Name; Numbers 0, 0, 0, 0, (Get-Item $f.Path).Length }
Text ""; Numbers 0, 0, 0, 0, 0
foreach ($f in $files) { $w.Write([IO.File]::ReadAllBytes($f.Path)) }
$w.Flush()
$body = $stream.ToArray()
$hash = [Security.Cryptography.SHA1]::Create().ComputeHash($body)
$o = [IO.File]::Create($pbo)
$o.Write($body, 0, $body.Length); $o.WriteByte(0); $o.Write($hash, 0, 20); $o.Close()

Copy-Item "$source\mod.cpp" $mod
Copy-Item "$props\server\*" "$Out\server" -Recurse -Force
if ($Key) {
	& $signTool $Key $pbo
	if (-not (Test-Path "$pbo.*.bisign")) { throw "Signing failed" }
	Copy-Item ([IO.Path]::ChangeExtension($Key, ".bikey")) "$mod\keys"
}
Write-Host "Done: $mod"
