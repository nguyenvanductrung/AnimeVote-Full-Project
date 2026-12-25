package com.example.animevote.admin

import android.net.Uri
import com.example.animevote.network.RetrofitClient
import com.example.animevote.network.json
import com.google.gson.Gson
import com.google.gson.JsonObject

data class AdminUser(val id: Long, val name: String, val email: String)

data class AdminOrderSummary(
    val id: Long,
    val status: String,
    val created_at: String,
    val customer: String,
    val total_price_vnd: Long,
)

data class AdminCounts(
    val orders: Int,
    val pending: Int,
    val confirmed: Int,
    val shipping: Int,
    val completed: Int,
    val cancelled: Int,
)

data class AdminDashboard(
    val period: String,
    val period_start_utc: String,
    val period_end_utc: String,
    val generated_at_utc: String,
    val counts: AdminCounts,
    val completed_value_vnd: Long,
    val needs_confirmation: Int,
    val shipping_orders: Int,
    val latest_orders: List<AdminOrderSummary>,
)

data class AdminOrderPage(
    val items: List<AdminOrderSummary>,
    val page: Int,
    val page_size: Int,
    val total: Int,
    val pages: Int,
)

data class AdminOrderItem(
    val product_id: Long,
    val product_name: String,
    val quantity: Int,
    val unit_price_vnd: Long,
)

data class AdminAddress(
    val recipient: String?,
    val phone: String?,
    val province: String?,
    val district: String?,
    val ward: String?,
    val detail: String?,
)

data class AdminStatusEvent(
    val status: String,
    val created_at: String,
    val actor: String?,
)

data class AdminOrder(
    val id: Long,
    val items: List<AdminOrderItem>,
    val total_price_vnd: Long,
    val status: String,
    val created_at: String,
    val address_snapshot: AdminAddress?,
    val legacy_address: String?,
    val status_history: List<AdminStatusEvent>,
    val allowed_transitions: List<String>,
)

class AdminRepository {
    private val gson = Gson()
    private val basePath = "api/admin/v1"

    suspend fun login(email: String, password: String): Pair<String, AdminUser> {
        val response = RetrofitClient.request(
            "POST",
            "$basePath/auth/login",
            null,
            json("email" to email, "password" to password),
        ).asJsonObject
        val user = gson.fromJson(response.getAsJsonObject("user"), AdminUser::class.java)
        return response.get("token").asString to user
    }

    suspend fun verify(token: String): AdminUser {
        val response = RetrofitClient.request(
            "GET", "$basePath/auth/session", token,
        ).asJsonObject
        return gson.fromJson(response.getAsJsonObject("user"), AdminUser::class.java)
    }

    suspend fun logout(token: String) {
        RetrofitClient.request("POST", "$basePath/auth/logout", token, JsonObject())
    }

    suspend fun dashboard(token: String, period: String): AdminDashboard {
        val response = RetrofitClient.request(
            "GET", "$basePath/dashboard?period=${Uri.encode(period)}", token,
        )
        return gson.fromJson(response, AdminDashboard::class.java)
    }

    suspend fun orders(
        token: String,
        status: String,
        query: String,
        page: Int,
        periodStart: String? = null,
        periodEnd: String? = null,
    ): AdminOrderPage {
        val parameters = mutableListOf("page=$page")
        if (status.isNotEmpty()) parameters += "status=${Uri.encode(status)}"
        if (query.isNotBlank()) parameters += "q=${Uri.encode(query.trim())}"
        if (periodStart != null && periodEnd != null) {
            parameters += "from_utc=${Uri.encode(periodStart)}"
            parameters += "to_utc=${Uri.encode(periodEnd)}"
        }
        val response = RetrofitClient.request(
            "GET", "$basePath/orders?${parameters.joinToString("&")}", token,
        )
        return gson.fromJson(response, AdminOrderPage::class.java)
    }

    suspend fun order(token: String, id: Long): AdminOrder {
        val response = RetrofitClient.request("GET", "$basePath/orders/$id", token)
        return gson.fromJson(response, AdminOrder::class.java)
    }

    suspend fun updateStatus(
        token: String,
        order: AdminOrder,
        status: String,
    ): AdminOrder {
        val response = RetrofitClient.request(
            "PUT",
            "$basePath/orders/${order.id}/status",
            token,
            json("status" to status, "expected_status" to order.status),
        )
        return gson.fromJson(response, AdminOrder::class.java)
    }
}
