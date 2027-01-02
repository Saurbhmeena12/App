package com.example

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.example.ca.SamasyikiApp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Keep a readable crash report next to the app's data so a failure can be
        // diagnosed instead of showing up as "the app just closes".
        Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
            try {
                java.io.File(applicationContext.filesDir, "ca_crash.txt")
                    .appendText("\n=== ${thread.name} ===\n${throwable.stackTraceToString()}\n")
            } catch (_: Exception) {
            }
        }
        enableEdgeToEdge()
        setContent {
            SamasyikiApp()
        }
    }
}