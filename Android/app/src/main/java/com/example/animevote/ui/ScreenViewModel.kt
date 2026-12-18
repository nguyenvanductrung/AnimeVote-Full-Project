package com.example.animevote.ui

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel

sealed interface UiState<out T> {
    data object Loading : UiState<Nothing>
    data object Empty : UiState<Nothing>
    data class Success<T>(val data: T) : UiState<T>
    data class Error(val message: String, val code:Int?=null) : UiState<Nothing>
}

class ScreenViewModel(private val saved: SavedStateHandle) : ViewModel() {
    fun save(key: String, value: String) { saved[key] = value }
    fun read(key: String, default: String = ""): String = saved[key] ?: default
    fun snapshot() { saved["screenActive"] = true }
    fun hasSnapshot(): Boolean = saved["screenActive"] ?: false
}
