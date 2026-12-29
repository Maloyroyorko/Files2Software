package studio.web2native.shell

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.PackageManager
import android.os.Build
import android.net.Uri
import android.widget.Toast
import com.google.firebase.FirebaseApp
import com.google.firebase.FirebaseOptions
import com.google.firebase.messaging.FirebaseMessaging
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import org.json.JSONObject

private fun config(context: Context) = context.assets.open("project.json").bufferedReader().use { JSONObject(it.readText()) }
private fun prefs(context: Context) = context.getSharedPreferences("push_consent", Context.MODE_PRIVATE)
class PushApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        val f = config(this).getJSONObject("features")
        FirebaseApp.initializeApp(this, FirebaseOptions.Builder()
            .setApplicationId(f.getString("firebase_app_id")).setProjectId(f.getString("firebase_project"))
            .setGcmSenderId(f.getString("firebase_sender")).setApiKey(f.getString("firebase_api_key")).build())
    }
}
internal object MobilePush {
    fun menu(activity: Activity) {
        val enabled = prefs(activity).getBoolean("enabled", false)
        AlertDialog.Builder(activity).setTitle("Push notifications")
            .setItems(if (enabled) arrayOf("Copy registration token", "Disable notifications") else arrayOf("Enable notifications")) { _, i ->
                if (!enabled) {
                    AlertDialog.Builder(activity).setMessage("Enable notifications from this app's owner? Registration sends a device token to Firebase.")
                        .setNegativeButton("Cancel", null).setPositiveButton("Enable") { _, _ ->
                            if (Build.VERSION.SDK_INT >= 33 && activity.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                                activity.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 70)
                            else permissionResult(activity)
                        }.show()
                } else if (i == 0) {
                    FirebaseMessaging.getInstance().token.addOnSuccessListener { token ->
                        if (!prefs(activity).getBoolean("enabled", false) || activity.isDestroyed) return@addOnSuccessListener
                        val clipboard = activity.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                        val clip = ClipData.newPlainText("Registration token", token)
                        if (Build.VERSION.SDK_INT >= 24) {
                            clip.description.extras = android.os.PersistableBundle().apply { putBoolean("android.content.extra.IS_SENSITIVE", true) }
                        }
                        clipboard.setPrimaryClip(clip)
                        Toast.makeText(activity, "Token copied. Share only with your app administrator.", Toast.LENGTH_LONG).show()
                    }.addOnFailureListener { Toast.makeText(activity, "Token unavailable", Toast.LENGTH_SHORT).show() }
                } else {
                    prefs(activity).edit().putBoolean("enabled", false).apply()
                    FirebaseMessaging.getInstance().isAutoInitEnabled = false
                    FirebaseMessaging.getInstance().deleteToken()
                    (activity.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).cancelAll()
                }
            }.show()
    }
    fun permissionResult(activity: Activity) {
        if (Build.VERSION.SDK_INT >= 33 && activity.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        prefs(activity).edit().putBoolean("enabled", true).apply()
        FirebaseMessaging.getInstance().isAutoInitEnabled = true
        Toast.makeText(activity, "Notifications enabled", Toast.LENGTH_SHORT).show()
    }
}
class PushService : FirebaseMessagingService() {
    override fun onMessageReceived(message: RemoteMessage) {
        if (!prefs(this).getBoolean("enabled", false)) return
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val data = message.data
        val domains = config(this).getJSONArray("domains")
        val policy = NavigationPolicy((0 until domains.length()).map { domains.getString(it) }.toSet())
        val target = data["url"]?.takeIf { it.length <= 2048 && policy.permits(it) }
        val intent = Intent(this, MainActivity::class.java).apply {
            action = "studio.web2native.PUSH_OPEN"
            if (target != null) this.data = Uri.parse(target)
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pending = PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= 26) manager.createNotificationChannel(NotificationChannel("owner_updates", "Owner updates", NotificationManager.IMPORTANCE_DEFAULT))
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, "owner_updates") else Notification.Builder(this)
        manager.notify(1, builder.setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle((data["title"] ?: "Update").take(80))
            .setContentText((data["body"] ?: "Open the app").take(240))
            .setVisibility(Notification.VISIBILITY_PRIVATE).setAutoCancel(true).setContentIntent(pending).build())
    }
}
