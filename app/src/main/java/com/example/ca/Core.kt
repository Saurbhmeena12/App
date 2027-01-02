package com.example.ca

import android.content.Context
import android.content.SharedPreferences
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.TimeUnit

// ----------------------------------------------------------------- models

data class BodyItem(val type: String = "p", val text: String = "")

data class BookBlock(
    val type: String = "p",
    val text: String = "",
    val kind: String = "blue",
    val title: String = "",
    val body: List<BodyItem> = emptyList(),
    val hdr: List<String> = emptyList(),
    val rows: List<List<String>> = emptyList(),
    val widths: List<Double> = emptyList(),
    val q: String = "",
    val opts: List<String> = emptyList(),
    val ans: String = "",
    val exp: String = "",
    val date: String = "",
    val k: String = "",
    val v: String = "",
    val head1: String = "",
    val head2: String = ""
)

data class Section(val title: String = "", val blocks: List<BookBlock> = emptyList())

data class Chapter(
    val num: String = "",
    val title: String = "",
    val sub: String = "",
    val intro: String = "",
    val sections: List<Section> = emptyList()
)

data class BookStats(val chapters: Int = 0, val mcq: Int = 0, val sections: Int = 0)

data class Book(
    val version: String = "",
    val generatedAt: String = "",
    val title: String = "",
    val subtitle: String = "",
    val chapters: List<Chapter> = emptyList(),
    val stats: BookStats = BookStats()
)

data class Note(val id: String = "", val chapter: String = "", val text: String = "", val at: Long = 0L)
data class Bookmark(val chapter: String = "", val section: String = "", val label: String = "", val at: Long = 0L)
data class PlanItem(val id: String = "", val text: String = "", val done: Boolean = false, val at: Long = 0L)
data class NewsItem(val title: String, val link: String, val date: String, val source: String)

// ----------------------------------------------------------------- json helpers

private fun JSONObject.str(key: String): String = if (has(key) && !isNull(key)) optString(key) else ""
private fun JSONObject.strList(key: String): List<String> {
    val a = optJSONArray(key) ?: return emptyList()
    return (0 until a.length()).map { a.optString(it) }
}
private fun JSONObject.numList(key: String): List<Double> {
    val a = optJSONArray(key) ?: return emptyList()
    return (0 until a.length()).mapNotNull { i ->
        val v = a.optDouble(i, Double.NaN)
        if (v.isNaN()) null else v
    }
}
private fun JSONObject.rowList(key: String): List<List<String>> {
    val a = optJSONArray(key) ?: return emptyList()
    return (0 until a.length()).map { i ->
        val r = a.optJSONArray(i) ?: return@map emptyList<String>()
        (0 until r.length()).map { j -> r.optString(j) }
    }
}

// ----------------------------------------------------------------- store

object BookStore {
    const val ASSET = "current_affairs_2026.json"
    const val CACHE = "ca_update.json"
    const val DEFAULT_UPDATE_URL =
        "https://raw.githubusercontent.com/Saurbhmeena12/App/main/app/src/main/assets/current_affairs_2026.json"

    var book: Book = Book()
        private set
    var source: String = "assets"
        private set
    var lastError: String = ""
        private set

    /** Bundled book, upgraded by a previously downloaded newer bundle if present. */
    fun load(context: Context) {
        try {
            val assetJson = context.assets.open(ASSET).bufferedReader().use { it.readText() }
            var best = parse(assetJson)
            source = "assets"
            val f = java.io.File(context.filesDir, CACHE)
            if (f.exists()) {
                try {
                    val cached = parse(f.readText())
                    if (cached.chapters.isNotEmpty() && cached.generatedAt > best.generatedAt) {
                        best = cached
                        source = "डाउनलोड"
                    }
                } catch (_: Exception) {
                }
            }
            book = best
            lastError = ""
        } catch (e: Exception) {
            lastError = e.message ?: e.javaClass.simpleName
            book = Book()
        }
    }

    /** Store a freshly downloaded bundle; returns true when it is newer than what we have. */
    fun applyRemote(context: Context, json: String): Boolean {
        val remote = parse(json)
        if (remote.chapters.isEmpty()) return false
        if (remote.generatedAt <= book.generatedAt) return false
        book = remote
        source = "डाउनलोड"
        try {
            java.io.File(context.filesDir, CACHE).writeText(json)
        } catch (_: Exception) {
        }
        return true
    }

    /** Hand-written parser (org.json) — no reflection, so R8/minified builds stay safe. */
    fun parse(json: String): Book {
        val root = JSONObject(json)
        val chArr = root.optJSONArray("chapters") ?: JSONArray()
        val chapters = ArrayList<Chapter>(chArr.length())
        for (i in 0 until chArr.length()) {
            val co = chArr.optJSONObject(i) ?: continue
            val secArr = co.optJSONArray("sections") ?: JSONArray()
            val sections = ArrayList<Section>(secArr.length())
            for (j in 0 until secArr.length()) {
                val so = secArr.optJSONObject(j) ?: continue
                val bArr = so.optJSONArray("blocks") ?: JSONArray()
                val blocks = ArrayList<BookBlock>(bArr.length())
                for (k in 0 until bArr.length()) {
                    val bo = bArr.optJSONObject(k) ?: continue
                    val bodyArr = bo.optJSONArray("body") ?: JSONArray()
                    val body = (0 until bodyArr.length()).map { idx ->
                        val io = bodyArr.optJSONObject(idx)
                        BodyItem(io?.str("type") ?: "p", io?.str("text") ?: "")
                    }
                    blocks.add(
                        BookBlock(
                            type = bo.str("type"),
                            text = bo.str("text"),
                            kind = bo.str("kind"),
                            title = bo.str("title"),
                            body = body,
                            hdr = bo.strList("hdr"),
                            rows = bo.rowList("rows"),
                            widths = bo.numList("widths"),
                            q = bo.str("q"),
                            opts = bo.strList("opts"),
                            ans = bo.str("ans"),
                            exp = bo.str("exp"),
                            date = bo.str("date"),
                            k = bo.str("k"),
                            v = bo.str("v"),
                            head1 = bo.str("head1"),
                            head2 = bo.str("head2")
                        )
                    )
                }
                sections.add(Section(so.str("title"), blocks))
            }
            chapters.add(
                Chapter(
                    num = co.str("num"),
                    title = co.str("title"),
                    sub = co.str("sub"),
                    intro = co.str("intro"),
                    sections = sections
                )
            )
        }
        val st = root.optJSONObject("stats")
        return Book(
            version = root.str("version"),
            generatedAt = root.str("generatedAt"),
            title = root.str("title"),
            subtitle = root.str("subtitle"),
            chapters = chapters,
            stats = BookStats(
                chapters = st?.optInt("chapters", chapters.size) ?: chapters.size,
                mcq = st?.optInt("mcq", 0) ?: 0,
                sections = st?.optInt("sections", 0) ?: 0
            )
        )
    }

    /** Flat text index for search / retrieval. */
    fun index(): List<Triple<String, String, String>> {
        val out = ArrayList<Triple<String, String, String>>()
        for (c in book.chapters) {
            val head = "अध्याय ${c.num} — ${c.title}"
            for (s in c.sections) {
                for (b in s.blocks) {
                    val t = plain(b)
                    if (t.isNotBlank()) out.add(Triple(head, s.title, t))
                }
            }
        }
        return out
    }

    fun plain(b: BookBlock): String = when (b.type) {
        "p", "b", "n", "note" -> b.text
        "box" -> b.title + " — " + b.body.joinToString(" ") { it.text }
        "table" -> b.hdr.joinToString(", ") + " — " + b.rows.joinToString(" ") { it.joinToString(", ") }
        "mcq" -> b.q + " " + b.opts.joinToString(" ") + " उत्तर: " + b.ans + " " + b.exp
        "diagram" -> b.title + " " + b.rows.joinToString(" ") { it.joinToString(" ") }
        "tl" -> b.date + " " + b.text
        "kv" -> b.k + " " + b.v
        "two" -> b.head1 + " " + b.head2
        else -> ""
    }

    fun mcqs(): List<Pair<Chapter, BookBlock>> {
        val out = ArrayList<Pair<Chapter, BookBlock>>()
        for (c in book.chapters) for (s in c.sections) for (b in s.blocks) if (b.type == "mcq") out.add(c to b)
        return out
    }

    /** Keyword retrieval used by the AI tutor (and as its offline fallback). */
    fun retrieve(query: String, limit: Int = 6): List<Triple<String, String, String>> {
        val words = query.split(Regex("[\\s,।?!।;:()\"']+")).filter { it.length > 1 }
        if (words.isEmpty()) return emptyList()
        val scored = ArrayList<Pair<Int, Triple<String, String, String>>>()
        for (row in index()) {
            val hay = (row.first + " " + row.second + " " + row.third).lowercase()
            var score = 0
            for (w in words) {
                if (hay.contains(w.lowercase())) score += 3
            }
            if (score > 0) scored.add(score to row)
        }
        return scored.sortedByDescending { it.first }.take(limit).map { it.second }
    }
}

// ----------------------------------------------------------------- workspace

/** SharedPreferences store. Everything is written as plain strings — no reflection. */
object Workspace {
    private const val FILE = "ca_workspace"
    private lateinit var prefs: SharedPreferences

    fun init(context: Context) {
        prefs = context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
    }

    private fun str(key: String, def: String = ""): String = prefs.getString(key, def) ?: def
    private fun putStr(key: String, v: String) = prefs.edit().putString(key, v).apply()

    // --- settings
    var apiKey: String
        get() = str("apiKey")
        set(v) = putStr("apiKey", v.trim())
    var baseUrl: String
        get() = str("baseUrl", "https://generativelanguage.googleapis.com/v1beta/openai")
        set(v) = putStr("baseUrl", v.trim())
    var model: String
        get() = str("model", "gemini-2.0-flash")
        set(v) = putStr("model", v.trim())
    var autoUpdate: Boolean
        get() = prefs.getBoolean("autoUpdate", true)
        set(v) = prefs.edit().putBoolean("autoUpdate", v).apply()
    var updateUrl: String
        get() = str("updateUrl", BookStore.DEFAULT_UPDATE_URL)
        set(v) = putStr("updateUrl", v.trim())
    var newsQuery: String
        get() = str("newsQuery", "current affairs India 2026")
        set(v) = putStr("newsQuery", v.trim())
    var lastUpdateCheck: Long
        get() = prefs.getLong("lastUpdateCheck", 0L)
        set(v) = prefs.edit().putLong("lastUpdateCheck", v).apply()

    // --- notes
    fun notes(): List<Note> = readList("notes") { o ->
        Note(o.optString("id"), o.optString("chapter"), o.optString("text"), o.optLong("at"))
    }

    fun saveNotes(list: List<Note>) = writeList("notes", list.size) { i ->
        JSONObject().put("id", list[i].id).put("chapter", list[i].chapter)
            .put("text", list[i].text).put("at", list[i].at)
    }

    // --- bookmarks
    fun bookmarks(): List<Bookmark> = readList("bookmarks") { o ->
        Bookmark(o.optString("chapter"), o.optString("section"), o.optString("label"), o.optLong("at"))
    }

    fun saveBookmarks(list: List<Bookmark>) = writeList("bookmarks", list.size) { i ->
        JSONObject().put("chapter", list[i].chapter).put("section", list[i].section)
            .put("label", list[i].label).put("at", list[i].at)
    }

    // --- planner
    fun plan(): List<PlanItem> = readList("plan") { o ->
        PlanItem(o.optString("id"), o.optString("text"), o.optBoolean("done"), o.optLong("at"))
    }

    fun savePlan(list: List<PlanItem>) = writeList("plan", list.size) { i ->
        JSONObject().put("id", list[i].id).put("text", list[i].text)
            .put("done", list[i].done).put("at", list[i].at)
    }

    private inline fun <T> readList(key: String, map: (JSONObject) -> T): List<T> {
        val raw = prefs.getString(key, null) ?: return emptyList()
        return try {
            val a = JSONArray(raw)
            (0 until a.length()).mapNotNull { i -> a.optJSONObject(i)?.let(map) }
        } catch (_: Exception) {
            emptyList()
        }
    }

    private inline fun writeList(key: String, size: Int, fill: (Int) -> JSONObject) {
        val a = JSONArray()
        for (i in 0 until size) a.put(fill(i))
        putStr(key, a.toString())
    }

    // --- progress / stats
    var mcqAttempted: Int
        get() = prefs.getInt("mcqAttempted", 0)
        set(v) = prefs.edit().putInt("mcqAttempted", v).apply()
    var mcqCorrect: Int
        get() = prefs.getInt("mcqCorrect", 0)
        set(v) = prefs.edit().putInt("mcqCorrect", v).apply()
    var streak: Int
        get() = prefs.getInt("streak", 0)
        set(v) = prefs.edit().putInt("streak", v).apply()
    var lastStudyDay: String
        get() = str("lastStudyDay")
        set(v) = putStr("lastStudyDay", v)

    fun markStudy() {
        val today = SimpleDateFormat("yyyyMMdd", Locale.US).format(Date())
        if (lastStudyDay == today) return
        val yesterday = SimpleDateFormat("yyyyMMdd", Locale.US).format(Date(System.currentTimeMillis() - 86400000L))
        streak = if (lastStudyDay == yesterday) streak + 1 else 1
        lastStudyDay = today
    }

    fun readChapters(): Set<String> = prefs.getStringSet("readChapters", emptySet()) ?: emptySet()
    fun markRead(num: String) {
        val s = readChapters().toMutableSet()
        s.add(num)
        prefs.edit().putStringSet("readChapters", s).apply()
    }
}

// ----------------------------------------------------------------- network

object Net {
    val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .writeTimeout(60, TimeUnit.SECONDS)
        .build()

    suspend fun getText(url: String): String = withContext(Dispatchers.IO) {
        val req = Request.Builder().url(url).header("User-Agent", "Samasyiki-Android/1.0").build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) throw IOException("HTTP ${res.code}")
            res.body?.string() ?: ""
        }
    }

    fun googleNewsRss(query: String): String {
        val enc = java.net.URLEncoder.encode(query, "UTF-8")
        return "https://news.google.com/rss/search?q=$enc&hl=en-IN&gl=IN&ceid=IN:en"
    }

    suspend fun news(query: String): List<NewsItem> = withContext(Dispatchers.IO) {
        parseRss(getText(googleNewsRss(query)))
    }

    fun parseRss(xml: String): List<NewsItem> {
        val out = ArrayList<NewsItem>()
        val itemRe = Regex("(?s)<item>(.*?)</item>")
        val titleRe = Regex("(?s)<title>(.*?)</title>")
        val linkRe = Regex("(?s)<link>(.*?)</link>")
        val dateRe = Regex("(?s)<pubDate>(.*?)</pubDate>")
        val srcRe = Regex("(?s)<source[^>]*>(.*?)</source>")
        for (m in itemRe.findAll(xml).take(40)) {
            val block = m.groupValues[1]
            fun grab(re: Regex) = re.find(block)?.groupValues?.get(1) ?: ""
            val title = unescape(grab(titleRe)).replace(Regex("<[^>]+>"), "").trim()
            if (title.isEmpty()) continue
            out.add(NewsItem(title, grab(linkRe).trim(), unescape(grab(dateRe)).trim(), unescape(grab(srcRe)).trim()))
        }
        return out
    }

    private fun unescape(s: String): String = s
        .replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        .replace("&quot;", "\"").replace("&#39;", "'").replace("&apos;", "'")
        .replace(Regex("(?s)<!\\[CDATA\\[(.*?)\\]\\]>"), "$1")

    /** OpenAI-compatible chat completion. */
    suspend fun chat(apiKey: String, baseUrl: String, model: String, system: String, user: String): String =
        withContext(Dispatchers.IO) {
            val body = JSONObject()
                .put("model", model.ifBlank { "gpt-4o-mini" })
                .put("temperature", 0.2)
                .put("messages", JSONArray()
                    .put(JSONObject().put("role", "system").put("content", system))
                    .put(JSONObject().put("role", "user").put("content", user)))
            val req = Request.Builder()
                .url(baseUrl.trimEnd('/') + "/chat/completions")
                .header("Authorization", "Bearer $apiKey")
                .header("Content-Type", "application/json")
                .post(body.toString().toRequestBody("application/json".toMediaType()))
                .build()
            client.newCall(req).execute().use { res ->
                val txt = res.body?.string() ?: ""
                if (!res.isSuccessful) throw IOException("AI HTTP ${res.code}: ${txt.take(200)}")
                val root = JSONObject(txt)
                val choices = root.optJSONArray("choices") ?: throw IOException("AI: no choices")
                choices.getJSONObject(0).getJSONObject("message").getString("content")
            }
        }
}