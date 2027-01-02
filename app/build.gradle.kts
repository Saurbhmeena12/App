import java.util.Base64

plugins {
  alias(libs.plugins.android.application)
  alias(libs.plugins.kotlin.compose)
  alias(libs.plugins.secrets)
}

android {
  namespace = "com.example"
  compileSdk { version = release(36) { minorApiLevel = 1 } }

  defaultConfig {
    // Kept stable across builds so the APK upgrades in place over older installs.
    applicationId = "com.aistudio.sscprepmastery.klyqps"
    minSdk = 24
    targetSdk = 36
    versionCode = 3
    versionName = "1.2"
  }

  signingConfigs {
    create("debugConfig") {
      // `debug.keystore` is git-ignored, but the repository ships the same key as
      // a base64 blob so the APK is reproducible on any machine or CI agent and
      // upgrades cleanly on the user's phone (same signing key as earlier builds).
      val keystoreFile = File(rootDir, "debug.keystore")
      val keystoreBlob = File(rootDir, "debug.keystore.base64")
      if (!keystoreFile.exists() && keystoreBlob.exists()) {
        keystoreFile.writeBytes(Base64.getMimeDecoder().decode(keystoreBlob.readText()))
      }
      storeFile = keystoreFile
      storePassword = "android"
      keyAlias = "androiddebugkey"
      keyPassword = "android"
    }
  }

  buildTypes {
    // The one and only published build. R8 + resource shrinking are ON: the
    // app is 11.6 MB unminified (mostly 10k material-icons classes + full Compose
    // dex), and a big unminified APK takes many seconds to verify on a low-end
    // phone -> "समसामयिकी 2026 isn't responding" (ANR) on cold start. Minified the
    // same app is ~2 MB and starts fast. All book parsing is hand-written org.json
    // (no Moshi / no kotlin.reflect), so there is no reflection surface for R8 to
    // break; com.example.** and kotlin.Metadata are kept explicitly below.
    release {
      isMinifyEnabled = true
      isShrinkResources = true
      isCrunchPngs = false
      signingConfig = signingConfigs.getByName("debugConfig")
      proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
    }
    debug {
      signingConfig = signingConfigs.getByName("debugConfig")
    }
  }
  compileOptions {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
  }
  buildFeatures {
    compose = true
    buildConfig = true
  }
}

// The Secrets Gradle Plugin reads .env / .env.example (harmless no-op in CI).
secrets {
  propertiesFileName = ".env"
  defaultPropertiesFileName = ".env.example"
}

dependencies {
  implementation(platform(libs.androidx.compose.bom))
  implementation(libs.androidx.activity.compose)
  implementation(libs.androidx.core.ktx)
  implementation(libs.androidx.compose.ui)
  implementation(libs.androidx.compose.ui.graphics)
  implementation(libs.androidx.compose.material.icons.core)
  implementation(libs.androidx.compose.material.icons.extended)
  implementation(libs.androidx.compose.material3)
  implementation(libs.androidx.lifecycle.runtime.compose)
  implementation(libs.androidx.lifecycle.runtime.ktx)
  implementation(libs.kotlinx.coroutines.android)
  implementation(libs.okhttp)
}