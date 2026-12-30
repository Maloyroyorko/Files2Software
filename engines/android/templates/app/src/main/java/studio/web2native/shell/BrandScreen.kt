package studio.web2native.shell

import android.app.Activity
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.os.SystemClock
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject

internal class BrandScreen(private val activity: Activity, private val config: JSONObject, private val host: FrameLayout) {
    private val design = config.optJSONObject("screens") ?: JSONObject()
    private var screen: View? = null
    private var mode = ""
    private var shownAt = 0L
    private val dismiss = Runnable { hideLoading() }
    private fun dp(value: Int) = (value * activity.resources.displayMetrics.density).toInt()
    fun enabled(key: String) = design.optBoolean(key)
    private fun color(key: String, fallback: Int) = try { Color.parseColor(design.optString(key)) } catch (_: Exception) { fallback }

    fun showLoading(kind: String) {
        if (mode == "farewell" || !enabled(kind)) return
        show(kind)
        host.removeCallbacks(dismiss)
        host.postDelayed(dismiss, 6000)
    }
    fun finishLoading() {
        if (mode == "startup") {
            host.removeCallbacks(dismiss)
            host.postDelayed(dismiss, (650L - (SystemClock.uptimeMillis() - shownAt)).coerceAtLeast(0L))
        } else hideLoading()
    }
    fun hideLoading() {
        if (mode != "farewell") clear()
    }
    fun farewell() {
        if (!enabled("farewell")) { activity.finish(); return }
        show("farewell")
    }
    fun dismissFarewell(): Boolean {
        if (mode != "farewell") return false
        clear()
        return true
    }
    fun clear() {
        host.removeCallbacks(dismiss)
        screen?.let { host.removeView(it) }
        screen = null
        mode = ""
    }
    private fun show(kind: String) {
        clear()
        mode = kind
        shownAt = SystemClock.uptimeMillis()
        val fg = color("foreground", Color.BLACK)
        val column = LinearLayout(activity).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(24),dp(24),dp(24),dp(24))
        }
        val outer = ScrollView(activity).apply {
            setBackgroundColor(color("background", Color.WHITE))
            isFillViewport = true
            isClickable = true
            addView(column, FrameLayout.LayoutParams(-1,-2))
        }
        fun label(value: String, size: Float) {
            if (value.isBlank()) return
            column.addView(TextView(activity).apply {
                text = value; textSize = size; setTextColor(fg); gravity = Gravity.CENTER
                setPadding(0,dp(6),0,dp(6))
            }, LinearLayout.LayoutParams(-1,-2))
        }
        if (design.optBoolean("show_logo")) column.addView(ImageView(activity).apply {
            setImageResource(R.drawable.app_icon); contentDescription = "App logo"
        }, LinearLayout.LayoutParams(dp(80),dp(80)))
        label(config.optString("app_name", activity.packageName), 23f)
        label(when(kind) {
            "startup" -> config.optString("splash")
            "farewell" -> design.optString("farewell_text")
            else -> design.optString("loading_text")
        }, 16f)
        val frames = design.optJSONObject("frames")?.optJSONArray(design.optString(kind+"_style"))
        if (frames != null && frames.length() == 24) {
            val motion = design.optBoolean("animate") &&
                Settings.Global.getFloat(activity.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) != 0f
            column.addView(FrameAnimation(activity, frames, fg, motion), LinearLayout.LayoutParams(dp(100),dp(100)))
        }
        if (design.optBoolean("show_identifier")) label(activity.packageName, 12f)
        if (design.optBoolean("show_version")) label(design.optString("version"), 12f)
        label(design.optString("social"), 13f)
        if (kind == "farewell") {
            column.addView(Button(activity).apply { text = "Stay"; setOnClickListener { clear() } })
            column.addView(Button(activity).apply { text = "Close app"; setOnClickListener { clear(); activity.finish() } })
        } else {
            column.addView(Button(activity).apply { text = "Continue"; setOnClickListener { hideLoading() } })
        }
        screen = outer
        host.addView(outer, FrameLayout.LayoutParams(-1,-1))
    }
}

private class FrameAnimation(activity: Activity, private val frames: JSONArray, ink: Int, private val motion: Boolean) : View(activity) {
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { this.color = ink }
    private val start = SystemClock.uptimeMillis()
    init { importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_NO }
    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val index = if (motion) ((SystemClock.uptimeMillis()-start)/83 % 24).toInt() else 0
        val frame = frames.optJSONArray(index) ?: return
        val scale = minOf(width,height)/100f
        for (i in 0 until minOf(frame.length(),16)) {
            val item = frame.optJSONArray(i) ?: continue
            if (item.length()!=6) continue
            val x=item.optDouble(1).toFloat(); val y=item.optDouble(2).toFloat()
            val w=item.optDouble(3).toFloat(); val h=item.optDouble(4).toFloat()
            val opacity=item.optDouble(5)
            if (!listOf(x,y,w,h).all { it.isFinite() && it in 0f..100f } || !opacity.isFinite()) continue
            paint.alpha=(opacity.coerceIn(0.0,1.0)*255).toInt()
            val rect=RectF(x*scale,y*scale,(x+w)*scale,(y+h)*scale)
            if (item.optInt(0)==0) canvas.drawOval(rect,paint) else canvas.drawRect(rect,paint)
        }
        if (motion && isShown) postInvalidateDelayed(83)
    }
}
