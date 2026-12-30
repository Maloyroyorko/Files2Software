# Release verification and owner checklist

Credit: Maloy Roy Orko | Web Security Insights.

## Automated acceptance
CI completes native compile fixtures before runtime checks. The Android AVD is isolated in a temporary directory and simulator startup is bounded. CI boots a dedicated Android emulator, installs the synthetic owner-fixture APK, checks the four native toolbar controls and launch/resume, then uninstalls it. The iOS job creates a fresh simulator on the hosted Intel macOS runner, installs a temporary ad-hoc-signed simulator fixture, launches and terminates it twice, and removes it. These tests use only synthetic fixture configuration, not an owner's website or credentials. Neither virtual test is physical-device acceptance.

The Windows build records the exact installed Python package versions, then audits that inventory in an isolated environment using pip-audit. The report is uploaded even when the audit fails; a skipped, failed, or unavailable audit does not qualify as release approval. Native Qt and platform advisories require separate review.

The Windows job verifies installation/uninstallation, dependencies with pip check, portable ZIP bytes, internal file SHA-256 inventory and presence of the license notices/inventory. It deliberately reports that owner license review is pending. The build environment inventory includes build-only packages, so it is not an exact dependency SBOM. The hash index lists actual packaged files without assigning a license to each file. The owner should reconcile runtime binaries, actual Qt modules, license text, applicable source/corresponding-source obligations, and third-party notices before publication. See https://doc.qt.io/qtforpython-6/licenses.html.

## Owner-controlled Authenticode
Use an owner Windows machine with the official Windows SDK, a trusted code-signing certificate and its private key available in CurrentUser\My, and a trusted HTTPS RFC3161 timestamp endpoint. Do not send passwords or private keys to this repository or chat.

From the repository root, use the existing build prerequisites and run:
```powershell
.\windows_packaging\build-windows.ps1 -SigningThumbprint "YOUR_40_HEX_CERT_THUMBPRINT" -SignTool "C:\path\to\signtool.exe" -TimestampUrl "https://your-trusted-timestamp-service"
```
Replace placeholders with the actual owner certificate thumbprint, official SDK SignTool path and certificate provider's timestamp service. The script signs the main EXE before archiving it, signs the installer after compilation, validates both signatures and the installed EXE, then generates fresh hashes. It does not sign third-party DLLs or the generated uninstaller. The manifest is build-reported signing status; independently run SignTool verify and verify signer identity before redistribution. The unsigned hosted workflow is unchanged in principle and never produces a trusted production signature.

Microsoft documentation: https://learn.microsoft.com/dotnet/framework/tools/signtool-exe

## Physical acceptance and stable release
Follow device-test-matrix.md on real owner-controlled Android and iOS test devices. Use your existing Apple distribution credentials locally with the Mac runner documented in README.md; an ad-hoc simulator signature does not qualify. Do not manufacture physical evidence, store approval or a trusted code signature. The stable gate remains fail-closed.

The explicit commit marker [draft-rc] requests a draft prerelease only if all CI jobs pass. The draft permits owner review without public publication or stable claims. A later owner may publish it after applicable distribution review. Do not modify an existing release tag or automatically publish to stores.

RC9 adds the web setup executable, signed separately if owner signing is enabled. Publish its exact matching offline setup asset together with it only after release approval. Replacing the offline EXE changes its hash and requires rebuilding and re-signing the web installer. A live public-asset download test remains an acceptance item.
