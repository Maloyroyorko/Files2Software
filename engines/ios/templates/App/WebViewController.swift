import UIKit
import WebKit

private struct AppConfiguration: Decodable {
    let website_url: String
    let domains: [String]
    let accent: String
    let splash: String
    let dark: Bool

    static func load() -> Self? {
        guard let url = Bundle.main.url(forResource: "ProjectConfig", withExtension: "json"),
              let data = try? Data(contentsOf: url)
        else { return nil }
        return try? JSONDecoder().decode(Self.self, from: data)
    }
}

final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private var web: WKWebView?
    private var home: URL?
    private var policy = NavigationPolicy(domains: [])
    private let status = UILabel()
    private var failed = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground
        status.textAlignment = .center
        status.numberOfLines = 0
        status.font = .preferredFont(forTextStyle: .footnote)

        guard let config = AppConfiguration.load(),
              let url = URL(string: config.website_url),
              !config.domains.isEmpty, config.domains.count <= 10
        else { showUnavailable(); return }
        policy = NavigationPolicy(domains: Set(config.domains))
        guard policy.permits(url) else { showUnavailable(); return }
        home = url
        overrideUserInterfaceStyle = config.dark ? .dark : .light

        let settings = WKWebViewConfiguration()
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
            button("Refresh", #selector(refresh))
        ])
        toolbar.axis = .horizontal
        toolbar.distribution = .fillEqually
        toolbar.backgroundColor = color(config.accent)
        toolbar.tintColor = .white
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
        browser.load(URLRequest(url: url))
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
        button.addTarget(self, action: action, for: .touchUpInside)
        return button
    }

    @objc private func goBack() { if web?.canGoBack == true { web?.goBack() } }
    @objc private func goHome() {
        if let home = home, policy.permits(home) { web?.load(URLRequest(url: home)) }
    }
    @objc private func refresh() { web?.reload() }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        // Deny new windows, non-HTTPS URLs and unverified hosts in all frame navigations.
        guard navigationAction.targetFrame != nil, policy.permits(navigationAction.request.url) else {
            status.text = "Navigation blocked by domain policy"
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        guard policy.permits(navigationResponse.response.url), navigationResponse.canShowMIMEType else {
            status.text = "Response blocked by domain policy"
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        failed = false
        status.text = "Loading…"
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        if !failed { status.text = "" }
    }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        failed = true
        status.text = "Page unavailable. Check your connection and retry."
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        failed = true
        status.text = "Page unavailable. Check your connection and retry."
    }
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        failed = true
        status.text = "Web content stopped. Tap Refresh to retry."
    }
    // No custom server-trust handling, script message handlers or file loading.
    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        decisionHandler(.deny)
    }
}
