param(
    [string]$SigningThumbprint = '',
    [string]$SignTool = '',
    [string]$TimestampUrl = ''
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$signing = [bool]($SigningThumbprint -or $SignTool -or $TimestampUrl)
if ($signing -and (!$SigningThumbprint -or !$SignTool -or !$TimestampUrl)) { throw 'Supply all three owner signing parameters; never provide private keys or passwords' }
$env:W2N_AUTHENTICODE = 'not-signed'
$env:W2N_SIGNER_THUMBPRINT = ''

python -m windows_packaging.installer_assets icon
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed" }
python -m PyInstaller --noconfirm --clean windows_packaging/Web2Native.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
$env:QT_QPA_PLATFORM = 'offscreen'
$portableExe = (Resolve-Path 'dist/Web2Native/Web2Native.exe').Path
if ($signing) {
    & .\windows_packaging\sign-owner.ps1 -Mode Sign -File $portableExe -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
}
$process = Start-Process -FilePath $portableExe -ArgumentList '--self-test' -PassThru
if (!$process.WaitForExit(120000)) { $process.Kill(); throw 'Portable smoke test timed out' }
if ($process.ExitCode -ne 0) { throw "Portable smoke test failed: $($process.ExitCode)" }
python -m windows_packaging.prepare_release prepare
if ($LASTEXITCODE -ne 0) { throw 'Package preparation failed' }
$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (!(Test-Path $iscc)) { throw 'Install official Inno Setup 6 before building the installer' }
& $iscc 'windows_packaging/Web2Native.iss'
if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed' }
$setup = (Resolve-Path 'dist/release/*-Setup-x64.exe').Path
if ($signing) {
    & .\windows_packaging\sign-owner.ps1 -Mode Sign -File $setup -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
}
$desktopShortcut = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Web2Native Studio.lnk'
$startShortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'Web2Native Studio/Web2Native Studio.lnk'
$uninstallEntry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{89A3F45C-55E1-4BF7-BCE0-0CF5638153A7}_is1'
if ((Test-Path -LiteralPath $desktopShortcut) -or (Test-Path -LiteralPath $startShortcut) -or (Test-Path -LiteralPath $uninstallEntry)) {
    throw 'Use a clean Windows build machine without a pre-existing Web2Native installation'
}
$testDir = Join-Path $env:TEMP ("w2n-install-" + [guid]::NewGuid().ToString("N"))
$p = Start-Process -FilePath $setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/TASKS=startmenuicon,desktopicon',('/DIR="' + $testDir + '"')) -Wait -PassThru
if ($p.ExitCode -ne 0) { throw 'Installer smoke install failed' }
try {
    if (!(Test-Path -LiteralPath $desktopShortcut) -or !(Test-Path -LiteralPath $startShortcut)) {
        throw 'Selected shortcuts were not created'
    }
    if ($signing) {
        & .\windows_packaging\sign-owner.ps1 -Mode Verify -File (Join-Path $testDir 'Web2Native.exe') -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
    }
    $p = Start-Process -FilePath (Join-Path $testDir 'Web2Native.exe') -ArgumentList '--self-test' -PassThru
    if (!$p.WaitForExit(120000)) { $p.Kill(); throw 'Installed GUI smoke test timed out' }
    if ($p.ExitCode -ne 0) { throw "Installed GUI smoke test failed: $($p.ExitCode)" }
} finally {
    $p = Start-Process -FilePath (Join-Path $testDir 'unins000.exe') -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART') -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw 'Uninstaller smoke test failed' }
    if ((Test-Path -LiteralPath $desktopShortcut) -or (Test-Path -LiteralPath $startShortcut)) { throw 'Uninstall left test shortcuts behind' }
}
python -m windows_packaging.installer_assets payload $setup
if ($LASTEXITCODE -ne 0) { throw 'Web installer payload pinning failed' }
& $iscc 'windows_packaging/Web2Native-Web.iss'
if ($LASTEXITCODE -ne 0) { throw 'Web installer compilation failed' }
$webSetup = (Resolve-Path 'dist/release/*-WebSetup-x64.exe').Path
if ($signing) {
    & .\windows_packaging\sign-owner.ps1 -Mode Sign -File $webSetup -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
    $env:W2N_AUTHENTICODE = 'owner-signed-verified'
    $env:W2N_SIGNER_THUMBPRINT = $SigningThumbprint.ToUpperInvariant()
}
python -m windows_packaging.prepare_release manifest
if ($LASTEXITCODE -ne 0) { throw 'Release manifest failed' }
python -m windows_packaging.verify_release dist/release
if ($LASTEXITCODE -ne 0) { throw 'Release artifact verification failed' }
Write-Output 'Verified portable EXE, offline installer, installed GUI, selected shortcuts, uninstaller, web installer compilation, and SHA-256 manifest'
