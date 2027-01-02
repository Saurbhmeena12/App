# SSC Prep Mastery · समसामयिकी 2026 (Android + Web)

**समसामयिकी 2026** is a single, offline-first app that carries the complete
2026 current-affairs annual book (1 Jan – 31 Dec 2026, Hindi) for SSC / RRB NTPC / RPSC /
UPSC / Banking / Police / Defence aspirants — 27 chapters, 122 sections, 366 MCQs,
22 infographics — plus an AI tutor, live news, automatic data updates and a personal
study workspace.

It ships in two forms from the same data bundle (`app/src/main/assets/current_affairs_2026.json`):

| Form | Where | Notes |
| --- | --- | --- |
| 🌐 **Web app (PWA)** | **https://saurbhmeen12.github.io/App/** | Works in any phone browser, installable to the home screen, offline via service worker — no APK, no Play Protect, no install prompt |
| 📄 **One-file HTML** | https://github.com/Saurbhmeena12/App/releases/latest/download/Samasyiki-2026.html | The whole app inside a single 530 KB file — copy it to the phone, open it in Chrome, works offline, no hosting needed |
| 📱 **Android APK** | https://github.com/Saurbhmeena12/App/releases/latest/download/Samasyiki-2026.apk | 1.4 MB R8-minified build, Android 7.0+ (minSdk 24) |

---

## 🌐 Web app — open it right now

**https://saurbhmeen12.github.io/App/**

* Reads the same 27-chapter book, same 366 MCQs, same infographics.
* On a phone: **Chrome ⋯ → "Add to Home screen"** — it then behaves like a normal app
  (own icon, full screen) and keeps working **offline** (service worker caches the book).
* Same features as the Android app: reader, chapter list, instant search, MCQ practice,
  AI tutor (bring your own key), Google News headlines, notes / bookmarks / planner / stats
  in local storage.
* **No install, no Play Protect, no minSdk limit** — if the APK will not start on your
  phone, the web app always does.
* The same app is also shipped as **`Samasyiki-2026.html`** (release asset) — one file,
  no server, works offline.

### Install on your phone
1. Open the link above in Chrome.
2. Menu **⋯** → *Add to Home screen* (or *Install app*).
3. Open **समसामयिकी 2026** from the home screen.

---

## 📱 Android APK (direct link)

**https://github.com/Saurbhmeena12/App/releases/latest/download/Samasyiki-2026.apk**

One APK, signed, Android 7.0+ (minSdk 24), 1.4 MB (R8-minified + resource-shrunk).
Works offline for everything except the AI chat / news / auto-update (those need internet).

### Install on your phone
1. Tap the link above with your phone browser → the file `Samasyiki-2026.apk` downloads.
2. Open it. When Android asks *"Install unknown apps"*, allow your browser/files app.
3. If **Play Protect** shows *"Unsafe app blocked"*, tap **Install anyway** — the app is
   self-signed (not from Play Store), so that warning is expected.
4. Open **समसामयिकी 2026** from the app drawer.

### If it still won't open
| Symptom | Fix |
| --- | --- |
| "App not installed" | Android version below 7.0, or not enough storage. Check *Settings → Apps → Storage*. |
| "Unsafe app blocked" / "Blocked by Play Protect" | Tap **Install anyway** (or *Play Store → Profile → Play Protect → Scan → Settings → turn off* while installing). |
| Downloads then nothing happens | The file was renamed/truncated by a messenger (WhatsApp/Telegram). Download it with **Chrome** directly from the link, then open from *Files → Downloads*. |
| Icon shows but app closes / "isn't responding" | Use the **web app** link above — same book, no install needed. |

---

## ✨ What's inside

| Area | Details |
| --- | --- |
| **Book** | 27 chapters · 122 sections · 366 MCQs · 22 infographics, bundled as `app/src/main/assets/current_affairs_2026.json` (≈490 KB) |
| **Reader** | paragraphs, bullets, colour-coded boxes (red / blue / green / orange / purple), tables, MCQ cards, timelines, bar & column infographics |
| **Practice** | per-chapter MCQ quiz with instant answer + explanation, score, accuracy tracking |
| **AI tutor** | OpenAI-compatible chat (Gemini / OpenAI / any compatible endpoint — key in *Settings*); keyword retrieval over the book, with an offline extractive answer when no key is set |
| **Auto-update** | on launch (6-hour throttle) and manually from *Settings → अभी जाँचें*: downloads a newer JSON bundle, caches it, switches to it |
| **News** | Google News RSS feed (query configurable in *Settings*) — current-affairs headlines that open in the browser |
| **Workspace** | notes per chapter, bookmarks, daily planner, streak + accuracy stats, clipboard export, reset |

### Screens
Home · Chapters · Search · AI · Workspace · Settings · News · Reader · Quiz

---

## 🗂 Repository layout

```
web/                                    the PWA (same book, runs in any phone browser)
  index.html                            app shell + mobile-first styles
  app.js                                all views: home, chapters, reader, search, quiz, AI, workspace, news, settings
  book.json                             the bundled book (generated from content/, same as the Android asset)
  standalone.html                       single-file build of the whole app (generated by tools/build_web_standalone.py)
  manifest.webmanifest + sw.js          installable + offline caching
  icons/                                192/512 px launcher icons
app/                                    the Android app — the only built module
  build.gradle.kts                      android config, signing, dependencies
  proguard-rules.pro                    keep rules (build is NOT minified, see below)
  src/main/AndroidManifest.xml
  src/main/assets/current_affairs_2026.json   the bundled book (generated, see below)
  src/main/java/com/example/
    MainActivity.kt                     entry point + crash log
    ca/Core.kt                          book models, org.json parser, store, workspace, network
    ca/Ai.kt                            AI tutor logic + offline fallback
    ca/App.kt                           Compose UI (all screens)
  src/main/res/                         icon, strings, theme, backup rules
content/                                27 Hindi book chapters (source DSL, .txt)
tools/
  build_app_data.py                     content/*.txt  ->  app JSON bundle
  build_web_standalone.py               index.html + app.js + book.json -> one offline html file
  serve_pdf.py                          tiny static server for the PDF download page
  pdfbook/                              reportlab engine that renders the print PDF
  fonts/                                DejaVu + Noto (Latin / Devanagari) fonts
research/notes_2026.md                  verified 2026 facts + sources
.github/workflows/android.yml           builds the APK, publishes the release
.github/workflows/pages.yml             publishes web/ to GitHub Pages
gradle/libs.versions.toml               single source of truth for library versions
debug.keystore.base64                   signing key blob (decoded on demand)
legacy/learning-app/                    archived unrelated prototype — NOT built, NOT shipped
```

### Deliberately removed
* `app/src/main/java/com/example/data/**` and `app/src/main/java/com/example/ui/**` — the
  old Room/Retrofit/Moshi prototype screens. Nothing in the shipped app referenced them,
  and they dragged Room, Retrofit, Moshi and KSP codegen into every build (≈6 MB of APK
  and the reflection code that could crash a minified build).
* `app/src/test/**`, `app/src/androidTest/**` — placeholder/Roborazzi screenshot tests of
  that same deleted UI.
* `.build-outputs/app-debug.apk` — a 10-byte placeholder that looked like a real APK.
* `.github/workflows/blank.yml` — the GitHub starter "echo hello" workflow.
* Dependencies: room, moshi, retrofit + converter-moshi, ksp, roborazzi, robolectric,
  coil, datastore, accompanist, camera, play-services, firebase.

---

## 🛠 Build it yourself

Requirements: JDK 17+, Android SDK 36, Gradle **9.3.1+** (AGP 9.1.1 minimum).
No Gradle wrapper is committed — use a local `gradle` or generate one
(`gradle wrapper --gradle-version 9.3.1`).

```bash
gradle :app:assembleRelease        # -> app/build/outputs/apk/release/app-release.apk
```

### Why no R8 minification?
`release` is deliberately **not** minified (`isMinifyEnabled = false`). Minified builds
strip runtime metadata/reflection paths that Kotlin + Compose need, which on some OEM
ROMs shows up as "the app closes immediately after opening". The trade-off is a larger
APK, and reliability — the reason this project ships one build type.

### Signing
`debug.keystore` is git-ignored, but `debug.keystore.base64` is committed; the build
decodes it to `debug.keystore` automatically (alias `androiddebugkey`, password
`android`). The same key is used for every build, so an install updates in place
instead of conflicting.

### Data bundle
`app/src/main/assets/current_affairs_2026.json` is generated from `content/*.txt`:

```bash
.venv/bin/python tools/build_app_data.py     # or python3, see tools/pdfbook/README.md
```

CI runs the same script before every build, so the APK always matches the sources.

---

## ⚙️ CI & releases

`.github/workflows/android.yml` runs on every push/PR:

1. `tools/build_app_data.py` regenerates the book JSON,
2. `gradle assembleRelease` builds the APK (compiler errors are echoed as `::error::`
   check annotations so they are readable without downloading logs),
3. the APK is uploaded as a build artifact,
4. on `push`, a release `apk-<timestamp>` is created with the single asset
   **`Samasyiki-2026.apk`** and older `apk-*` releases are deleted.

`releases/latest/download/Samasyiki-2026.apk` therefore always serves the newest build.

---

## 📄 The print book

`tools/pdfbook/build.py` renders the same content into the 126-page A4 print PDF
(`build/current_affairs_2026.pdf`, colour-coded boxes, 366 MCQs, 22 diagrams).
See `tools/pdfbook/README.md` for the build/validate commands.

---

## 🧾 Notes

* `legacy/learning-app/` is an old, unrelated "Learning App" sample that used to live in
  the root source set. It is excluded from the Gradle build and kept for reference only —
  see `legacy/learning-app/README.md`.
* The Gemini/OpenAI API key is entered in the app's *Settings* screen (no key is shipped
  in the repository); `.env` / `.env.example` are only read by the Secrets Gradle Plugin
  and are not required to build.