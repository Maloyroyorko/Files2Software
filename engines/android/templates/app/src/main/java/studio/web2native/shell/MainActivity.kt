package studio.web2native.shell

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import org.json.JSONArray
import org.json.JSONTokener
import android.os.Bundle
import android.graphics.Color
import android.net.http.SslError
import android.view.WindowInsets
import android.webkit.*
import android.widget.*
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.net.URL
import javax.net.ssl.HttpsURLConnection

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var status: TextView
    private lateinit var policy: NavigationPolicy
    private lateinit var initialUrl: String
    private var failed = false
    private lateinit var features: JSONObject
    private lateinit var brandScreen: BrandScreen
    private var initialNavigation = true
    private var chooser: ValueCallback<Array<Uri>>? = null
    private var chooserPage: String? = null
    private var chooserTypes: Set<String> = emptySet()
    private var pendingBytes: ByteArray? = null
    private var downloading = false
    private val saved by lazy { getSharedPreferences("native_library", MODE_PRIVATE) }
    private fun enabled(name: String) = features.optBoolean(name)
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()


    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val config = assets.open("project.json").bufferedReader().use { JSONObject(it.readText()) }
        features = config.optJSONObject("features") ?: JSONObject()
        initialUrl = config.getString("website_url")
        val domains = config.getJSONArray("domains")
        policy = NavigationPolicy((0 until domains.length()).map { domains.getString(it) }.toSet())
        val dark = config.getBoolean("dark")
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(if (dark) Color.BLACK else Color.WHITE)
        }
        val toolbar = LinearLayout(this).apply {
            setBackgroundColor(Color.parseColor(config.getString("accent")))
        }
        val back = Button(this).apply { text = "Back"; setOnClickListener { if (web.canGoBack()) web.goBack() } }
        val home = Button(this).apply { text = "Home"; setOnClickListener { web.loadUrl(initialUrl) } }
        val refresh = Button(this).apply { text = "Refresh"; setOnClickListener { web.reload() } }
        val more = Button(this).apply { text = "More"; setOnClickListener { nativeMenu() } }
        listOf(back, home, refresh, more).forEach {
            it.contentDescription = it.text
            it.minHeight = dp(48); it.minWidth = dp(48)
            toolbar.addView(it, LinearLayout.LayoutParams(-2, -2))
        }
        val controls = HorizontalScrollView(this).apply { addView(toolbar); isFillViewport = true }

        status = TextView(this).apply {
            text = config.getString("splash")
            setTextColor(if (dark) Color.WHITE else Color.BLACK)
            setPadding(16, 8, 16, 8)
            accessibilityLiveRegion = android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        web = WebView(this)
        WebView.setWebContentsDebuggingEnabled(false)
        with(web.settings) {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            @Suppress("DEPRECATION")
            allowFileAccessFromFileURLs = false
            @Suppress("DEPRECATION")
            allowUniversalAccessFromFileURLs = false
            saveFormData = false
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            javaScriptCanOpenWindowsAutomatically = false
            setSupportMultipleWindows(false)
            setGeolocationEnabled(false)
            if (android.os.Build.VERSION.SDK_INT >= 26) safeBrowsingEnabled = true
        }
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false)
        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val allowed = policy.permits(request.url.toString())
                if (!allowed && request.isForMainFrame) { brandScreen.hideLoading(); status.text = "Navigation blocked by domain policy" }
                return !allowed
            }
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? {
                if (policy.permits(request.url.toString())) return null
                return WebResourceResponse("text/plain", "UTF-8", 403, "Blocked", emptyMap(), ByteArrayInputStream(byteArrayOf()))
            }
            override fun onSafeBrowsingHit(view: WebView, request: WebResourceRequest, threatType: Int, callback: SafeBrowsingResponse) {
                if (android.os.Build.VERSION.SDK_INT >= 27) callback.backToSafety(true)
            }
            override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                handler.cancel()
                failed = true
                brandScreen.hideLoading()
                status.text = "Secure connection could not be verified"
            }
            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) { failed = true; brandScreen.hideLoading(); status.text = "Page unavailable. Check connection and retry." }
            }
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                chooser?.onReceiveValue(null); chooser = null; chooserPage = null; chooserTypes = emptySet()
                if (!policy.permits(url)) { failed = true; view.stopLoading(); brandScreen.hideLoading(); status.text = "Navigation blocked" }
                else {
                    failed = false; status.text = "Loading…"
                    if (initialNavigation) initialNavigation = false else brandScreen.showLoading("loading")
                }
            }
            override fun onPageFinished(view: WebView, url: String) {
                if (failed) brandScreen.hideLoading() else brandScreen.finishLoading()
                if (policy.permits(url) && !failed) status.text = ""
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) { request.deny() }
            override fun onGeolocationPermissionsShowPrompt(origin: String?, callback: GeolocationPermissions.Callback) { callback.invoke(origin, false, false) }
            override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
                if (!enabled("files") || view.url?.let(policy::permits) != true || params.isCaptureEnabled ||
                    params.mode != FileChooserParams.MODE_OPEN) { callback.onReceiveValue(null); return true }
                chooser?.onReceiveValue(null)
                chooser = callback
                val requested = params.acceptTypes.filter { it.isNotBlank() }
                val allowed = arrayOf("application/pdf", "image/png", "image/jpeg", "text/plain")
                    .filter { mime -> requested.isEmpty() || requested.any { it == "*/*" || it == mime || it == "image/*" && mime.startsWith("image/") } }
                if (allowed.isEmpty()) { chooser = null; callback.onReceiveValue(null); return true }
                chooserPage = view.url; chooserTypes = allowed.toSet()
                try {
                    startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE); type = "*/*"
                        putExtra(Intent.EXTRA_MIME_TYPES, allowed.toTypedArray())
                        putExtra(Intent.EXTRA_ALLOW_MULTIPLE, false)
                    }, 71)
                } catch (_: Exception) { chooser = null; callback.onReceiveValue(null) }
                return true
            }
        }
        web.setDownloadListener { url, _, _, _, _ ->
            if (enabled("files") && url.length <= 2048 && policy.permits(url) && web.url?.let(policy::permits) == true) {
                AlertDialog.Builder(this).setTitle("Download file")
                    .setMessage("Download a public PDF, PNG, JPEG or text file? No website session cookies will be sent.")
                    .setNegativeButton("Cancel", null).setPositiveButton("Download") { _, _ -> download(url) }.show()
            } else status.text = "Download blocked or unavailable"
        }
        root.addView(controls)
        root.addView(status)
        root.addView(web, LinearLayout.LayoutParams(-1, 0, 1f))
        val host = FrameLayout(this).apply { addView(root, FrameLayout.LayoutParams(-1,-1)) }
        brandScreen = BrandScreen(this, config, host)
        setContentView(host)
        host.setOnApplyWindowInsetsListener { view, insets ->
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            } else {
                @Suppress("DEPRECATION")
                view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop, insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            }
            insets
        }
        host.requestApplyInsets()
        if (brandScreen.enabled("startup")) brandScreen.showLoading("startup")
        else brandScreen.showLoading("loading")
        if (policy.permits(initialUrl)) web.loadUrl(link(intent) ?: initialUrl)
        else status.text = "Invalid project URL"
    }
    private fun link(intent: Intent?): String? {
        if (intent == null) return null
        val allowed = intent.action == Intent.ACTION_VIEW && enabled("deep_links") ||
            intent.action == "studio.web2native.PUSH_OPEN" && features.optString("firebase_app_id").isNotEmpty()
        return if (allowed) intent.dataString?.takeIf { it.length <= 2048 && policy.permits(it) } else null
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        link(intent)?.let { web.loadUrl(it) }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 70) MobilePush.permissionResult(this)
    }

    private fun safePage(): String? {
        val url = web.url ?: return null
        if (failed || url.length > 2048 || !policy.permits(url)) return null
        return url.substringBefore('#').substringBefore('?')
    }
    private fun records() = try { JSONArray(saved.getString("records", "[]")) } catch (_: Exception) { JSONArray() }
    private fun nativeMenu() {
        val actions = mutableListOf<Pair<String, () -> Unit>>()
        for ((key, title) in listOf("privacy_url" to "Privacy policy", "deletion_url" to "Account deletion")) {
            val url = features.optString(key)
            if (policy.permits(url)) actions.add(title to { web.loadUrl(url) })
        }
        if (brandScreen.enabled("farewell")) actions.add("Close app" to { brandScreen.farewell() })
        actions.add("Clear local browsing data" to { confirmClear() })
        if (enabled("sharing")) actions.add("Share page link" to { safePage()?.let {
            startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, it) }, "Share link"))
        } ?: Unit })
        if (enabled("offline")) {
            actions.add("Save bookmark" to { savePage(false) })
            actions.add("Save offline text" to { savePage(true) })
            actions.add("Saved pages" to { showSaved() })
        }
        if (enabled("files")) actions.add("Export page text" to { capture { value -> exportText(value) } })
        if (features.optString("firebase_app_id").isNotEmpty()) actions.add("Notifications" to { MobilePush.menu(this) })
        if (actions.isEmpty()) { Toast.makeText(this, "No additional features enabled", Toast.LENGTH_SHORT).show(); return }
        AlertDialog.Builder(this).setTitle("Native tools").setItems(actions.map { it.first }.toTypedArray()) { _, n -> actions[n].second() }.show()
    }
    private fun confirmClear() {
        AlertDialog.Builder(this).setTitle("Clear local browsing data?")
            .setMessage("Remove cookies, saved pages, web storage and local browsing history. You may be signed out. This does not delete an online account or previously exported files.")
            .setNegativeButton("Cancel", null).setPositiveButton("Clear") { _, _ ->
                web.stopLoading()
                chooser?.onReceiveValue(null); chooser = null; chooserPage = null; chooserTypes = emptySet()
                pendingBytes = null
                saved.edit().clear().apply()
                WebStorage.getInstance().deleteAllData()
                web.clearCache(true); web.clearHistory(); web.clearFormData()
                CookieManager.getInstance().removeAllCookies {
                    CookieManager.getInstance().flush()
                    if (!isDestroyed && !isFinishing) web.loadUrl(initialUrl)
                }
            }.show()
    }
    private fun capture(callback: (String) -> Unit) {
        safePage() ?: return
        val page = web.url
        AlertDialog.Builder(this).setMessage("Save or export visible page text? It may contain sensitive information. Only continue if appropriate.")
            .setNegativeButton("Cancel", null).setPositiveButton("Continue") { _, _ ->
                if (safePage() == null || web.url != page) return@setPositiveButton
                web.evaluateJavascript("(document.body?.innerText || '').slice(0,100000)") { json ->
                    if (safePage() != null && web.url == page) {
                        val value = try { JSONTokener(json).nextValue() as? String } catch (_: Exception) { null }
                        if (value != null) callback(value.take(100000))
                    }
                }
            }.show()
    }
    private fun savePage(offline: Boolean) {
        val page = safePage() ?: return
        fun save(text: String) {
            val list = records()
            if (list.length() >= 50 || (offline && (0 until list.length()).count { list.optJSONObject(it)?.optString("text")?.isNotEmpty() == true } >= 10)) {
                Toast.makeText(this, "Saved page limit reached. Delete old entries.", Toast.LENGTH_LONG).show(); return
            }
            list.put(JSONObject().put("url", page).put("text", text))
            saved.edit().putString("records", list.toString()).apply()
            Toast.makeText(this, "Page saved", Toast.LENGTH_SHORT).show()
        }
        if (offline) capture { save(it) } else AlertDialog.Builder(this).setMessage("Save this page address on this device?")
            .setNegativeButton("Cancel", null).setPositiveButton("Save") { _, _ -> save("") }.show()
    }
    private fun showSaved() {
        val list = records()
        if (list.length() == 0) { Toast.makeText(this, "No saved pages", Toast.LENGTH_SHORT).show(); return }
        AlertDialog.Builder(this).setTitle("Saved pages").setItems(Array(list.length()) { list.getJSONObject(it).optString("url") }) { _, index ->
            val row = list.getJSONObject(index)
            val url = row.optString("url")
            val text = row.optString("text")
            val actions = mutableListOf("Open online")
            if (text.isNotEmpty()) actions.add("Read offline")
            if (text.isNotEmpty() && enabled("files")) actions.add("Export text")
            actions.add("Delete")
            AlertDialog.Builder(this).setTitle(url).setItems(actions.toTypedArray()) { _, n ->
                when (actions[n]) {
                    "Open online" -> if (policy.permits(url)) web.loadUrl(url)
                    "Read offline" -> AlertDialog.Builder(this).setTitle("Offline text").setMessage(text).setPositiveButton("Close", null).show()
                    "Export text" -> exportText(text)
                    "Delete" -> { list.remove(index); saved.edit().putString("records", list.toString()).apply() }
                }
            }.show()
        }.setNeutralButton("Clear all") { _, _ ->
            AlertDialog.Builder(this).setMessage("Delete all saved pages?").setNegativeButton("Cancel", null)
                .setPositiveButton("Delete", { _, _ -> saved.edit().remove("records").apply() }).show()
        }.show()
    }
    private val fileTypes = mapOf("application/pdf" to "pdf", "image/png" to "png", "image/jpeg" to "jpg", "text/plain" to "txt")
    private fun download(url: String) {
        if (downloading || pendingBytes != null) return
        downloading = true
        Thread {
            var connection: HttpsURLConnection? = null
            try {
                if (!policy.permits(url)) throw IllegalArgumentException()
                connection = URL(url).openConnection() as HttpsURLConnection
                connection.instanceFollowRedirects = false
                connection.connectTimeout = 10000; connection.readTimeout = 10000
                connection.useCaches = false
                connection.setRequestProperty("Accept-Encoding", "identity")
                val mime = connection.contentType?.substringBefore(';')?.trim()?.lowercase() ?: ""
                val extension = fileTypes[mime] ?: throw IllegalArgumentException()
                if (connection.responseCode != 200 || connection.contentLengthLong > 10485760L) throw IllegalArgumentException()
                val output = ByteArrayOutputStream()
                val deadline = android.os.SystemClock.elapsedRealtime() + 30000
                connection.inputStream.use { input ->
                    val chunk = ByteArray(8192)
                    while (true) {
                        if (android.os.SystemClock.elapsedRealtime() > deadline) throw java.io.IOException()
                        val count = input.read(chunk)
                        if (count < 0) break
                        if (output.size() + count > 10485760) throw java.io.IOException()
                        output.write(chunk, 0, count)
                    }
                }
                runOnUiThread { if (!isFinishing && !isDestroyed) exportBytes(output.toByteArray(), mime, "download.$extension") }
            } catch (_: Exception) {
                runOnUiThread { if (!isDestroyed) status.text = "Download failed or blocked" }
            } finally { connection?.disconnect(); runOnUiThread { downloading = false } }
        }.start()
    }
    private fun exportText(value: String) = exportBytes(value.toByteArray(Charsets.UTF_8), "text/plain", "page.txt")
    private fun exportBytes(value: ByteArray, mime: String, name: String) {
        if (pendingBytes != null) return
        pendingBytes = value
        try { startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE); type = mime; putExtra(Intent.EXTRA_TITLE, name)
        }, 72) } catch (_: Exception) { pendingBytes = null }
    }
    @Deprecated("Activity result API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        val uri = data?.data?.takeIf { resultCode == RESULT_OK && it.scheme == "content" }
        if (requestCode == 71) {
            val callback = chooser; chooser = null
            val sourcePage = chooserPage; chooserPage = null
            val allowedTypes = chooserTypes; chooserTypes = emptySet()
            val valid = try {
                uri != null && sourcePage != null && web.url == sourcePage && web.url?.let(policy::permits) == true &&
                    contentResolver.getType(uri) in allowedTypes &&
                    contentResolver.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use {
                        it.moveToFirst() && !it.isNull(0) && it.getLong(0) in 0..10485760L
                    } == true
            } catch (_: Exception) { false }
            callback?.onReceiveValue(if (valid && uri != null) arrayOf(uri) else null)
        } else if (requestCode == 72) {
            val value = pendingBytes; pendingBytes = null
            if (uri != null && value != null) try {
                contentResolver.openOutputStream(uri)?.use { it.write(value) }
            } catch (_: Exception) { Toast.makeText(this, "Export failed", Toast.LENGTH_SHORT).show() }
        }
    }
    @Deprecated("Legacy back handling")
    override fun onBackPressed() {
        if (::brandScreen.isInitialized && brandScreen.dismissFarewell()) return
        if (::web.isInitialized && web.canGoBack()) web.goBack()
        else if (::brandScreen.isInitialized && brandScreen.enabled("farewell")) brandScreen.farewell()
        else super.onBackPressed()
    }
    override fun onDestroy() {
        if (::brandScreen.isInitialized) brandScreen.clear()
        chooser?.onReceiveValue(null); chooser = null; pendingBytes = null
        if (::web.isInitialized) {
            web.stopLoading()
            (web.parent as? android.view.ViewGroup)?.removeView(web)
            web.destroy()
        }
        super.onDestroy()
    }
}
