package studio.web2native.shell

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.net.http.SslError
import android.view.WindowInsets
import android.webkit.*
import android.widget.*
import org.json.JSONObject
import java.io.ByteArrayInputStream

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var status: TextView
    private lateinit var policy: NavigationPolicy
    private lateinit var initialUrl: String
    private var failed = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val config = assets.open("project.json").bufferedReader().use { JSONObject(it.readText()) }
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
        toolbar.addView(back); toolbar.addView(home); toolbar.addView(refresh)
        status = TextView(this).apply {
            text = config.getString("splash")
            setTextColor(if (dark) Color.WHITE else Color.BLACK)
            setPadding(16, 8, 16, 8)
        }
        web = WebView(this)
        WebView.setWebContentsDebuggingEnabled(false)
        with(web.settings) {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = false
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
                if (!allowed && request.isForMainFrame) status.text = "Navigation blocked by domain policy"
                return !allowed
            }
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? {
                if (policy.permits(request.url.toString())) return null
                return WebResourceResponse("text/plain", "UTF-8", 403, "Blocked", emptyMap(), ByteArrayInputStream(byteArrayOf()))
            }
            override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                handler.cancel()
                failed = true
                status.text = "Secure connection could not be verified"
            }
            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) { failed = true; status.text = "Page unavailable. Check connection and retry." }
            }
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                if (!policy.permits(url)) { view.stopLoading(); status.text = "Navigation blocked" }
                else { failed = false; status.text = "Loading…" }
            }
            override fun onPageFinished(view: WebView, url: String) {
                if (policy.permits(url) && !failed) status.text = ""
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) { request.deny() }
        }
        root.addView(toolbar)
        root.addView(status)
        root.addView(web, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        root.setOnApplyWindowInsetsListener { view, insets ->
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            } else {
                @Suppress("DEPRECATION")
                view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop, insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            }
            insets
        }
        root.requestApplyInsets()
        if (policy.permits(initialUrl)) web.loadUrl(initialUrl)
        else status.text = "Invalid project URL"
    }
    @Deprecated("Legacy back handling")
    override fun onBackPressed() {
        if (::web.isInitialized && web.canGoBack()) web.goBack() else super.onBackPressed()
    }
    override fun onDestroy() {
        if (::web.isInitialized) {
            web.stopLoading()
            (web.parent as? android.view.ViewGroup)?.removeView(web)
            web.destroy()
        }
        super.onDestroy()
    }
}
