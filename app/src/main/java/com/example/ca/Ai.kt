package com.example.ca

/** AI helpers: an LLM tutor (OpenAI-compatible endpoint) with a local retrieval fallback. */
object Ai {

    const val SYSTEM_PROMPT =
        "आप \"समसामयिकी 2026\" पुस्तक के सहायक हैं। आपका काम भारतीय प्रतियोगी परीक्षाओं " +
            "(SSC CGL/CHSL/MTS, रेलवे NTPC, RPSC, UPSC, बैंकिंग, पुलिस, रक्षा) की तैयारी में " +
            "सटीक, संक्षिप्त और तथ्य-आधारित उत्तर देना है। केवल दिए गए संदर्भ में मौजूद तथ्यों का " +
            "उपयोग करें; यदि उत्तर संदर्भ में नहीं है तो स्पष्ट कहें \"यह जानकारी पुस्तक में नहीं है\"। " +
            "उत्तर हिंदी में दें, 4-6 बुलेट Points में, और अंत में 'परीक्षा टिप' जोड़ें।"

    data class Answer(val text: String, val usedAi: Boolean, val refs: List<Triple<String, String, String>>)

    suspend fun ask(question: String): Answer {
        val refs = BookStore.retrieve(question, limit = 6)
        val key = Workspace.apiKey
        if (key.isNotBlank()) {
            try {
                val context = refs.joinToString("\n\n") { "[${it.first} | ${it.second}] ${it.third.take(700)}" }
                val text = Net.chat(
                    apiKey = key,
                    baseUrl = Workspace.baseUrl,
                    model = Workspace.model,
                    system = SYSTEM_PROMPT,
                    user = "संदर्भ:\n$context\n\nप्रश्न: $question"
                )
                return Answer(text.trim(), true, refs)
            } catch (e: Exception) {
                return Answer(offline(question, refs) + "\n\n(AI सेवा उपलब्ध नहीं: ${e.message ?: "अज्ञात त्रुटि"})", false, refs)
            }
        }
        return Answer(offline(question, refs), false, refs)
    }

    /** Offline answer: extractive summary of the best-matching passages. */
    fun offline(question: String, refs: List<Triple<String, String, String>>): String {
        if (refs.isEmpty()) {
            return "इस विषय पर पुस्तक में कोई मिलता-जुलता उत्तर नहीं मिला।\n\n" +
                "सुझाव: प्रश्न को छोटे कीवर्ड में लिखें (जैसे 'बजट 2026', 'RBI रेपो दर', 'राजस्थान बजट')।"
        }
        val sb = StringBuilder()
        sb.append("पुस्तक से मिले सबसे प्रासंगिक अंश (ऑफ़लाइन मोड):\n")
        refs.take(4).forEachIndexed { i, r ->
            sb.append("\n${i + 1}. ${r.first} — ${r.second}\n   ${r.third.take(420)}")
        }
        sb.append("\n\nपरीक्षा टिप: AI उत्तर के लिए Settings में API key जोड़ें — तब उत्तर " +
            "इन्हीं अंशों के आधार पर बुलेट-वार लिखा जाएगा।")
        return sb.toString()
    }

    /** AI/local quiz: real MCQs from the chapter, else generated from one-liners. */
    fun chapterMcqs(chapter: Chapter, limit: Int = 10): List<BookBlock> {
        val pool = chapter.sections.flatMap { it.blocks }.filter { it.type == "mcq" && it.opts.size >= 2 }
        return pool.shuffled().take(limit)
    }

    /** Flashcards derived from the chapter's one-liners (bullets, timeline, key-value). */
    fun flashcards(chapter: Chapter, limit: Int = 20): List<Pair<String, String>> {
        val out = ArrayList<Pair<String, String>>()
        for (s in chapter.sections) {
            for (b in s.blocks) {
                val line = when (b.type) {
                    "b", "n", "p" -> b.text
                    "tl" -> b.date + " — " + b.text
                    "kv" -> b.k + " — " + b.v
                    else -> ""
                }
                if (line.isBlank()) continue
                val parts = line.split(Regex("\\s*[:—–-]\\s*"), limit = 2)
                if (parts.size == 2 && parts[0].length > 2 && parts[1].length > 2) {
                    out.add(parts[0].take(120) to parts[1].take(320))
                } else if (line.length > 30) {
                    out.add("क्या है?" to line.take(320))
                }
            }
        }
        return out.distinctBy { it.first }.shuffled().take(limit)
    }

    /** Chapter summary: section titles + first sentence of each section. */
    fun summary(chapter: Chapter): String {
        val sb = StringBuilder()
        sb.append("${chapter.title} — सारांश\n")
        for (s in chapter.sections) {
            val first = s.blocks.firstOrNull { it.type == "p" || it.type == "b" }?.text ?: continue
            sb.append("\n• ${s.title}\n  ${first.take(260)}")
        }
        return sb.toString()
    }
}