import UIKit
import UserNotifications

@main
final class AppDelegate: UIResponder, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    var pushToken: String?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        if AppConfiguration.load()?.features?.ios_push == true && UserDefaults.standard.bool(forKey: "pushConsent") {
            application.registerForRemoteNotifications()
        }
        return true
    }
    func application(_ application: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        guard UserDefaults.standard.bool(forKey: "pushConsent") else { pushToken = nil; return }
        pushToken = deviceToken.map { String(format: "%02x", $0) }.joined()
    }
    func application(_ application: UIApplication, didFailToRegisterForRemoteNotificationsWithError error: Error) { pushToken = nil }
    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        DispatchQueue.main.async {
            if UserDefaults.standard.bool(forKey: "pushConsent"),
               let raw = response.notification.request.content.userInfo["url"] as? String,
               let root = UIApplication.shared.connectedScenes.compactMap({ ($0.delegate as? SceneDelegate)?.window?.rootViewController as? WebViewController }).first {
                root.openLink(URL(string: raw), fromPush: true)
            }
            completionHandler()
        }
    }

    func application(_ application: UIApplication,
                     configurationForConnecting connectingSceneSession: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let configuration = UISceneConfiguration(name: "Default Configuration",
                                                  sessionRole: connectingSceneSession.role)
        configuration.delegateClass = SceneDelegate.self
        return configuration
    }
}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
        if userActivity.activityType == NSUserActivityTypeBrowsingWeb {
            (window?.rootViewController as? WebViewController)?.openLink(userActivity.webpageURL)
        }
    }
    func scene(_ scene: UIScene, willConnectTo session: UISceneSession,
               options connectionOptions: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: scene)
        let root = WebViewController()
        window.rootViewController = root
        self.window = window
        window.makeKeyAndVisible()
        if let activity = connectionOptions.userActivities.first(where: { $0.activityType == NSUserActivityTypeBrowsingWeb }) {
            root.openLink(activity.webpageURL)
        }
        if UserDefaults.standard.bool(forKey: "pushConsent"),
           let raw = connectionOptions.notificationResponse?.notification.request.content.userInfo["url"] as? String {
            root.openLink(URL(string: raw), fromPush: true)
        }
    }
}
