package com.example.animevote.network

import com.example.animevote.BuildConfig
import com.google.gson.*
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit

interface ApiService {
    @GET suspend fun get(@Url path: String, @Header("Authorization") auth: String?): Response<JsonElement>
    @POST suspend fun post(@Url path: String, @Header("Authorization") auth: String?, @Body body: JsonObject, @Header("Idempotency-Key") key: String?): Response<JsonElement>
    @PUT suspend fun put(@Url path: String, @Header("Authorization") auth: String?, @Body body: JsonObject): Response<JsonElement>
}
class ApiException(val code: Int, message: String): Exception(message)
object RetrofitClient {
    private val client = OkHttpClient.Builder().retryOnConnectionFailure(false)
        .connectTimeout(15,TimeUnit.SECONDS).readTimeout(20,TimeUnit.SECONDS).build()
    private val api = Retrofit.Builder().baseUrl(BuildConfig.API_BASE_URL).client(client)
        .addConverterFactory(GsonConverterFactory.create()).build().create(ApiService::class.java)
    suspend fun request(method: String, path: String, token: String?, body: JsonObject = JsonObject(), key: String? = null): JsonElement {
        val auth = token?.let { "Bearer $it" }
        val response = when(method) { "GET" -> api.get(path,auth); "POST" -> api.post(path,auth,body,key); "PUT" -> api.put(path,auth,body); else -> error("Unsupported method") }
        if (!response.isSuccessful) {
            val msg = runCatching { JsonParser.parseString(response.errorBody()?.string() ?: "{}").asJsonObject.get("message").asString }.getOrNull()
            throw ApiException(response.code(),msg ?: "Lỗi HTTP ${response.code()}")
        }
        return response.body() ?: throw ApiException(response.code(),"Máy chủ không trả dữ liệu")
    }
}
fun json(vararg pairs: Pair<String,Any>): JsonObject = JsonObject().apply { pairs.forEach { (k,v) -> when(v) { is Number -> addProperty(k,v); is Boolean -> addProperty(k,v); else -> addProperty(k,v.toString()) } } }
fun JsonObject.str(k: String): String = get(k)?.takeUnless { it.isJsonNull }?.asString ?: ""
fun JsonObject.num(k: String): Long = get(k)?.takeUnless { it.isJsonNull }?.asLong ?: 0L
fun JsonElement.objects(): List<JsonObject> = asJsonArray.map { it.asJsonObject }
