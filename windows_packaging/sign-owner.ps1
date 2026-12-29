# Sign only the exact built product binaries. Requires owner's trusted certificate in CurrentUser\My.
param(
    [Parameter(Mandatory=$true)][ValidateSet('Sign','Verify')][string]$Mode,
    [Parameter(Mandatory=$true)][string]$File,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9A-Fa-f]{40}$')][string]$Thumbprint,
    [Parameter(Mandatory=$true)][string]$SignTool,
    [Parameter(Mandatory=$true)][string]$TimestampUrl
)
$ErrorActionPreference = 'Stop'
$resolved = (Resolve-Path -LiteralPath $File).Path
$tool = (Resolve-Path -LiteralPath $SignTool).Path
if ([IO.Path]::GetFileName($tool) -ine 'signtool.exe') { throw 'Choose Microsoft Windows SDK signtool.exe' }
$uri = [Uri]$TimestampUrl
if (!$uri.IsAbsoluteUri -or $uri.Scheme -ne 'https' -or $uri.UserInfo -or $uri.Fragment) { throw 'Provide a trusted HTTPS RFC3161 timestamp endpoint' }
if ($Mode -eq 'Sign') {
    $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
    if (!$certificate.HasPrivateKey -or $certificate.NotAfter -le [DateTime]::Now) { throw 'Owner certificate is missing its private key or expired' }
    & $tool sign /s My /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $resolved
    if ($LASTEXITCODE -ne 0) { throw 'Authenticode signing failed' }
}
& $tool verify /pa /all /tw $resolved
if ($LASTEXITCODE -ne 0) { throw 'Authenticode verification failed' }
$sig = Get-AuthenticodeSignature -LiteralPath $resolved
if ($sig.Status -ne 'Valid' -or !$sig.SignerCertificate -or $sig.SignerCertificate.Thumbprint -ine $Thumbprint -or !$sig.TimeStamperCertificate) {
    throw 'Expected valid, timestamped owner signature not found'
}
Write-Output ("Verified timestamped Authenticode signature: " + [IO.Path]::GetFileName($resolved))
