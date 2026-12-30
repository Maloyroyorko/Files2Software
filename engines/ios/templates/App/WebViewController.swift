import UIKit
import WebKit
import UserNotifications

struct MobileFeatures: Decodable {
    let deep_links: Bool
    let sharing: Bool
    let files: Bool
    let offline: Bool
    let ios_push: Bool
    let privacy_url: String?
    let deletion_url: String?
}

struct ScreenConfiguration: Decodable {
    let startup, loading, farewell, show_logo, show_identifier, show_version, animate: Bool
    let startup_style, loading_style, farewell_style, background, foreground: String
    let loading_text, farewell_text, social, app_name, identifier, version: String
    let frames: [String: [[[Double]]]]
}

struct AppConfiguration: Decodable {
    let website_url: String
    let domains: [String]
    let accent: String
    let splash: String
    let dark: Bool
    let features: MobileFeatures?
    let screens: ScreenConfiguration?

    static func load() -> Self? {
        guard let url = Bundle.main.url(forResource: "ProjectConfig", withExtension: "json"),
              let data = try? Data(contentsOf: url)
        else { return nil }
        return try? JSONDecoder().decode(Self.self, from: data)
    }
}

final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, UIDocumentPickerDelegate {
    private var web: WKWebView?
    private var home: URL?
    private var policy = NavigationPolicy(domains: [])
    private let status = UILabel()
    private var failed = false
    private var features: MobileFeatures?
    private var screenConfig: ScreenConfiguration?
    private var startupMessage = ""
    private var screenOverlay: UIView?
    private var screenMode = ""
    private var screenStart = Date().timeIntervalSinceReferenceDate
    private var screenTimeout: DispatchWorkItem?
    private var initialNavigation = true
    private struct SavedPage: Codable { let url: String; let text: String }
    private var exported: URL?
    private var downloading = false
    private let fileTypes = ["application/pdf":"pdf","image/png":"png","image/jpeg":"jpg","text/plain":"txt"]
    private var libraryURL: URL? {
        guard let directory = try? FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true) else { return nil }
        return directory.appendingPathComponent("offline-pages.json")
    }
    private var pages: [SavedPage] {
        guard let url = libraryURL, let data = try? Data(contentsOf: url), data.count <= 8_000_000 else { return [] }
        return (try? JSONDecoder().decode([SavedPage].self, from: data)) ?? []
    }
    private func persist(_ pages: [SavedPage]) {
        guard var url = libraryURL, let data = try? JSONEncoder().encode(pages) else { return }
        do {
            try data.write(to: url, options: [.atomic, .completeFileProtection])
            var values = URLResourceValues(); values.isExcludedFromBackup = true
            try url.setResourceValues(values)
        } catch { notice("Could not save pages") }
    }


    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        status.textAlignment = .center
        status.numberOfLines = 0
        status.font = .preferredFont(forTextStyle: .footnote)
        status.adjustsFontForContentSizeCategory = true

        guard let config = AppConfiguration.load(),
              let url = URL(string: config.website_url),
              !config.domains.isEmpty, config.domains.count <= 10
        else { showUnavailable(); return }
        policy = NavigationPolicy(domains: Set(config.domains))
        guard policy.permits(url) else { showUnavailable(); return }
        home = url
        features = config.features
        screenConfig = config.screens
        startupMessage = config.splash
        overrideUserInterfaceStyle = config.dark ? .dark : .light

        let settings = WKWebViewConfiguration()
        settings.preferences.isFraudulentWebsiteWarningEnabled = true
        settings.websiteDataStore = .default()
        settings.preferences.javaScriptCanOpenWindowsAutomatically = false
        settings.defaultWebpagePreferences.allowsContentJavaScript = true
        settings.limitsNavigationsToAppBoundDomains = true
        settings.allowsInlineMediaPlayback = true
        settings.mediaTypesRequiringUserActionForPlayback = .all
        let browser = WKWebView(frame: .zero, configuration: settings)
        browser.navigationDelegate = self
        browser.uiDelegate = self
        browser.allowsLinkPreview = false
        if #available(iOS 16.4, *) { browser.isInspectable = false }
        web = browser

        let toolbar = UIStackView(arrangedSubviews: [
            button("Back", #selector(goBack)), button("Home", #selector(goHome)),
            button("Refresh", #selector(refresh)), button("More", #selector(nativeMenu))
        ])
        toolbar.axis = .horizontal
        toolbar.distribution = .fillEqually
        toolbar.backgroundColor = color(config.accent)
        let accent = color(config.accent)
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        accent.getRed(&r, green: &g, blue: &b, alpha: &a)
        func linear(_ c: CGFloat) -> CGFloat { c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
        let luminance = 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)
        for case let control as UIButton in toolbar.arrangedSubviews {
            control.setTitleColor(luminance > 0.179 ? .black : .white, for: .normal)
        }

        toolbar.heightAnchor.constraint(greaterThanOrEqualToConstant: 48).isActive = true
        let stack = UIStackView(arrangedSubviews: [toolbar, status, browser])
        stack.axis = .vertical
        stack.spacing = 4
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        status.setContentHuggingPriority(.required, for: .vertical)
        status.text = config.splash
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            stack.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            stack.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor),
            stack.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor)
        ])
        if screenConfig?.startup == true { showScreen("startup") }
        else if screenConfig?.loading == true { showScreen("loading") }
        browser.load(URLRequest(url: url))
    }

    private func clearScreen() {
        screenTimeout?.cancel(); screenTimeout = nil
        screenOverlay?.removeFromSuperview(); screenOverlay = nil
        screenMode = ""
    }
    private func finishLoading() {
        if screenMode == "startup" {
            screenTimeout?.cancel()
            let timeout = DispatchWorkItem { [weak self] in self?.hideLoading() }
            screenTimeout = timeout
            DispatchQueue.main.asyncAfter(deadline: .now() + min(0.65,max(0,0.65 - (Date().timeIntervalSinceReferenceDate - screenStart))), execute: timeout)
        } else { hideLoading() }
    }
    private func hideLoading() {
        if screenMode != "farewell" { clearScreen() }
    }
    private func showScreen(_ mode: String) {
        guard let design = screenConfig,
              mode == "startup" && design.startup || mode == "loading" && design.loading || mode == "farewell" && design.farewell,
              screenMode != "farewell" else { return }
        clearScreen()
        screenMode = mode
        screenStart = Date().timeIntervalSinceReferenceDate
        let overlay = UIScrollView()
        overlay.backgroundColor = color(design.background)
        overlay.translatesAutoresizingMaskIntoConstraints = false
        overlay.accessibilityViewIsModal = true
        let stack = UIStackView()
        stack.axis = .vertical; stack.alignment = .center; stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        overlay.addSubview(stack)
        view.addSubview(overlay)
        NSLayoutConstraint.activate([
            overlay.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            overlay.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            overlay.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor),
            overlay.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor),
            stack.leadingAnchor.constraint(equalTo: overlay.contentLayoutGuide.leadingAnchor, constant: 24),
            stack.trailingAnchor.constraint(equalTo: overlay.contentLayoutGuide.trailingAnchor, constant: -24),
            stack.widthAnchor.constraint(equalTo: overlay.frameLayoutGuide.widthAnchor, constant: -48),
            stack.topAnchor.constraint(equalTo: overlay.contentLayoutGuide.topAnchor, constant: 24),
            stack.bottomAnchor.constraint(equalTo: overlay.contentLayoutGuide.bottomAnchor, constant: -24)
        ])
        let ink = color(design.foreground)
        func label(_ text: String, _ style: UIFont.TextStyle) {
            guard !text.isEmpty else { return }
            let item = UILabel()
            item.text = text; item.textColor = ink; item.textAlignment = .center
            item.font = .preferredFont(forTextStyle: style); item.adjustsFontForContentSizeCategory = true
            item.numberOfLines = 0
            stack.addArrangedSubview(item)
            item.widthAnchor.constraint(lessThanOrEqualTo: stack.widthAnchor).isActive = true
        }
        if design.show_logo, let photo = UIImage(named: "BrandLogo") {
            let logo = UIImageView(image: photo); logo.contentMode = .scaleAspectFit
            logo.accessibilityLabel = "App logo"; logo.isAccessibilityElement = true
            stack.addArrangedSubview(logo)
            logo.widthAnchor.constraint(equalToConstant: 80).isActive = true
            logo.heightAnchor.constraint(equalToConstant: 80).isActive = true
        }
        label(design.app_name, .title2)
        label(mode == "startup" ? startupMessage : mode == "farewell" ? design.farewell_text : design.loading_text, .body)
        let style = mode == "startup" ? design.startup_style : mode == "farewell" ? design.farewell_style : design.loading_style
        if let frames = design.frames[style], frames.count == 24 {
            let animator = BrandAnimation(frames: frames, ink: ink, motion: design.animate && !UIAccessibility.isReduceMotionEnabled)
            stack.addArrangedSubview(animator)
            animator.widthAnchor.constraint(equalToConstant: 100).isActive = true
            animator.heightAnchor.constraint(equalToConstant: 100).isActive = true
        }
        if design.show_identifier { label(design.identifier, .footnote) }
        if design.show_version { label(design.version, .footnote) }
        label(design.social, .caption1)
        let button = UIButton(type: .system)
        button.setTitle(mode == "farewell" ? "Continue using app" : "Continue", for: .normal)
        button.setTitleColor(ink, for: .normal)
        button.heightAnchor.constraint(greaterThanOrEqualToConstant: 48).isActive = true
        button.addAction(UIAction { [weak self] _ in self?.clearScreen() }, for: .touchUpInside)
        stack.addArrangedSubview(button)
        if mode == "farewell" { label("Use your device’s Home gesture to leave the app.", .footnote) }
        screenOverlay = overlay
        if mode != "farewell" {
            let timeout = DispatchWorkItem { [weak self] in self?.hideLoading() }
            screenTimeout = timeout
            DispatchQueue.main.asyncAfter(deadline: .now() + 6, execute: timeout)
        }
    }
    private func showUnavailable() {
        status.text = "Invalid app configuration"
        status.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(status)
        NSLayoutConstraint.activate([status.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            status.centerYAnchor.constraint(equalTo: view.centerYAnchor)])
    }

    private func color(_ value: String) -> UIColor {
        guard let n = UInt32(value.dropFirst(), radix: 16) else { return .darkGray }
        return UIColor(red: CGFloat((n >> 16) & 255) / 255,
                       green: CGFloat((n >> 8) & 255) / 255,
                       blue: CGFloat(n & 255) / 255, alpha: 1)
    }

    private func button(_ title: String, _ action: Selector) -> UIButton {
        let button = UIButton(type: .system)
        button.setTitle(title, for: .normal)
        button.setTitleColor(.white, for: .normal)
        button.accessibilityLabel = title
        button.titleLabel?.font = .preferredFont(forTextStyle: .body)
        button.titleLabel?.adjustsFontForContentSizeCategory = true
        button.titleLabel?.adjustsFontSizeToFitWidth = true
        button.heightAnchor.constraint(greaterThanOrEqualToConstant: 48).isActive = true
        button.addTarget(self, action: action, for: .touchUpInside)
        return button
    }

    @objc private func goBack() { if web?.canGoBack == true { web?.goBack() } }
    @objc private func goHome() {
        if let home = home, policy.permits(home) { web?.load(URLRequest(url: home)) }
    }
    @objc private func refresh() { web?.reload() }

    func openLink(_ url: URL?, fromPush: Bool = false) {
        loadViewIfNeeded()
        guard (fromPush ? features?.ios_push : features?.deep_links) == true,
              let url = url, url.absoluteString.count <= 2048, policy.permits(url) else { return }
        web?.load(URLRequest(url: url))
    }

    private func safePage() -> URL? {
        guard !failed, let url = web?.url, policy.permits(url), url.absoluteString.count <= 2048,
              var parts = URLComponents(url: url, resolvingAgainstBaseURL: false) else { return nil }
        parts.query = nil; parts.fragment = nil
        return parts.url
    }
    private func notice(_ message: String) {
        let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default))
        present(alert, animated: true)
    }
    private func confirm(_ message: String, _ action: @escaping () -> Void) {
        let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel))
        alert.addAction(UIAlertAction(title: "Continue", style: .default) { _ in action() })
        present(alert, animated: true)
    }
    private func options(_ title: String, _ choices: [(String, () -> Void)]) {
        let alert = UIAlertController(title: title, message: nil, preferredStyle: .actionSheet)
        for (label, action) in choices { alert.addAction(UIAlertAction(title: label, style: .default) { _ in action() }) }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel))
        alert.popoverPresentationController?.sourceView = view
        alert.popoverPresentationController?.sourceRect = CGRect(x: view.bounds.midX, y: 60, width: 1, height: 1)
        present(alert, animated: true)
    }
    @objc private func nativeMenu() {
        var choices: [(String, () -> Void)] = []
        for (label, raw) in [("Privacy policy", features?.privacy_url), ("Account deletion", features?.deletion_url)] {
            if let raw = raw, let url = URL(string: raw), policy.permits(url) {
                choices.append((label, { [weak self] in self?.web?.load(URLRequest(url: url)) }))
            }
        }
        if screenConfig?.farewell == true { choices.append(("Farewell", { [weak self] in self?.showScreen("farewell") })) }
        choices.append(("Clear local browsing data", { [weak self] in self?.clearLocalData() }))
        if features?.sharing == true { choices.append(("Share page link", { [weak self] in
            guard let self = self, let url = self.safePage() else { return }
            let share = UIActivityViewController(activityItems: [url], applicationActivities: nil)
            share.popoverPresentationController?.sourceView = self.view
            share.popoverPresentationController?.sourceRect = CGRect(x: self.view.bounds.midX, y: 60, width: 1, height: 1)
            self.present(share, animated: true)
        })) }
        if features?.offline == true {
            choices.append(("Save bookmark", { [weak self] in self?.savePage(offline: false) }))
            choices.append(("Save offline text", { [weak self] in self?.savePage(offline: true) }))
            choices.append(("Saved pages", { [weak self] in self?.showSaved() }))
        }
        if features?.files == true { choices.append(("Export page text", { [weak self] in
            self?.capture { [weak self] text in self?.exportText(text) }
        })) }
        if features?.ios_push == true { choices.append(("Notifications", { [weak self] in self?.pushMenu() })) }
        options("Native tools", choices)
    }
    private func clearLocalData() {
        confirm("Remove cookies, local browsing history, web storage and saved pages? You may be signed out. This does not delete your online account or exported files.") { [weak self] in
            guard let self = self else { return }
            self.web?.stopLoading()
            self.persist([])
            self.cleanupExport()
            let store = WKWebsiteDataStore.default()
            store.removeData(ofTypes: WKWebsiteDataStore.allWebsiteDataTypes(), modifiedSince: .distantPast) {
                DispatchQueue.main.async {
                    // Recreate the controller to discard the back/forward list and old web view.
                    guard let window = self.view.window else { return }
                    window.rootViewController = WebViewController()
                }
            }
        }
    }
    private func capture(_ callback: @escaping (String) -> Void) {
        guard safePage() != nil, let page = web?.url else { return }
        confirm("Save or export visible page text? It may contain sensitive information. Only continue if appropriate.") { [weak self] in
            guard let self = self, self.safePage() != nil, self.web?.url == page else { return }
            self.web?.evaluateJavaScript("(document.body?.innerText || '').slice(0,100000)") { [weak self] value, error in
                guard self?.safePage() != nil, self?.web?.url == page, error == nil, let value = value as? String else { return }
                callback(String(value.prefix(100000)))
            }
        }
    }
    private func savePage(offline: Bool) {
        guard let page = safePage() else { return }
        let save: (String) -> Void = { [weak self] text in
            guard let self = self else { return }
            var records = self.pages
            guard records.count < 50, !offline || records.filter({ !$0.text.isEmpty }).count < 10 else { self.notice("Saved page limit reached. Delete old entries."); return }
            records.append(SavedPage(url: page.absoluteString, text: text)); self.persist(records)
        }
        if offline { capture(save) }
        else { confirm("Save this page address on this device?") { save("") } }
    }
    private func showSaved() {
        var choices: [(String, () -> Void)] = pages.enumerated().map { index, page in
            (page.url, { [weak self] in self?.showPage(index) })
        }
        choices.append(("Clear all", { [weak self] in self?.confirm("Delete all saved pages?") { self?.persist([]) } }))
        options("Saved pages", choices)
    }
    private func showPage(_ index: Int) {
        let records = pages
        guard records.indices.contains(index) else { return }
        let row = records[index]
        var choices: [(String, () -> Void)] = [("Open online", { [weak self] in
            guard let self = self, let url = URL(string: row.url), self.policy.permits(url) else { return }
            self.web?.load(URLRequest(url: url))
        })]
        if !row.text.isEmpty {
            choices.append(("Read offline", { [weak self] in
                let reader = UIViewController(); reader.view.backgroundColor = .systemBackground
                let text = UITextView(); text.isEditable = false; text.text = row.text
                text.font = .preferredFont(forTextStyle: .body); text.adjustsFontForContentSizeCategory = true
                reader.view = text; reader.title = "Offline text"
                let nav = UINavigationController(rootViewController: reader)
                reader.navigationItem.rightBarButtonItem = UIBarButtonItem(systemItem: .close, primaryAction: UIAction { _ in nav.dismiss(animated: true) })
                self?.present(nav, animated: true)
            }))
            if features?.files == true { choices.append(("Export text", { [weak self] in self?.exportText(row.text) })) }
        }
        choices.append(("Delete", { [weak self] in var updated = records; updated.remove(at: index); self?.persist(updated) }))
        options(row.url, choices)
    }
    private func download(_ url: URL) {
        guard !downloading, exported == nil, policy.permits(url), url.absoluteString.count <= 2048 else { return }
        downloading = true
        let config = URLSessionConfiguration.ephemeral
        config.httpShouldSetCookies = false; config.httpCookieStorage = nil; config.urlCredentialStorage = nil
        config.timeoutIntervalForRequest = 10; config.timeoutIntervalForResource = 30
        let session = URLSession(configuration: config, delegate: NoRedirect(), delegateQueue: nil)
        Task { @MainActor in
            defer { downloading = false; session.invalidateAndCancel() }
            do {
                var request = URLRequest(url: url); request.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
                let (bytes, response) = try await session.bytes(for: request)
                guard let response = response as? HTTPURLResponse, response.statusCode == 200,
                      policy.permits(response.url), response.expectedContentLength <= 10_485_760,
                      let mime = response.mimeType, let ext = fileTypes[mime] else { notice("Download blocked"); return }
                var data = Data()
                for try await byte in bytes {
                    guard data.count < 10_485_760 else { notice("File exceeds 10 MiB"); return }
                    data.append(byte)
                }
                exportData(data, name: "download." + ext)
            } catch { notice("Download failed") }
        }
    }
    private func exportText(_ text: String) { exportData(Data(text.utf8), name: "page.txt") }
    private func exportData(_ data: Data, name: String) {
        if let old = exported { try? FileManager.default.removeItem(at: old.deletingLastPathComponent()) }
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        let file = folder.appendingPathComponent(name)
        do {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try data.write(to: file, options: [.atomic, .completeFileProtection])
            exported = file
            let picker = UIDocumentPickerViewController(forExporting: [file], asCopy: true)
            picker.delegate = self
            present(picker, animated: true)
        } catch { try? FileManager.default.removeItem(at: folder); notice("Export failed") }
    }
    private func pushMenu() {
        let enabled = UserDefaults.standard.bool(forKey: "pushConsent")
        if !enabled {
            confirm("Enable owner notifications? Registration sends a device token to Apple.") {
                UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .badge, .sound]) { granted, _ in
                    DispatchQueue.main.async {
                        if granted { UserDefaults.standard.set(true, forKey: "pushConsent"); UIApplication.shared.registerForRemoteNotifications() }
                        else { self.notice("Notifications not permitted") }
                    }
                }
            }
        } else {
            options("Notifications", [("Copy registration token", { [weak self] in
                if let token = (UIApplication.shared.delegate as? AppDelegate)?.pushToken {
                    UIPasteboard.general.setItems([["public.utf8-plain-text": token]], options: [.localOnly: true, .expirationDate: Date().addingTimeInterval(120)])
                    self?.notice("Token copied. Share only with your app administrator.")
                } else { UIApplication.shared.registerForRemoteNotifications(); self?.notice("Token not yet available. Try again shortly.") }
            }), ("Disable notifications", {
                UserDefaults.standard.set(false, forKey: "pushConsent")
                UIApplication.shared.unregisterForRemoteNotifications()
                (UIApplication.shared.delegate as? AppDelegate)?.pushToken = nil
                UNUserNotificationCenter.current().removeAllDeliveredNotifications()
                UNUserNotificationCenter.current().removeAllDeliveredNotifications()
            })])
        }
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        // Deny new windows, non-HTTPS URLs and unverified hosts in all frame navigations.
        guard navigationAction.targetFrame != nil, policy.permits(navigationAction.request.url) else {
            hideLoading()
            status.text = "Navigation blocked by domain policy"
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if navigationResponse.isForMainFrame, features?.files == true,
           let response = navigationResponse.response as? HTTPURLResponse,
           let url = response.url, policy.permits(url), let mime = response.mimeType, fileTypes[mime] != nil,
           !navigationResponse.canShowMIMEType || response.value(forHTTPHeaderField: "Content-Disposition")?.lowercased().hasPrefix("attachment") == true {
            decisionHandler(.cancel)
            confirm("Download a public file? No website session cookies will be sent.") { [weak self] in self?.download(url) }
            return
        }
        guard policy.permits(navigationResponse.response.url), navigationResponse.canShowMIMEType else {
            hideLoading()
            status.text = "Response blocked by domain policy"
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        failed = false
        status.text = "Loading…"
        if initialNavigation { initialNavigation = false } else { showScreen("loading") }
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        if failed { hideLoading() } else { finishLoading(); status.text = "" }
    }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        failed = true
        hideLoading()
        status.text = "Page unavailable. Check your connection and retry."
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        failed = true
        hideLoading()
        status.text = "Page unavailable. Check your connection and retry."
    }
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        failed = true
        hideLoading()
        status.text = "Web content stopped. Tap Refresh to retry."
    }
    // No custom server-trust handling, script message handlers or file loading.
    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        decisionHandler(.deny)
    }
}

extension WebViewController {
    private func cleanupExport() {
        if let file = exported { try? FileManager.default.removeItem(at: file.deletingLastPathComponent()) }
        exported = nil
    }
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) { cleanupExport() }
    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { cleanupExport() }
}

private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

private final class BrandAnimation: UIView {
    private let frames: [[[Double]]]
    private let ink: UIColor
    private let motion: Bool
    private var index = 0
    private var timer: Timer?
    init(frames: [[[Double]]], ink: UIColor, motion: Bool) {
        self.frames = frames; self.ink = ink; self.motion = motion
        super.init(frame: .zero)
        backgroundColor = .clear; isAccessibilityElement = false
    }
    required init?(coder: NSCoder) { return nil }
    override func didMoveToWindow() {
        super.didMoveToWindow()
        timer?.invalidate(); timer = nil
        if window != nil && motion {
            timer = Timer.scheduledTimer(withTimeInterval: 0.083, repeats: true) { [weak self] _ in
                guard let self = self else { return }
                self.index = (self.index + 1) % 24; self.setNeedsDisplay()
            }
        }
    }
    deinit { timer?.invalidate() }
    override func draw(_ rect: CGRect) {
        guard let context = UIGraphicsGetCurrentContext(), frames.indices.contains(index) else { return }
        let scale = min(bounds.width, bounds.height) / 100
        for item in frames[index].prefix(16) {
            guard item.count == 6, item.allSatisfy({ $0.isFinite }),
                  item[1...4].allSatisfy({ (0...100).contains($0) }) else { continue }
            context.setFillColor(ink.withAlphaComponent(CGFloat(max(0,min(1,item[5])))).cgColor)
            let bounds = CGRect(x: CGFloat(item[1])*scale, y: CGFloat(item[2])*scale,
                                width: CGFloat(item[3])*scale, height: CGFloat(item[4])*scale)
            if item[0] == 0 { context.fillEllipse(in: bounds) } else { context.fill(bounds) }
        }
    }
}
