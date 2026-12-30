# Opening, loading and farewell screens

In the desktop editor, configure the app name, package/bundle identifiers and icon, then select **Loading & farewell screen designer** under Branding.

Choose independently whether to show an opening screen, a page-loading screen, and a farewell screen. Select a style for each and preview it with the Android or iOS identity. Customize the opening/loading/farewell text, background and foreground, logo visibility, social handles or credit, package/bundle identifier and version. Social handles are plain text; no external social pages are loaded.

## Animation presets

Orbit, Pulse, Wave, Bounce, Equalizer, Progress, Ripple, Comet, Grid, Sweep, Steps, Heartbeat, Diamond, Shimmer and Minimal.

All styles use the same finite, locally generated geometry data in the desktop preview, Android Canvas and iOS Core Graphics. Progress is decorative, not a measured network percentage. Disable motion for a static display. The native screens also honor the platform's reduced-motion or disabled-animator setting.

Select **OK**, save the project, and verify the domains before building. Opening and loading screens are native overlays after application startup, not replacements for the platform-controlled system launch screen. They can be dismissed immediately with Continue; successful fast opening loads show a brief animation, and loading overlays automatically disappear on completion, errors or a six-second timeout. They do not block a failed TLS connection or weaken navigation policy.

On Android, the optional farewell screen offers Stay or Close app from the native menu or the root back action. On iOS, the optional Farewell item displays the branded screen with a Continue action; iOS app termination remains under system/user control. No app attempts to intercept an OS force-close.

## Security and accessibility

Colors are validated and must provide at least 4.5:1 text contrast. Text is bounded printable data, not HTML or native source. Logos use the existing bounded PNG/JPEG normalization, and no remote animation assets or new SDK dependencies are introduced. The animation is decorative, controls remain accessible, and output data is stored locally in the project and included in the generated package. Do not include private information or credentials in the social/credit field.

Test the actual generated app with the selected branding, screen reader, reduced-motion setting, slow/no network and navigation errors before distribution.
