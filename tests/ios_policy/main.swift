import Foundation

let policy = NavigationPolicy(domains: ["example.com", "www.example.com"])
let cases: [(String,Bool)] = [
    ("https://example.com/", true),
    ("https://www.example.com/path", true),
    ("https://example.com:443/", true),
    ("https://EXAMPLE.COM/", true),
    ("http://example.com/", false),
    ("https://example.com:444/", false),
    ("https://example.com.evil.example/", false),
    ("https://evil.example/?q=example.com", false),
    ("https://user@example.com/", false),
    ("file:///example.com", false),
    ("https://example.com./", false),
    ("https://app.example.com/", false),
    ("javascript:alert(1)", false)
]
for (url, expected) in cases {
    if policy.permits(URL(string: url)) != expected {
        fatalError("Navigation policy failed for fixture: " + url)
    }
}
print("Swift navigation policy fixtures passed: \(cases.count)")
