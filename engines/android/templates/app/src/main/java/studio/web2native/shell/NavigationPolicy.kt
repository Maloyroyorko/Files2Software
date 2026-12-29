package studio.web2native.shell

import java.net.URI
import java.util.Locale

internal class NavigationPolicy(private val domains: Set<String>) {
    fun permits(value: String): Boolean {
        if (value.any { it <= ' ' || it == '\\' || it == '\u007f' }) return false
        return try {
            val uri = URI(value)
            val host = uri.host?.lowercase(Locale.ROOT) ?: return false
            uri.scheme.equals("https", ignoreCase = true) && uri.rawUserInfo == null &&
                (uri.port == -1 || uri.port == 443) && host in domains
        } catch (_: Exception) { false }
    }
}
