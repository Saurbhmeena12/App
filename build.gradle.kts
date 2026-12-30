// Root build script.
//
// This project is a single-module Android app: all application configuration
// (android {} block, dependencies, signing) lives in app/build.gradle.kts.
// Plugin versions come from gradle/libs.versions.toml, so the root script only
// declares them with `apply false` to keep a single resolved version per plugin.
plugins {
  alias(libs.plugins.android.application) apply false
  alias(libs.plugins.kotlin.compose) apply false
  alias(libs.plugins.google.devtools.ksp) apply false
  alias(libs.plugins.roborazzi) apply false
  alias(libs.plugins.secrets) apply false
}
