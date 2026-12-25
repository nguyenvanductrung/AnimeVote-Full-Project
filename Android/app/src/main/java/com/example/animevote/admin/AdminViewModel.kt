package com.example.animevote.admin

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.animevote.data.AdminSessionStore
import com.example.animevote.network.ApiException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

enum class AdminScreen { LOGIN, DASHBOARD, ORDERS, DETAIL }

data class AdminUiState(
    val screen: AdminScreen = AdminScreen.LOGIN,
    val user: AdminUser? = null,
    val busy: Boolean = false,
    val message: String? = null,
    val period: String = "today",
    val dashboard: AdminDashboard? = null,
    val statusFilter: String = "",
    val query: String = "",
    val page: Int = 1,
    val orderPage: AdminOrderPage? = null,
    val periodStart: String? = null,
    val periodEnd: String? = null,
    val selectedOrderId: Long? = null,
    val detail: AdminOrder? = null,
)

class AdminViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = AdminRepository()
    private val session = AdminSessionStore(application)
    private var token: String? = null
    private val mutableState = MutableStateFlow(AdminUiState())
    val state: StateFlow<AdminUiState> = mutableState.asStateFlow()

    init {
        viewModelScope.launch {
            val saved = session.token() ?: return@launch
            try {
                val user = repository.verify(saved)
                token = saved
                mutableState.value = mutableState.value.copy(
                    screen = AdminScreen.DASHBOARD,
                    user = user,
                )
                loadDashboard("today")
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                if (error is ApiException && error.code == 401) {
                    session.clear()
                } else {
                    token = saved
                    mutableState.value = mutableState.value.copy(
                        message = "Không thể kiểm tra phiên quản trị. Hãy đăng nhập lại khi có mạng.",
                    )
                }
            }
        }
    }

    fun login(email: String, password: String) {
        viewModelScope.launch {
            mutableState.value = mutableState.value.copy(busy = true, message = null)
            try {
                val (newToken, user) = repository.login(email.trim(), password)
                session.save(newToken)
                token = newToken
                mutableState.value = AdminUiState(
                    screen = AdminScreen.DASHBOARD,
                    user = user,
                    busy = true,
                )
                loadDashboard("today")
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                mutableState.value = mutableState.value.copy(
                    busy = false,
                    message = error.message ?: "Không thể đăng nhập quản trị.",
                )
            }
        }
    }

    fun showDashboard(period: String = mutableState.value.period) {
        mutableState.value = mutableState.value.copy(screen = AdminScreen.DASHBOARD)
        loadDashboard(period)
    }

    private fun loadDashboard(period: String) {
        val currentToken = token ?: return
        viewModelScope.launch {
            mutableState.value = mutableState.value.copy(
                screen = AdminScreen.DASHBOARD,
                period = period,
                busy = true,
                message = null,
            )
            try {
                val dashboard = repository.dashboard(currentToken, period)
                mutableState.value = mutableState.value.copy(
                    busy = false,
                    dashboard = dashboard,
                    periodStart = dashboard.period_start_utc,
                    periodEnd = dashboard.period_end_utc,
                )
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                handleRequestError(error)
            }
        }
    }

    fun showOrders(
        status: String = "",
        query: String = "",
        page: Int = 1,
        periodStart: String? = null,
        periodEnd: String? = null,
    ) {
        val currentToken = token ?: return
        mutableState.value = mutableState.value.copy(
            screen = AdminScreen.ORDERS,
            statusFilter = status,
            query = query,
            page = page,
            periodStart = periodStart,
            periodEnd = periodEnd,
            busy = true,
            message = null,
        )
        viewModelScope.launch {
            try {
                val results = repository.orders(
                    currentToken, status, query, page, periodStart, periodEnd,
                )
                mutableState.value = mutableState.value.copy(
                    busy = false,
                    page = results.page,
                    orderPage = results,
                )
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                handleRequestError(error)
            }
        }
    }

    fun showOrder(orderId: Long) {
        val currentToken = token ?: return
        mutableState.value = mutableState.value.copy(
            screen = AdminScreen.DETAIL,
            selectedOrderId = orderId,
            busy = true,
            message = null,
        )
        viewModelScope.launch {
            try {
                val order = repository.order(currentToken, orderId)
                mutableState.value = mutableState.value.copy(busy = false, detail = order)
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                if (error is ApiException && error.code == 404) {
                    mutableState.value = mutableState.value.copy(
                        screen = AdminScreen.ORDERS,
                        busy = false,
                        message = "Đơn hàng không còn tồn tại.",
                    )
                    reloadOrders()
                } else {
                    handleRequestError(error)
                }
            }
        }
    }

    fun updateStatus(status: String) {
        val currentToken = token ?: return
        val currentOrder = mutableState.value.detail ?: return
        viewModelScope.launch {
            mutableState.value = mutableState.value.copy(busy = true, message = null)
            try {
                val updated = repository.updateStatus(currentToken, currentOrder, status)
                mutableState.value = mutableState.value.copy(
                    busy = false,
                    detail = updated,
                    message = "Đã cập nhật trạng thái đơn hàng.",
                )
                refreshDashboardInBackground(currentToken)
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                if (error is ApiException && error.code == 401) {
                    expireSession()
                } else if (error is ApiException && error.code == 404) {
                    mutableState.value = mutableState.value.copy(
                        screen = AdminScreen.ORDERS,
                        busy = false,
                        message = "Đơn hàng không còn tồn tại.",
                    )
                    reloadOrders()
                } else if (error is ApiException && error.code in 400..499 && error.code != 409) {
                    mutableState.value = mutableState.value.copy(
                        busy = false,
                        message = error.message ?: "Không thể cập nhật trạng thái.",
                    )
                } else {
                    reloadAfterUncertainUpdate(currentToken, currentOrder.id, error)
                }
            }
        }
    }

    private suspend fun reloadAfterUncertainUpdate(currentToken: String, orderId: Long, error: Exception) {
        try {
            val fresh = repository.order(currentToken, orderId)
            mutableState.value = mutableState.value.copy(
                busy = false,
                detail = fresh,
                message = "Đã tải lại trạng thái hiện tại. ${error.message.orEmpty()}".trim(),
            )
        } catch (reloadError: Exception) {
            if (reloadError is ApiException && reloadError.code == 401) {
                expireSession()
            } else {
                mutableState.value = mutableState.value.copy(
                    busy = false,
                    message = "Chưa thể xác nhận trạng thái mới. Hãy tải lại đơn trước khi thử tiếp.",
                )
            }
        }
    }

    private fun refreshDashboardInBackground(currentToken: String) {
        viewModelScope.launch {
            runCatching { repository.dashboard(currentToken, mutableState.value.period) }
                .onSuccess { dashboard ->
                    mutableState.value = mutableState.value.copy(
                        dashboard = dashboard,
                        periodStart = dashboard.period_start_utc,
                        periodEnd = dashboard.period_end_utc,
                    )
                }
                .onFailure { if (it is ApiException && it.code == 401) expireSession() }
        }
    }

    fun refreshCurrentScreen() {
        when (mutableState.value.screen) {
            AdminScreen.DASHBOARD -> loadDashboard(mutableState.value.period)
            AdminScreen.ORDERS -> reloadOrders()
            AdminScreen.DETAIL -> mutableState.value.selectedOrderId?.let(::showOrder)
            AdminScreen.LOGIN -> Unit
        }
    }

    private fun reloadOrders(message: String? = null) {
        val current = mutableState.value
        val visibleMessage = message ?: current.message
        showOrders(current.statusFilter, current.query, current.page,
                   current.periodStart, current.periodEnd)
        if (visibleMessage != null) {
            mutableState.value = mutableState.value.copy(message = visibleMessage)
        }
    }

    fun logout() {
        val currentToken = token
        token = null
        viewModelScope.launch {
            try {
                if (currentToken != null) repository.logout(currentToken)
            } catch (_: Exception) {
                // Clear local access even if the server is unavailable.
            } finally {
                session.clear()
                mutableState.value = AdminUiState(message = "Đã đăng xuất quản trị.")
            }
        }
    }

    private fun handleRequestError(error: Exception) {
        if (error is ApiException && error.code == 401) {
            expireSession()
            return
        }
        mutableState.value = mutableState.value.copy(
            busy = false,
            message = error.message ?: "Không thể tải dữ liệu. Hãy thử lại.",
        )
    }

    private fun expireSession() {
        token = null
        session.clear()
        mutableState.value = AdminUiState(message = "Phiên quản trị đã hết hạn. Hãy đăng nhập lại.")
    }
}
