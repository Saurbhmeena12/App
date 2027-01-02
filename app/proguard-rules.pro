# Add project specific ProGuard rules here.
# You can control the set of applied configuration files using the
# proguardFiles setting in build.gradle.
#
# For more details, see
#   http://developer.android.com/guide/developing/tools/proguard.html

# If your project uses WebView with JS, uncomment the following
# and specify the fully qualified class name to the JavaScript interface
# class:
#-keepclassmembers class fqcn.of.javascript.interface.for.webview {
#   public *;
#}

# Uncomment this to preserve the line number information for
# debugging stack traces.
#-keepattributes SourceFile,LineNumberTable

# If you keep the line number information, uncomment this to
# hide the original source file name.
#-renamesourcefileattribute SourceFile

# --- समसामयिकी 2026: Moshi + data classes are resolved reflectively ---
-keep class com.squareup.moshi.** { *; }
-keep class com.example.ca.** { *; }
-keep class kotlin.Metadata { *; }
-keepclassmembers class com.example.ca.** { *; }
-dontwarn kotlin.reflect.**
-dontwarn com.squareup.moshi.**

# --- OkHttp optional TLS providers are absent from the APK ---
-dontwarn org.bouncycastle.**
-dontwarn org.conscrypt.**
-dontwarn org.openjsse.**
-dontwarn okhttp3.internal.platform.**
-dontwarn ok3.**
