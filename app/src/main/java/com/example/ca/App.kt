package com.example.ca

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Newspaper
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

// ------------------------------------------------------------------ theme

val Navy = Color(0xFF12305B)
val NavyLight = Color(0xFF1D4B87)
val Gold = Color(0xFFC9A227)
val Ink = Color(0xFF16202E)
val Paper = Color(0xFFF4F6FA)
val Green = Color(0xFF1B6B3A)
val Red = Color(0xFFB3261E)
val Purple = Color(0xFF5B2E91)
val Orange = Color(0xFFB45309)

private val caColors = lightColorScheme(
    primary = Navy,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFE3EAF5),
    onPrimaryContainer = Navy,
    secondary = Gold,
    onSecondary = Color(0xFF3A2E00),
    background = Paper,
    onBackground = Ink,
    surface = Color.White,
    onSurface = Ink,
    surfaceVariant = Color(0xFFEDF1F7),
    onSurfaceVariant = Color(0xFF4A5568)
)

private fun kindColor(kind: String): Color = when (kind) {
    "red" -> Red
    "green" -> Green
    "orange" -> Orange
    "purple" -> Purple
    else -> NavyLight
}

private val diagColors = listOf(
    Color(0xFF1D4B87), Color(0xFF12305B), Color(0xFFC9A227), Color(0xFF1B6B3A),
    Color(0xFFB3261E), Color(0xFFB45309), Color(0xFF5B2E91), Color(0xFF0E7490)
)

// ------------------------------------------------------------------ routes

data class ChatMsg(val role: String, val text: String)

sealed class Route {
    object Home : Route()
    object Chapters : Route()
    object Search : Route()
    object Ai : Route()
    object Workspace : Route()
    object Settings : Route()
    object News : Route()
    data class Reader(val num: String) : Route()
    data class Quiz(val num: String) : Route()
}

// ------------------------------------------------------------------ app shell

@Composable
fun SamasyikiApp() {
    val ctx = LocalContext.current
    var ready by remember { mutableStateOf(false) }
    var route by remember { mutableStateOf<Route>(Route.Home) }

    LaunchedEffect(Unit) {
        // Everything that touches disk (SharedPreferences, the 490 KB book asset)
        // happens off the main thread; the main thread only flips `ready`, so the
        // first frame lands well inside the 5 s input-dispatch window.
        withContext(Dispatchers.IO) {
            Workspace.init(ctx)
            if (BookStore.book.chapters.isEmpty()) BookStore.load(ctx)
        }
        ready = true
        if (Workspace.autoUpdate && System.currentTimeMillis() - Workspace.lastUpdateCheck > 6 * 3600_000L) {
            launch(Dispatchers.IO) {
                runCatching { Net.getText(Workspace.updateUrl) }
                    .onSuccess { json -> runCatching { BookStore.applyRemote(ctx, json) } }
                Workspace.lastUpdateCheck = System.currentTimeMillis()
            }
        }
    }

    MaterialTheme(colorScheme = caColors) {
        if (!ready) {
            Surface(Modifier.fillMaxSize(), color = Navy) {
                Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                    CircularProgressIndicator(color = Gold)
                    Spacer(Modifier.height(12.dp))
                    Text("समसामयिकी 2026 लोड हो रहा है…", color = Color.White, fontSize = 14.sp)
                }
            }
        } else if (BookStore.book.chapters.isEmpty()) {
            Surface(Modifier.fillMaxSize(), color = Navy) {
                Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center) {
                    Text("डेटा लोड नहीं हो सका", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = Color.White)
                    Spacer(Modifier.height(8.dp))
                    Text("कारण: ${BookStore.lastError.ifBlank { "पुस्तक फ़ाइल खाली है" }}",
                        fontSize = 12.sp, color = Color(0xFFC9D6EA))
                    Spacer(Modifier.height(16.dp))
                    Button(onClick = {
                        BookStore.load(ctx)
                        route = Route.Home
                        ready = true
                    }) { Text("फिर कोशिश करें") }
                    Spacer(Modifier.height(8.dp))
                    Text("यदि समस्या बनी रहे तो Settings → सारा डेटा साफ़ करें, या ऐप को पुनः इंस्टॉल करें।",
                        fontSize = 11.sp, color = Color(0xFF9FB2CC))
                }
            }
        } else {
            val tabs = listOf(Route.Home, Route.Chapters, Route.Search, Route.Ai, Route.Workspace)
            Scaffold(
                containerColor = Paper,
                bottomBar = {
                    if (route in tabs) {
                        NavigationBar(containerColor = Color.White, tonalElevation = 8.dp) {
                            NavigationBarItem(selected = route === Route.Home, onClick = { route = Route.Home },
                                icon = { Icon(Icons.Filled.Home, null) }, label = { Text("होम", fontSize = 10.sp) })
                            NavigationBarItem(selected = route === Route.Chapters, onClick = { route = Route.Chapters },
                                icon = { Icon(Icons.Filled.Menu, null) }, label = { Text("अध्याय", fontSize = 10.sp) })
                            NavigationBarItem(selected = route === Route.Search, onClick = { route = Route.Search },
                                icon = { Icon(Icons.Filled.Search, null) }, label = { Text("खोज", fontSize = 10.sp) })
                            NavigationBarItem(selected = route === Route.Ai, onClick = { route = Route.Ai },
                                icon = { Icon(Icons.Filled.SmartToy, null) }, label = { Text("AI", fontSize = 10.sp) })
                            NavigationBarItem(selected = route === Route.Workspace, onClick = { route = Route.Workspace },
                                icon = { Icon(Icons.Filled.Star, null) }, label = { Text("वर्कस्पेस", fontSize = 10.sp) })
                        }
                    }
                }
            ) { pad ->
                Box(Modifier.padding(pad).fillMaxSize()) {
                    when (val r = route) {
                        Route.Home -> HomeScreen(onOpen = { route = it })
                        Route.Chapters -> ChaptersScreen(onOpen = { route = Route.Reader(it) }, onQuiz = { route = Route.Quiz(it) })
                        is Route.Reader -> ReaderScreen(r.num, onBack = { route = Route.Chapters }, onQuiz = { route = Route.Quiz(r.num) })
                        is Route.Quiz -> QuizScreen(r.num, onBack = { route = Route.Reader(r.num) })
                        Route.Search -> SearchScreen(onOpen = { route = Route.Reader(it) })
                        Route.Ai -> AiScreen()
                        Route.Workspace -> WorkspaceScreen()
                        Route.News -> NewsScreen(onBack = { route = Route.Home })
                        Route.Settings -> SettingsScreen(onBack = { route = Route.Home })
                    }
                }
            }
        }
    }
}

// ------------------------------------------------------------------ small UI pieces

@Composable
private fun SectionTitle(text: String, right: (@Composable () -> Unit)? = null) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.width(4.dp).height(16.dp).background(Gold, RoundedCornerShape(2.dp)))
        Spacer(Modifier.width(8.dp))
        Text(text, fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Navy, modifier = Modifier.weight(1f))
        right?.invoke()
    }
}

@Composable
private fun StatChip(value: String, label: String, color: Color = Navy, modifier: Modifier = Modifier) {
    Column(modifier.background(Color.White, RoundedCornerShape(10.dp)).border(1.dp, Color(0xFFE3E9F1), RoundedCornerShape(10.dp)).padding(10.dp)) {
        Text(value, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, color = color, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(label, fontSize = 10.5.sp, color = Color(0xFF5B6675), maxLines = 2, overflow = TextOverflow.Ellipsis)
    }
}

// ------------------------------------------------------------------ home

@Composable
private fun HomeScreen(onOpen: (Route) -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var msg by remember { mutableStateOf("") }
    val book = BookStore.book
    val read = Workspace.readChapters().size
    val total = book.chapters.size.coerceAtLeast(1)
    val acc = if (Workspace.mcqAttempted == 0) 0 else Workspace.mcqCorrect * 100 / Workspace.mcqAttempted

    LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 24.dp)) {
        item {
            Box(Modifier.fillMaxWidth().background(Navy).padding(16.dp)) {
                Column {
                    Text("समसामयिकी 2026", fontSize = 24.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
                    Text("वार्षिक समसामयिकी • हिंदी संस्करण", fontSize = 12.sp, color = Color(0xFFC9D6EA))
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        StatChip("${book.chapters.size}", "अध्याय", Color.White, Modifier.weight(1f))
                        StatChip("${book.stats.mcq}", "MCQ", Gold, Modifier.weight(1f))
                        StatChip("${Workspace.streak}", "दिन स्ट्रीक", Color(0xFF7EE2A8), Modifier.weight(1f))
                    }
                    Spacer(Modifier.height(8.dp))
                    Text("संस्करण ${book.version} • स्रोत: ${BookStore.source} • ${book.stats.sections} अनुभाग",
                        fontSize = 10.5.sp, color = Color(0xFF9FB2CC))
                }
            }
        }
        item {
            Column(Modifier.padding(horizontal = 14.dp, vertical = 6.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    StatChip("$read/$total", "अध्याय पढ़े", Navy, Modifier.weight(1f))
                    StatChip("$acc%", "MCQ सटीकता", Green, Modifier.weight(1f))
                    StatChip("${Workspace.notes().size}", "नोट्स", Purple, Modifier.weight(1f))
                    StatChip("${Workspace.bookmarks().size}", "बुकमार्क", Orange, Modifier.weight(1f))
                }
                Spacer(Modifier.height(10.dp))
                Text("पढ़ने की प्रगति", fontSize = 12.sp, color = Color(0xFF5B6675))
                LinearProgressIndicator(progress = { read / total.toFloat() }, modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp), color = Green)
            }
        }
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { onOpen(Route.Chapters) }, modifier = Modifier.weight(1f), colors = ButtonDefaults.buttonColors(containerColor = Navy)) {
                    Icon(Icons.Filled.PlayArrow, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("पढ़ें", fontSize = 12.sp)
                }
                Button(onClick = { onOpen(Route.Quiz(BookStore.book.chapters.random().num)) }, modifier = Modifier.weight(1f), colors = ButtonDefaults.buttonColors(containerColor = Gold, contentColor = Color(0xFF3A2E00))) {
                    Icon(Icons.Filled.Check, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("MCQ", fontSize = 12.sp)
                }
                Button(onClick = { onOpen(Route.Ai) }, modifier = Modifier.weight(1f), colors = ButtonDefaults.buttonColors(containerColor = Purple)) {
                    Icon(Icons.Filled.SmartToy, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("AI", fontSize = 12.sp)
                }
            }
        }
        item(Unit) { SectionTitle("आज का लक्ष्य") }
        item(Unit) {
            val plan = Workspace.plan()
            Column(Modifier.padding(horizontal = 14.dp)) {
                if (plan.isEmpty()) {
                    Text("अभी कोई लक्ष्य नहीं — नीचे जोड़ें।", fontSize = 12.sp, color = Color(0xFF5B6675))
                }
                plan.take(5).forEach { p ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(if (p.done) Icons.Filled.Check else Icons.Filled.Star, null,
                            tint = if (p.done) Green else Color(0xFFB0B8C4), modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(p.text, fontSize = 12.5.sp, color = if (p.done) Color(0xFF8A93A3) else Ink,
                            modifier = Modifier.weight(1f), maxLines = 2, overflow = TextOverflow.Ellipsis)
                    }
                }
                Spacer(Modifier.height(6.dp))
                var draft by remember { mutableStateOf("") }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    OutlinedTextField(draft, { draft = it }, label = { Text("नया लक्ष्य", fontSize = 11.sp) },
                        modifier = Modifier.weight(1f), singleLine = true)
                    IconButton(onClick = {
                        if (draft.isNotBlank()) {
                            Workspace.savePlan(Workspace.plan() + PlanItem(text = draft.trim(), at = System.currentTimeMillis()))
                            draft = ""
                        }
                    }) { Icon(Icons.Filled.Add, null, tint = Navy) }
                }
            }
        }
        item(Unit) { SectionTitle("त्वरित पहुँच") }
        item(Unit) {
            Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { onOpen(Route.News) }, modifier = Modifier.weight(1f), colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = Navy)) {
                        Icon(Icons.Filled.Newspaper, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("न्यूज़", fontSize = 12.sp)
                    }
                    OutlinedButton(onClick = { onOpen(Route.Settings) }, modifier = Modifier.weight(1f)) {
                        Icon(Icons.Filled.Settings, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("सेटिंग", fontSize = 12.sp)
                    }
                }
                Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color.White)) {
                    Column(Modifier.padding(12.dp)) {
                        Text("AI सहायक", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Navy)
                        Text("प्रश्न पूछें — पुस्तक से खोजकर उत्तर, या अपना Gemini/OpenAI key जोड़कर पूरा AI उत्तर।",
                            fontSize = 11.5.sp, color = Color(0xFF5B6675))
                        TextButton(onClick = { onOpen(Route.Ai) }) { Text("AI खोलें →", color = Purple, fontSize = 12.sp) }
                    }
                }
            }
        }
        item(Unit) {
            if (msg.isNotBlank()) {
                Text(msg, fontSize = 11.sp, color = Green, modifier = Modifier.padding(14.dp, 6.dp))
            } else {
                Spacer(Modifier.height(12.dp))
            }
        }
    }
}

// ------------------------------------------------------------------ chapters

@Composable
private fun ChaptersScreen(onOpen: (String) -> Unit, onQuiz: (String) -> Unit) {
    val book = BookStore.book
    val read = Workspace.readChapters()
    LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 24.dp)) {
        item {
            Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
                Text("अध्याय", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
                Text("${book.chapters.size} अध्याय • ${book.stats.sections} अनुभाग • ${book.stats.mcq} प्रश्न",
                    fontSize = 11.sp, color = Color(0xFFC9D6EA))
            }
        }
        items(book.chapters) { c ->
            Card(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 5.dp)
                    .clickable { Workspace.markRead(c.num); onOpen(c.num) },
                colors = CardDefaults.cardColors(containerColor = Color.White),
                elevation = CardDefaults.cardElevation(defaultElevation = 1.dp)
            ) {
                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(34.dp).background(if (c.num in read) Green else Navy, RoundedCornerShape(8.dp)),
                        contentAlignment = Alignment.Center) {
                        Text(c.num, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }
                    Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f)) {
                        Text(c.title, fontSize = 13.5.sp, fontWeight = FontWeight.SemiBold, color = Ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        Text("${c.sections.size} अनुभाग • ${c.sections.sumOf { s -> s.blocks.count { b -> b.type == "mcq" } }} प्रश्न",
                            fontSize = 10.5.sp, color = Color(0xFF5B6675))
                    }
                    IconButton(onClick = { onQuiz(c.num) }) { Icon(Icons.Filled.Check, "MCQ", tint = Green) }
                }
            }
        }
    }
}

// ------------------------------------------------------------------ reader

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ReaderScreen(num: String, onBack: () -> Unit, onQuiz: () -> Unit) {
    val chapter = BookStore.book.chapters.firstOrNull { it.num == num } ?: return
    LaunchedEffect(num) { Workspace.markRead(num); Workspace.markStudy() }
    val scope = rememberCoroutineScope()
    Scaffold(
        containerColor = Paper,
        topBar = {
            TopAppBar(
                title = { Text("${chapter.num}. ${chapter.title}", fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "पीछे") } },
                actions = { TextButton(onClick = onQuiz) { Text("MCQ", color = Gold, fontSize = 12.sp) } },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = Navy, titleContentColor = Color.White, navigationIconContentColor = Color.White)
            )
        }
    ) { pad ->
        LazyColumn(Modifier.padding(pad).fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 40.dp)) {
            item {
                Column(Modifier.padding(14.dp)) {
                    Text(chapter.sub, fontSize = 11.5.sp, color = Color(0xFF5B6675))
                    if (chapter.intro.isNotBlank()) {
                        Spacer(Modifier.height(6.dp))
                        Text("इस अध्याय में: ${chapter.intro}", fontSize = 11.sp, color = NavyLight)
                    }
                    Spacer(Modifier.height(6.dp))
                    HorizontalDivider(color = Color(0xFFE3E9F1))
                }
            }
            chapter.sections.forEach { s ->
                item(s.title + "h") {
                    Text(s.title, fontSize = 14.sp, fontWeight = FontWeight.Bold, color = Navy,
                        modifier = Modifier.fillMaxWidth().background(Color(0xFFEAF0F8)).padding(12.dp))
                }
                items(s.blocks.size) { i -> BlockView(s.blocks[i]) }
            }
        }
    }
}

@Composable
private fun BlockView(b: BookBlock) {
    when (b.type) {
        "p" -> Text(b.text, fontSize = 12.5.sp, color = Ink, lineHeight = 19.sp,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 4.dp))
        "b", "n" -> Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 3.dp)) {
            Text("•", color = NavyLight, fontSize = 12.5.sp)
            Spacer(Modifier.width(6.dp))
            Text(b.text, fontSize = 12.5.sp, color = Ink, lineHeight = 18.sp, modifier = Modifier.weight(1f))
        }
        "note" -> Text(b.text, fontSize = 11.sp, color = Color(0xFF5B6675),
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 3.dp))
        "box" -> {
            val c = kindColor(b.kind)
            Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 5.dp)
                .background(c.copy(alpha = 0.08f), RoundedCornerShape(8.dp))
                .border(1.dp, c.copy(alpha = 0.5f), RoundedCornerShape(8.dp))
                .padding(10.dp)) {
                Text(b.title.ifBlank { "महत्वपूर्ण" }, fontSize = 12.sp, fontWeight = FontWeight.Bold, color = c)
                b.body.forEach { item ->
                    Row(Modifier.padding(top = 3.dp)) {
                        Text("•", color = c, fontSize = 11.5.sp)
                        Spacer(Modifier.width(5.dp))
                        Text(item.text, fontSize = 11.5.sp, color = Ink, lineHeight = 17.sp, modifier = Modifier.weight(1f))
                    }
                }
            }
        }
        "table" -> {
            val n = b.hdr.size.coerceAtLeast(1)
            val w = if (b.widths.size == n) b.widths else List(n) { 1.0 }
            val sum = w.sum().coerceAtLeast(0.001)
            Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp)
                .border(1.dp, Color(0xFFD8DEE7), RoundedCornerShape(6.dp))) {
                Row(Modifier.fillMaxWidth().background(Navy).padding(vertical = 5.dp)) {
                    b.hdr.forEachIndexed { i, h ->
                        Text(h, fontSize = 10.sp, fontWeight = FontWeight.Bold, color = Color.White,
                            modifier = Modifier.weight((w[i] / sum).toFloat().coerceAtLeast(0.05f)).padding(horizontal = 5.dp), maxLines = 2)
                    }
                }
                b.rows.forEach { r ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                        for (i in 0 until n) {
                            Text(r.getOrElse(i) { "" }, fontSize = 10.5.sp, color = Ink,
                                modifier = Modifier.weight((w[i] / sum).toFloat().coerceAtLeast(0.05f)).padding(horizontal = 5.dp))
                        }
                    }
                    HorizontalDivider(color = Color(0xFFEDF1F5))
                }
            }
        }
        "mcq" -> {
            var open by remember { mutableStateOf(false) }
            Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp)
                .background(Color.White, RoundedCornerShape(8.dp))
                .border(1.dp, Color(0xFFE3E9F1), RoundedCornerShape(8.dp)).padding(10.dp)) {
                Text(b.q, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Ink)
                b.opts.forEachIndexed { i, o ->
                    val isAns = o == b.ans
                    Text("${('a' + i)}. $o", fontSize = 11.5.sp,
                        color = if (open && isAns) Green else Color(0xFF3C4655),
                        fontWeight = if (open && isAns) FontWeight.Bold else FontWeight.Normal,
                        modifier = Modifier.padding(top = 2.dp))
                }
                TextButton(onClick = { open = !open }) {
                    Text(if (open) "उत्तर छुपाएँ" else "उत्तर देखें", fontSize = 11.sp, color = NavyLight)
                }
                if (open) {
                    Text("उत्तर: ${b.ans}", fontSize = 11.5.sp, fontWeight = FontWeight.Bold, color = Green)
                    if (b.exp.isNotBlank()) Text(b.exp, fontSize = 11.sp, color = Color(0xFF4A5568), lineHeight = 16.sp)
                }
            }
        }
        "diagram" -> DiagramView(b)
        "tl" -> Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 3.dp)) {
            Text(b.date, fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Navy, modifier = Modifier.width(72.dp))
            Text(b.text, fontSize = 11.5.sp, color = Ink, modifier = Modifier.weight(1f))
        }
        "kv" -> Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 3.dp)) {
            Text(b.k, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold, color = Navy, modifier = Modifier.width(110.dp))
            Text(b.v, fontSize = 11.5.sp, color = Ink, modifier = Modifier.weight(1f))
        }
        else -> Text(b.text, fontSize = 12.sp, modifier = Modifier.padding(14.dp))
    }
}

@Composable
private fun DiagramView(b: BookBlock) {
    val title = b.title
    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp)
        .background(Color.White, RoundedCornerShape(8.dp))
        .border(1.dp, Color(0xFFE3E9F1), RoundedCornerShape(8.dp)).padding(10.dp)) {
        Text(if (title.isBlank()) "इन्फोग्राफ़िक" else title, fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Navy)
        Spacer(Modifier.height(6.dp))
        if (b.kind == "bars" || b.kind == "cols") {
            val data = b.rows.mapNotNull { r ->
                val v = if (r.size >= 2) r[1].replace(",", "").toDoubleOrNull() else null
                if (v == null) null else (r[0] to v)
            }
            val max = data.maxOfOrNull { it.second } ?: 1.0
            data.forEachIndexed { i, (label, value) ->
                Row(Modifier.fillMaxWidth().padding(vertical = 2.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(label, fontSize = 10.5.sp, color = Ink, modifier = Modifier.width(110.dp), maxLines = 2)
                    Box(Modifier.weight(1f).height(12.dp).background(Color(0xFFEFF2F7), RoundedCornerShape(3.dp))) {
                        Box(Modifier.fillMaxWidth((value / max).toFloat().coerceIn(0.03f, 1f)).height(12.dp)
                            .background(diagColors[i % diagColors.size], RoundedCornerShape(3.dp)))
                    }
                    Spacer(Modifier.width(6.dp))
                    Text(if (value % 1.0 == 0.0) value.toLong().toString() else String.format("%.2f", value), fontSize = 10.sp, color = Navy, fontWeight = FontWeight.Bold)
                }
            }
        } else {
            b.rows.forEach { r ->
                Text(r.joinToString("  •  "), fontSize = 11.sp, color = Ink, modifier = Modifier.padding(vertical = 1.dp))
            }
        }
    }
}

// ------------------------------------------------------------------ quiz

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun QuizScreen(num: String, onBack: () -> Unit) {
    val chapter = BookStore.book.chapters.firstOrNull { it.num == num } ?: return
    val scope = rememberCoroutineScope()
    val questions = remember(num) { Ai.chapterMcqs(chapter, 10) }
    var idx by remember { mutableStateOf(0) }
    var chosen by remember { mutableStateOf<String?>(null) }
    var score by remember { mutableStateOf(0) }
    var done by remember { mutableStateOf(false) }
    var shown by remember { mutableStateOf(false) }

    Scaffold(
        containerColor = Paper,
        topBar = {
            TopAppBar(
                title = { Text("MCQ अभ्यास — ${chapter.title}", fontSize = 12.5.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null) } },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = Navy, titleContentColor = Color.White, navigationIconContentColor = Color.White)
            )
        }
    ) { pad ->
        Column(Modifier.padding(pad).fillMaxSize().padding(14.dp)) {
            if (questions.isEmpty()) {
                Text("इस अध्याय में प्रश्न नहीं हैं।", fontSize = 13.sp, color = Color(0xFF5B6675))
                return@Column
            }
            if (done) {
                Text("अभ्यास पूरा!", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Navy)
                Spacer(Modifier.height(8.dp))
                Text("स्कोर: $score / ${questions.size}", fontSize = 16.sp, color = Green, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))
                Button(onClick = {
                    Workspace.mcqAttempted += questions.size
                    Workspace.mcqCorrect += score
                    Workspace.markStudy()
                    idx = 0; chosen = null; score = 0; done = false; shown = false
                }) { Text("फिर से अभ्यास करें") }
                return@Column
            }
            val q = questions[idx]
            LinearProgressIndicator(progress = { (idx + 1f) / questions.size }, modifier = Modifier.fillMaxWidth(), color = Gold)
            Spacer(Modifier.height(10.dp))
            Text("प्रश्न ${idx + 1} / ${questions.size}", fontSize = 11.sp, color = Color(0xFF5B6675))
            Spacer(Modifier.height(4.dp))
            Text(q.q, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = Ink, lineHeight = 21.sp)
            Spacer(Modifier.height(10.dp))
            q.opts.forEach { opt ->
                val isAns = opt == q.ans
                val picked = opt == chosen
                val bg = when {
                    shown && isAns -> Color(0xFFE9F6EE)
                    shown && picked -> Color(0xFFFDECEA)
                    picked -> Color(0xFFE3EAF5)
                    else -> Color.White
                }
                val border = when {
                    shown && isAns -> Green
                    shown && picked -> Red
                    else -> Color(0xFFE3E9F1)
                }
                Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)
                    .background(bg, RoundedCornerShape(8.dp)).border(1.dp, border, RoundedCornerShape(8.dp))
                    .clickable(enabled = !shown) {
                        chosen = opt
                        if (opt == q.ans) score++
                        shown = true
                    }.padding(10.dp)) {
                    Text(opt, fontSize = 12.5.sp, color = Ink, modifier = Modifier.weight(1f))
                    if (shown && isAns) Icon(Icons.Filled.Check, null, tint = Green, modifier = Modifier.size(16.dp))
                }
            }
            if (shown) {
                Spacer(Modifier.height(6.dp))
                Text("उत्तर: ${q.ans}", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Green)
                if (q.exp.isNotBlank()) Text(q.exp, fontSize = 11.5.sp, color = Color(0xFF4A5568), lineHeight = 17.sp)
            }
            Spacer(Modifier.weight(1f))
            if (shown) {
                Button(onClick = {
                    if (idx + 1 >= questions.size) {
                        Workspace.mcqAttempted += questions.size
                        Workspace.mcqCorrect += score
                        Workspace.markStudy()
                        done = true
                    } else {
                        idx++; chosen = null; shown = false
                    }
                }, modifier = Modifier.fillMaxWidth()) { Text(if (idx + 1 >= questions.size) "समाप्त करें" else "अगला प्रश्न") }
            }
        }
    }
}

// ------------------------------------------------------------------ search

@Composable
private fun SearchScreen(onOpen: (String) -> Unit) {
    var q by remember { mutableStateOf("") }
    val results = remember(q) { if (q.isBlank()) emptyList() else BookStore.retrieve(q, limit = 25) }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
            Text("खोज", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
            OutlinedTextField(q, { q = it }, placeholder = { Text("जैसे: बजट 2026, RBI रेपो दर, राजस्थान", fontSize = 11.sp) },
                singleLine = true, modifier = Modifier.fillMaxWidth().padding(top = 8.dp))
        }
        if (q.isNotBlank()) {
            LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 24.dp)) {
                item {
                    Text("${results.size} परिणाम", fontSize = 11.sp, color = Color(0xFF5B6675), modifier = Modifier.padding(14.dp, 8.dp))
                }
                items(results) { r ->
                    Card(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)
                        .clickable {
                            val num = Regex("\\d+").find(r.first)?.value ?: return@clickable
                            onOpen(num)
                        }, colors = CardDefaults.cardColors(containerColor = Color.White)) {
                        Column(Modifier.padding(10.dp)) {
                            Text(r.first, fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Navy)
                            Text(r.second, fontSize = 10.sp, color = Color(0xFF5B6675))
                            Text(r.third.take(220), fontSize = 11.5.sp, color = Ink, maxLines = 3, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
        }
    }
}

// ------------------------------------------------------------------ AI

@Composable
private fun AiScreen() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val msgs = remember { mutableStateOf(listOf(ChatMsg("ai", "नमस्ते! मैं आपका समसामयिकी सहायक हूँ।\n\nपूछें जैसे:\n• बजट 2026-27 के मुख्य आंकड़े क्या हैं?\n• 2026 में RBI ने दरें कब बदलीं?\n• राजस्थान बजट 2026-27 के मुख्य आंकड़े?"))) }
    var input by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val hasKey = Workspace.apiKey.isNotBlank()

    Column(Modifier.fillMaxSize().background(Paper)) {
        Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
            Text("AI सहायक", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
            Text(if (hasKey) "AI मोड सक्रिय • ${Workspace.model}" else "ऑफ़लाइन मोड — Settings में API key जोड़ें",
                fontSize = 11.sp, color = Color(0xFFC9D6EA))
        }
        LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(msgs.value.size) { i ->
                val m = msgs.value[i]
                val mine = m.role == "me"
                Row(Modifier.fillMaxWidth(), horizontalArrangement = if (mine) Arrangement.End else Arrangement.Start) {
                    Surface(color = if (mine) Color(0xFFE3EAF5) else Color.White,
                        shape = RoundedCornerShape(12.dp), shadowElevation = 1.dp,
                        modifier = Modifier.fillMaxWidth(0.92f)) {
                        Text(m.text, fontSize = 12.5.sp, color = Ink, lineHeight = 18.sp, modifier = Modifier.padding(10.dp))
                    }
                }
            }
            if (busy) {
                item { Row(verticalAlignment = Alignment.CenterVertically) { CircularProgressIndicator(Modifier.size(16.dp), color = Navy); Spacer(Modifier.width(8.dp)); Text("सोच रहा है…", fontSize = 11.sp, color = Color(0xFF5B6675)) } }
            }
        }
        Row(Modifier.fillMaxWidth().background(Color.White).padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(input, { input = it }, placeholder = { Text("अपना प्रश्न लिखें…", fontSize = 11.sp) },
                modifier = Modifier.weight(1f), singleLine = true)
            IconButton(onClick = {
                val q = input.trim()
                if (q.isEmpty() || busy) return@IconButton
                input = ""
                msgs.value = msgs.value + ChatMsg("me", q)
                busy = true
                scope.launch {
                    val ans = Ai.ask(q)
                    msgs.value = msgs.value + ChatMsg("ai", ans.text)
                    busy = false
                    Workspace.markStudy()
                }
            }) { Icon(Icons.Filled.Send, "भेजें", tint = Navy) }
        }
    }
}

// ------------------------------------------------------------------ workspace

@Composable
private fun WorkspaceScreen() {
    val ctx = LocalContext.current
    var tab by remember { mutableStateOf(0) }
    var tick by remember { mutableStateOf(0) }
    val tabs = listOf("नोट्स", "बुकमार्क", "प्लानर", "आंकड़े")
    var noteDraft by remember { mutableStateOf("") }
    var chapterSel by remember { mutableStateOf(BookStore.book.chapters.firstOrNull()?.num ?: "") }
    var planDraft by remember { mutableStateOf("") }

    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
            Text("व्यक्तिगत वर्कस्पेस", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
            Text("नोट्स • बुकमार्क • प्लानर • प्रगति", fontSize = 11.sp, color = Color(0xFFC9D6EA))
        }
        Row(Modifier.fillMaxWidth().background(Color.White).padding(horizontal = 6.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            tabs.forEachIndexed { i, t ->
                val sel = tab == i
                Text(t, fontSize = 11.sp, fontWeight = if (sel) FontWeight.Bold else FontWeight.Normal,
                    color = if (sel) Color.White else Navy,
                    modifier = Modifier.weight(1f).background(if (sel) Navy else Color(0xFFEEF2F7), RoundedCornerShape(14.dp))
                        .clickable { tab = i }.padding(vertical = 7.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
            }
        }
        when (tab) {
            0 -> LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                item {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        OutlinedTextField(noteDraft, { noteDraft = it }, label = { Text("नया नोट", fontSize = 11.sp) }, modifier = Modifier.weight(1f))
                        IconButton(onClick = {
                            if (noteDraft.isNotBlank()) {
                                Workspace.saveNotes(Workspace.notes() + Note(chapter = chapterSel, text = noteDraft.trim(), at = System.currentTimeMillis()))
                                noteDraft = ""
                                tick++
                            }
                        }) { Icon(Icons.Filled.Add, null, tint = Navy) }
                    }
                }
                item { Text("चयनित अध्याय: $chapterSel (बदलने के लिए नीचे)", fontSize = 10.5.sp, color = Color(0xFF5B6675)) }
                item {
                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        BookStore.book.chapters.forEach { c ->
                            Text(c.num, fontSize = 11.sp, color = if (c.num == chapterSel) Color.White else Navy,
                                modifier = Modifier.background(if (c.num == chapterSel) Navy else Color(0xFFEEF2F7), RoundedCornerShape(6.dp))
                                    .clickable { chapterSel = c.num }.padding(horizontal = 8.dp, vertical = 4.dp))
                        }
                    }
                }
                items(Workspace.notes().sortedByDescending { it.at }) { n ->
                    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color.White)) {
                        Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("अध्याय ${n.chapter}", fontSize = 10.sp, color = NavyLight, fontWeight = FontWeight.Bold)
                                Text(n.text, fontSize = 12.sp, color = Ink)
                            }
                            IconButton(onClick = {
                                Workspace.saveNotes(Workspace.notes().filter { it.id != n.id && it.text != n.text && it.at != n.at })
                                tick++
                            }) { Icon(Icons.Filled.Delete, null, tint = Red, modifier = Modifier.size(18.dp)) }
                        }
                    }
                }
            }
            1 -> LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Text("बुकमार्क किए गए अध्याय", fontSize = 11.5.sp, color = Color(0xFF5B6675)) }
                items(Workspace.bookmarks()) { bm ->
                    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color.White)) {
                        Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Filled.Bookmark, null, tint = Gold, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Column(Modifier.weight(1f)) {
                                Text(bm.label, fontSize = 12.sp, color = Ink)
                                Text("अध्याय ${bm.chapter} • ${bm.section}", fontSize = 10.sp, color = Color(0xFF5B6675))
                            }
                            IconButton(onClick = {
                                Workspace.saveBookmarks(Workspace.bookmarks().filter { it != bm }); tick++
                            }) { Icon(Icons.Filled.Delete, null, tint = Red, modifier = Modifier.size(18.dp)) }
                        }
                    }
                }
                item {
                    Button(onClick = {
                        val c = BookStore.book.chapters.random()
                        Workspace.saveBookmarks(Workspace.bookmarks() + Bookmark(c.num, c.sections.firstOrNull()?.title ?: "", "अध्याय ${c.num} — ${c.title}"))
                        tick++
                    }) { Text("नमूना बुकमार्क जोड़ें") }
                }
            }
            2 -> LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                item {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        OutlinedTextField(planDraft, { planDraft = it }, label = { Text("आज का लक्ष्य", fontSize = 11.sp) }, modifier = Modifier.weight(1f))
                        IconButton(onClick = {
                            if (planDraft.isNotBlank()) {
                                Workspace.savePlan(Workspace.plan() + PlanItem(text = planDraft.trim(), at = System.currentTimeMillis()))
                                planDraft = ""; tick++
                            }
                        }) { Icon(Icons.Filled.Add, null, tint = Navy) }
                    }
                }
                items(Workspace.plan().sortedBy { it.done }) { p ->
                    Row(Modifier.fillMaxWidth().background(Color.White, RoundedCornerShape(8.dp)).padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(if (p.done) Icons.Filled.Check else Icons.Filled.Star, null,
                            tint = if (p.done) Green else Color(0xFFB0B8C4), modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(p.text, fontSize = 12.sp, color = if (p.done) Color(0xFF8A93A3) else Ink, modifier = Modifier.weight(1f))
                        TextButton(onClick = {
                            Workspace.savePlan(Workspace.plan().map { if (it == p) it.copy(done = !it.done) else it })
                            tick++
                        }) { Text(if (p.done) "पूर्ण" else "हो गया", fontSize = 10.5.sp) }
                    }
                }
            }
            else -> LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Text("आपकी प्रगति", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Navy) }
                item {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        StatChip("${Workspace.mcqAttempted}", "प्रयास", Navy, Modifier.weight(1f))
                        StatChip("${Workspace.mcqCorrect}", "सही", Green, Modifier.weight(1f))
                        StatChip("${if (Workspace.mcqAttempted == 0) 0 else Workspace.mcqCorrect * 100 / Workspace.mcqAttempted}%", "सटीकता", Gold, Modifier.weight(1f))
                    }
                }
                item {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        StatChip("${Workspace.readChapters().size}", "अध्याय पढ़े", NavyLight, Modifier.weight(1f))
                        StatChip("${Workspace.streak}", "दिन स्ट्रीक", Green, Modifier.weight(1f))
                        StatChip("${Workspace.notes().size}", "नोट्स", Purple, Modifier.weight(1f))
                    }
                }
                item {
                    Text("निर्यात / आयात", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Navy)
                }
                item {
                    Button(onClick = {
                        val json = "notes=${Workspace.notes().size};bookmarks=${Workspace.bookmarks().size};plan=${Workspace.plan().size};" +
                            "attempted=${Workspace.mcqAttempted};correct=${Workspace.mcqCorrect};streak=${Workspace.streak}"
                        val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                        cm.setPrimaryClip(ClipData.newPlainText("workspace", json))
                    }) { Text("प्रगति क्लिपबोर्ड पर कॉपी करें") }
                }
            }
        }
    }
}

// ------------------------------------------------------------------ settings

@Composable
private fun SettingsScreen(onBack: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var key by remember { mutableStateOf(Workspace.apiKey) }
    var base by remember { mutableStateOf(Workspace.baseUrl) }
    var model by remember { mutableStateOf(Workspace.model) }
    var url by remember { mutableStateOf(Workspace.updateUrl) }
    var query by remember { mutableStateOf(Workspace.newsQuery) }
    var auto by remember { mutableStateOf(Workspace.autoUpdate) }
    var msg by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
            Text("सेटिंग", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
            Text("AI कुंजी • डेटा अपडेट • न्यूज़ स्रोत", fontSize = 11.sp, color = Color(0xFFC9D6EA))
        }
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("AI कुंजी (OpenAI-संगत endpoint)", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Navy)
            OutlinedTextField(key, { key = it }, label = { Text("API key", fontSize = 11.sp) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(base, { base = it }, label = { Text("Base URL", fontSize = 11.sp) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(model, { model = it }, label = { Text("Model", fontSize = 11.sp) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Button(onClick = {
                Workspace.apiKey = key; Workspace.baseUrl = base; Workspace.model = model
                msg = "सहेजा गया ✓"
            }) { Text("सहेजें") }

            HorizontalDivider()
            Text("डेटा अपडेट व न्यूज़", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Navy)
            OutlinedTextField(url, { url = it }, label = { Text("JSON अपडेट URL", fontSize = 11.sp) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(query, { query = it }, label = { Text("न्यूज़ खोज", fontSize = 11.sp) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Row(verticalAlignment = Alignment.CenterVertically) {
                Switch(auto, { auto = it })
                Spacer(Modifier.width(8.dp))
                Text("स्वतः अपडेट जाँच (हर 6 घंटे)", fontSize = 11.5.sp, color = Ink)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    Workspace.updateUrl = url; Workspace.newsQuery = query; Workspace.autoUpdate = auto
                    msg = "सेटिंग सहेजी गई ✓"
                }) { Text("सहेजें") }
                Button(onClick = {
                    busy = true
                    scope.launch {
                        msg = try {
                            val json = Net.getText(Workspace.updateUrl)
                            if (BookStore.applyRemote(ctx, json)) "नया डेटा मिला • संस्करण ${BookStore.book.version} ✓"
                            else "आपका डेटा पहले से नवीनतम है (${BookStore.book.version})"
                        } catch (e: Exception) {
                            "अपडेट विफल: ${e.message ?: "नेटवर्क त्रुटि"}"
                        }
                        Workspace.lastUpdateCheck = System.currentTimeMillis()
                        busy = false
                    }
                }, enabled = !busy) { Text(if (busy) "जाँच रहे हैं…" else "अभी जाँचें") }
            }
            if (msg.isNotBlank()) Text(msg, fontSize = 11.5.sp, color = Green)
            HorizontalDivider()
            Text("ऐप जानकारी", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = Navy)
            Text("संस्करण ${BookStore.book.version} • ${BookStore.book.stats.chapters} अध्याय • ${BookStore.book.stats.mcq} प्रश्न • स्रोत: ${BookStore.source}",
                fontSize = 11.sp, color = Color(0xFF5B6675))
            TextButton(onClick = {
                Workspace.saveNotes(emptyList()); Workspace.saveBookmarks(emptyList())
                Workspace.savePlan(emptyList()); Workspace.mcqAttempted = 0; Workspace.mcqCorrect = 0
                msg = "डेटा साफ़ किया गया"
            }) { Text("सारा डेटा साफ़ करें", color = Red, fontSize = 11.sp) }
        }
    }
}

// ------------------------------------------------------------------ news

@Composable
private fun NewsScreen(onBack: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var news by remember { mutableStateOf<List<NewsItem>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var err by remember { mutableStateOf("") }
    var query by remember { mutableStateOf(Workspace.newsQuery) }

    fun load() {
        scope.launch {
            loading = true; err = ""
            news = try {
                Net.news(query)
            } catch (e: Exception) {
                err = e.message ?: "नेटवर्क त्रुटि"; emptyList()
            }
            loading = false
        }
    }
    LaunchedEffect(Unit) { load() }

    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().background(Navy).padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null, tint = Color.White) }
                Text("ताज़ा समसामयिकी", fontSize = 18.sp, fontWeight = FontWeight.ExtraBold, color = Color.White)
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                OutlinedTextField(query, { query = it }, singleLine = true, modifier = Modifier.weight(1f))
                IconButton(onClick = { Workspace.newsQuery = query; load() }) { Icon(Icons.Filled.Refresh, "ताज़ा करें", tint = Gold) }
            }
            Text("Google News RSS • ${news.size} समाचार", fontSize = 10.5.sp, color = Color(0xFFC9D6EA))
        }
        if (loading) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = Navy) }
        } else if (err.isNotBlank()) {
            Column(Modifier.padding(20.dp)) {
                Text("समाचार लोड नहीं हो सके", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Red)
                Text(err, fontSize = 11.5.sp, color = Color(0xFF5B6675))
                Button(onClick = { load() }) { Text("फिर कोशिश करें") }
            }
        } else {
            LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(news.size) { i ->
                    val n = news[i]
                    Card(Modifier.fillMaxWidth().clickable {
                        runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(n.link))) }
                    }, colors = CardDefaults.cardColors(containerColor = Color.White)) {
                        Column(Modifier.padding(10.dp)) {
                            Text(n.title, fontSize = 12.5.sp, fontWeight = FontWeight.SemiBold, color = Ink, maxLines = 3, overflow = TextOverflow.Ellipsis)
                            Text("${n.source} • ${n.date}", fontSize = 10.sp, color = Color(0xFF5B6675), modifier = Modifier.padding(top = 3.dp))
                        }
                    }
                }
            }
        }
    }
}