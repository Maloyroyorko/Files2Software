# Device acceptance checklist

No physical device has been tested in the hosted build jobs. Use only an owner-controlled test website and devices with nonproduction data. Test one older supported and one current Android version and iPhone/iPad if targeting iPad. Record exact app version, SHA-256, handset model, OS, date, tester and observed results; do not capture credentials or private data.

| Test | Expected result |
|---|---|
| cold_launch | App installs and launches; correct branding and website, no crashes |
| navigation_tls | Authorized HTTPS navigates; invalid certificate or disallowed link is refused |
| offline_reconnect | Airplane mode shows helpful error; explicit saved text works offline; reconnect reloads |
| file_picker_export | Enabled safe document flow uses OS picker, cancellation safe, file export and sharing confirm |
| privacy_clear | Privacy/account deletion links open approved pages; data clearing removes saved pages and session data as supported |
| accessibility | TalkBack or VoiceOver, font scaling and rotation tested |
| push_deep_links | When enabled, verified app links and owner push delivered in foreground/background; consent revocable; disabled setup unavailable |
| upgrade | Correct owner-signed update retains identity; build number increases |
| branding_screens | Verify logo, app name, selected animations, reduced motion, loading transitions, and farewell Stay action |
| background_resume | Background/resume and repeated navigation stable |

Actual account deletion must be provided by the website owner where required. Validate website-side session deletion and actual data handling; native local-data clearing does not delete accounts. For disabled capabilities record their disabled state and test that state rather than pretending live delivery.

Android: install the owner-built test APK on a test device using the platform's normal installation controls. iOS: use TestFlight or an owner-signed development/test build appropriate for the device. An unsigned simulator bundle or App Store distribution IPA alone is not an installable physical-device test artifact.

Create the evidence record:
```
python -m desktop.core.release_gate template android-device.json
python -m desktop.core.release_gate check android path/to/test.apk android-device.json
```
Fill the schema-2 JSON before running the check: environment must be physical_device, tested_at must be an ISO 8601 timestamp including timezone, and all required results must reflect observations.

The second command verifies all mandatory recorded results are pass and binds them to the exact artifact digest. Repeat for iOS using the tested IPA. It does not authenticate or independently verify human claims. Store the reports privately with screenshots/logs and review with the owner.
