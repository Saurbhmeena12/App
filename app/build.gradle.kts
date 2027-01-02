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
    // The one and only published build: **no R8 minification**.
    // Minified builds strip the reflection/metadata the Compose + Kotlin runtime
    // needs on some devices, which is the main reason an APK "opens and closes".
    release {
      isMinifyEnabled = false
      isShrinkResources = false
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
  implementation(libs.androidx.compose.ui.tooling.preview)
  implementation(libs.androidx.compose.material.icons.core)
  implementation(libs.androidx.compose.material.icons.extended)
  implementation(libs.androidx.compose.material3)
  implementation(libs.androidx.lifecycle.runtime.compose)
  implementation(libs.androidx.lifecycle.runtime.ktx)
  implementation(libs.androidx.lifecycle.viewmodel.compose)
  implementation(libs.androidx.navigation.compose)
  implementation(libs.kotlinx.coroutines.android)
  implementation(libs.kotlinx.coroutines.core)
  implementation(libs.okhttp)
  debugImplementation(libs.androidx.compose.ui.tooling)
}