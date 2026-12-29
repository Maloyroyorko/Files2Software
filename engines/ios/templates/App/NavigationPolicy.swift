import Foundation

struct NavigationPolicy {
    let domains: Set<String>

    func permits(_ url: URL?) -> Bool {
        guard let url = url,
              let components = URLComponents(url: url, resolvingAgainstBaseURL: false),
              components.scheme?.lowercased() == "https",
              components.user == nil, components.password == nil,
              components.port == nil || components.port == 443,
              let host = components.host?.lowercased(),
              domains.contains(host),
              !url.absoluteString.contains("\\"),
              !url.absoluteString.unicodeScalars.contains(where: { $0.value <= 32 || $0.value == 127 })
        else { return false }
        return true
    }
}
