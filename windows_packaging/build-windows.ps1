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
$setup = (Resolve-Path 'dist/release/*Setup-x64.exe').Path
if ($signing) {
    & .\windows_packaging\sign-owner.ps1 -Mode Sign -File $setup -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
}
$testDir = Join-Path $env:TEMP ("w2n-install-" + [guid]::NewGuid().ToString("N"))
$p = Start-Process -FilePath $setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/DIR="' + $testDir + '"')) -Wait -PassThru
if ($p.ExitCode -ne 0) { throw 'Installer smoke install failed' }
try {
    if ($signing) {
        & .\windows_packaging\sign-owner.ps1 -Mode Verify -File (Join-Path $testDir 'Web2Native.exe') -Thumbprint $SigningThumbprint -SignTool $SignTool -TimestampUrl $TimestampUrl
    }
    $p = Start-Process -FilePath (Join-Path $testDir 'Web2Native.exe') -ArgumentList '--self-test' -PassThru
    if (!$p.WaitForExit(120000)) { $p.Kill(); throw 'Installed GUI smoke test timed out' }
    if ($p.ExitCode -ne 0) { throw "Installed GUI smoke test failed: $($p.ExitCode)" }
} finally {
    $p = Start-Process -FilePath (Join-Path $testDir 'unins000.exe') -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART') -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw 'Uninstaller smoke test failed' }
}
if ($signing) {
    $env:W2N_AUTHENTICODE = 'owner-signed-verified'
    $env:W2N_SIGNER_THUMBPRINT = $SigningThumbprint.ToUpperInvariant()
}
python -m windows_packaging.prepare_release manifest
if ($LASTEXITCODE -ne 0) { throw 'Release manifest failed' }
python -m windows_packaging.verify_release dist/release
if ($LASTEXITCODE -ne 0) { throw 'Release artifact verification failed' }
Write-Output 'Verified portable EXE, installer, installed GUI, uninstaller, and SHA-256 manifest'
