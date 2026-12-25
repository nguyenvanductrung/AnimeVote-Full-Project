package com.example.animevote.data

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Keeps the administrator session separate from the customer's encrypted session. */
class AdminSessionStore(context: Context) {
    private val preferences = context.applicationContext
        .getSharedPreferences("android_admin_session", Context.MODE_PRIVATE)
    private val keyAlias = "animevote_android_admin_session"

    private fun key(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (keyStore.getKey(keyAlias, null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
            .apply {
                init(KeyGenParameterSpec.Builder(
                    keyAlias,
                    KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
                ).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .build())
            }.generateKey()
    }

    fun token(): String? {
        val saved = preferences.getString("encrypted_token", null) ?: return null
        return runCatching {
            val encrypted = Base64.decode(saved, Base64.NO_WRAP)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(
                Cipher.DECRYPT_MODE,
                key(),
                GCMParameterSpec(128, encrypted.copyOfRange(0, 12)),
            )
            String(cipher.doFinal(encrypted.copyOfRange(12, encrypted.size)), Charsets.UTF_8)
        }.getOrElse {
            clear()
            null
        }
    }

    fun save(token: String?) {
        if (token == null) {
            clear()
            return
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            .apply { init(Cipher.ENCRYPT_MODE, key()) }
        val encrypted = Base64.encodeToString(
            cipher.iv + cipher.doFinal(token.toByteArray(Charsets.UTF_8)),
            Base64.NO_WRAP,
        )
        preferences.edit().putString("encrypted_token", encrypted).apply()
    }

    fun clear() {
        preferences.edit().clear().apply()
    }
}
