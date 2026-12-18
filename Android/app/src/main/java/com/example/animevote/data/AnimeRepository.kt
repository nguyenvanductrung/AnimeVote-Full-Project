package com.example.animevote.data

import android.content.Context
import com.example.animevote.network.ApiException
import com.example.animevote.network.RetrofitClient
import com.google.gson.Gson
import com.google.gson.JsonElement
import com.google.gson.JsonObject
import java.security.MessageDigest
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Keeps uncertain writes across process death so a retry uses the original key. */
class AnimeRepository(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences("pending_writes", Context.MODE_PRIVATE)
    private val session = SessionStore(context.applicationContext)
    val gson = Gson()
    private fun slot(token: String?, path: String): String =
        MessageDigest.getInstance("SHA-256").digest("${session.identity() ?: token}:$path".toByteArray()).joinToString("") { "%02x".format(it) }
    fun pending(token: String?, path: String): JsonObject? =
        prefs.getString(slot(token,path), null)?.let { gson.fromJson(it, JsonObject::class.java).getAsJsonObject("body") }
    fun acknowledge(token:String?, path:String) {
        if(path in setOf("api/votes","api/orders")) prefs.edit().remove(slot(token,path)).apply()
    }

    suspend fun request(method: String, path: String, token: String?, body: JsonObject): JsonElement {
        val protectedWrite = method == "POST" && path in setOf("api/votes", "api/orders")
        if (!protectedWrite) return RetrofitClient.request(method,path,token,body)
        val slot = slot(token,path)
        val key = withContext(Dispatchers.IO) {
            val existing = prefs.getString(slot,null)?.let { gson.fromJson(it,JsonObject::class.java) }
            if (existing != null && existing.getAsJsonObject("body") != body)
                throw ApiException(409,"Có yêu cầu chưa xác nhận. Hãy kiểm tra yêu cầu trước.")
            existing?.get("key")?.asString ?: UUID.randomUUID().toString().also {
                check(prefs.edit().putString(slot,gson.toJson(JsonObject().apply {
                    addProperty("key",it); add("body",body)
                })).commit())
            }
        }
        try {
            return RetrofitClient.request(method,path,token,body,key)
        } catch (e: ApiException) {
            if (e.code in 400..499 && e.code !in setOf(401,429)) withContext(Dispatchers.IO) { prefs.edit().remove(slot).commit() }
            throw e
        } catch (e: CancellationException) { throw e }
    }
    suspend fun <T> get(path: String, token: String?, type: Class<T>): T =
        gson.fromJson(RetrofitClient.request("GET",path,token),type)
}
