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

/** Encrypts the session token with an Android Keystore key. */
class SessionStore(context: Context) {
    private val prefs=context.getSharedPreferences("session",Context.MODE_PRIVATE)
    private val alias="animevote_session"
    private fun key():SecretKey {
        val store=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(alias,null) as? SecretKey)?.let { return it }
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore").apply {
            init(KeyGenParameterSpec.Builder(alias,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
        }.generateKey()
    }
    fun token():String? {
        val encrypted=prefs.getString("encrypted_token",null)
        if(encrypted==null) {
            val legacy=prefs.getString("token",null) ?: return null
            return if(runCatching { save(legacy,null) }.isSuccess) legacy else null
        }
        return runCatching {
            val bytes=Base64.decode(encrypted,Base64.NO_WRAP)
            val cipher=Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE,key(),GCMParameterSpec(128,bytes.copyOfRange(0,12)))
            String(cipher.doFinal(bytes.copyOfRange(12,bytes.size)),Charsets.UTF_8)
        }.getOrElse { save(null,null); null }
    }
    fun identity():String? = prefs.getString("identity",null)
    fun identify(userId:Long) { prefs.edit().putString("identity",userId.toString()).apply() }
    fun save(token:String?, userId:Long?) {
        if(token==null) { prefs.edit().clear().apply(); return }
        val cipher=Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE,key()) }
        val encrypted=Base64.encodeToString(cipher.iv+cipher.doFinal(token.toByteArray(Charsets.UTF_8)),Base64.NO_WRAP)
        prefs.edit().remove("token").putString("encrypted_token",encrypted).apply {
            if(userId!=null) putString("identity",userId.toString())
        }.apply()
    }
}
