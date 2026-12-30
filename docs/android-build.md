# Android build and signing
Credit: Maloy Roy Orko | Web Security Insights.

## Toolchain
Discover from JAVA_HOME, ANDROID_HOME/ANDROID_SDK_ROOT and PATH or select explicit local tool paths.
Require JDK 17, Gradle 8.11.1, Android platform 36, build-tools 36.0.0 and command-line tools.
The dependency manager installs only the required SDK packages after the operator confirms; it does not accept licenses silently, download arbitrary binaries or auto-install JDK/Gradle. Bootstrap trusted JDK and Gradle manually, then check the configured tools.

## Build
The manager creates a fresh isolated source directory from the bundled template and current verified project. No imported Gradle project is executed. Debug mode builds and validates the APK; release mode compiles an unsigned APK and AAB then signs both with the supplied owner key. No artifacts are published into the requested directory unless all expected signature checks pass. Outputs include SHA-256 hashes and the public certificate SHA-256. Build steps have timeouts; tool error messages omit raw logs and credentials. No distribution or store approval is implied.

## Signing
Create a new 3072-bit RSA PKCS12 keystore with a 12-character minimum password, or select an existing PKCS12/JKS key and alias. Keytool exports the public certificate for fingerprint inspection. APK signing aligns the package and verifies it with apksigner and zipalign. AAB signing uses jarsigner; a Java verifier reads signed entries, checks every non-signature entry and requires one matching signer certificate. Password fields are masked, removed from the UI on job start and used only in scoped child-process environment variables, not CLI arguments or project/database exports. Python strings cannot be guaranteed securely zeroized and environment variables can be inspected by sufficiently privileged local processes.
The local database binds each package to its first successful release certificate and rejects an incompatible key. This local record cannot verify external Play App Signing history; preserve the original signing identity and backups. Key rotation and direct store uploads are not implemented. Build tools and their configured locations must be trusted.

## Verification
Run Python tests on Windows and Ubuntu; CI additionally generates an ephemeral synthetic fixture key, compiles APK/AAB and checks signatures and hashes through the real build engine. No third-party site is accessed and fixture keys and binaries are deleted after testing. Real device installation, live website behavior, actual store submission and full security audit require separate acceptance.
