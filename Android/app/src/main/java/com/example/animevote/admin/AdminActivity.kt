package com.example.animevote.admin

import android.os.Bundle
import android.os.SystemClock
import android.view.View
import android.view.ViewGroup
import android.view.Gravity
import android.view.inputmethod.EditorInfo
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.OnBackPressedCallback
import androidx.activity.viewModels
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import android.app.AlertDialog
import androidx.activity.ComponentActivity
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.example.animevote.R
import com.example.animevote.databinding.ActivityAdminDashboardBinding
import com.example.animevote.databinding.ActivityAdminLoginBinding
import com.example.animevote.databinding.ActivityAdminOrderDetailBinding
import com.example.animevote.databinding.ActivityAdminOrdersBinding
import kotlinx.coroutines.launch
import android.text.SpannableString
import android.text.Spanned
import android.text.style.AbsoluteSizeSpan
import android.text.style.StyleSpan
import android.graphics.Typeface
import java.text.NumberFormat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

class AdminActivity : ComponentActivity() {
    private val viewModel: AdminViewModel by viewModels()
    private var displayedScreen: AdminScreen? = null
    private var dashboardBinding: ActivityAdminDashboardBinding? = null
    private var loginBinding: ActivityAdminLoginBinding? = null
    private var detailBinding: ActivityAdminOrderDetailBinding? = null
    private var ordersBinding: ActivityAdminOrdersBinding? = null
    private var lastResumeRefresh = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                when (viewModel.state.value.screen) {
                    AdminScreen.DETAIL -> returnToOrders()
                    AdminScreen.ORDERS -> viewModel.showDashboard()
                    AdminScreen.LOGIN, AdminScreen.DASHBOARD -> finish()
                }
            }
        })
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.state.collect { state -> render(state) }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        val now = SystemClock.elapsedRealtime()
        if (lastResumeRefresh != 0L && now - lastResumeRefresh >= 8_000L &&
            viewModel.state.value.screen != AdminScreen.LOGIN) {
            viewModel.refreshCurrentScreen()
        }
        lastResumeRefresh = now
    }

    private fun render(state: AdminUiState) {
        if (displayedScreen != state.screen) {
            displayedScreen = state.screen
            loginBinding = null
            dashboardBinding = null
            ordersBinding = null
            detailBinding = null
            when (state.screen) {
                AdminScreen.LOGIN -> renderLogin(state)
                AdminScreen.DASHBOARD -> renderDashboard(state)
                AdminScreen.ORDERS -> renderOrders(state)
                AdminScreen.DETAIL -> renderDetail(state)
            }
        }
        when (state.screen) {
            AdminScreen.LOGIN -> renderLoginState(state)
            AdminScreen.DASHBOARD -> renderDashboardState(state)
            AdminScreen.ORDERS -> renderOrdersState(state)
            AdminScreen.DETAIL -> renderDetailState(state)
        }
    }

    private fun renderLogin(state: AdminUiState) {
        val binding = ActivityAdminLoginBinding.inflate(layoutInflater)
        loginBinding = binding
        setContentView(binding.root)
        applySystemBarInsets(binding.root)
        binding.btnAdminLogin.setOnClickListener {
            val email = binding.etAdminEmail.text.toString().trim()
            val password = binding.etAdminPassword.text.toString()
            if (email.isBlank() || password.length < 8) {
                binding.tvAdminLoginError.text = "Nhập email và mật khẩu quản trị hợp lệ."
                binding.tvAdminLoginError.visibility = View.VISIBLE
            } else {
                viewModel.login(email, password)
            }
        }
        binding.etAdminPassword.setOnEditorActionListener { _, action, _ ->
            if (action == EditorInfo.IME_ACTION_DONE) {
                binding.btnAdminLogin.performClick()
                true
            } else {
                false
            }
        }
        binding.btnBackToCustomerLogin.setOnClickListener { finish() }
        renderLoginState(state)
    }

    private fun renderLoginState(state: AdminUiState) {
        val binding = loginBinding ?: return
        binding.pbAdminLogin.visibility = if (state.busy) View.VISIBLE else View.GONE
        binding.btnAdminLogin.isEnabled = !state.busy
        binding.etAdminEmail.isEnabled = !state.busy
        binding.etAdminPassword.isEnabled = !state.busy
        state.message?.let {
            binding.tvAdminLoginError.text = it
            binding.tvAdminLoginError.visibility = View.VISIBLE
        } ?: run {
            binding.tvAdminLoginError.visibility = View.GONE
        }
    }

    private fun renderDashboard(state: AdminUiState) {
        val binding = ActivityAdminDashboardBinding.inflate(layoutInflater)
        dashboardBinding = binding
        setContentView(binding.root)
        applySystemBarInsets(binding.root)
        binding.btnAdminLogout.setOnClickListener { confirmLogout() }
        binding.btnAdminRefreshDashboard.setOnClickListener { viewModel.refreshCurrentScreen() }
        binding.btnAdminDashboardTab.setOnClickListener { viewModel.showDashboard() }
        binding.btnAdminOrdersTab.setOnClickListener { viewModel.showOrders() }
        binding.btnAdminSeeAllOrders.setOnClickListener { viewModel.showOrders() }
        binding.btnPeriodToday.setOnClickListener { viewModel.showDashboard("today") }
        binding.btnPeriodWeek.setOnClickListener { viewModel.showDashboard("last_7_days") }
        binding.btnPeriodMonth.setOnClickListener { viewModel.showDashboard("last_30_days") }
        binding.btnAdminPending.setOnClickListener { viewModel.showOrders(status = "pending") }
        binding.btnAdminShipping.setOnClickListener { viewModel.showOrders(status = "shipping") }
        renderDashboardState(state)
    }

    private fun renderDashboardState(state: AdminUiState) {
        val binding = dashboardBinding ?: return
        binding.tvAdminGreeting.text = state.user?.name?.let { "Xin chào, $it" } ?: "Tổng quan đơn hàng"
        binding.pbAdminDashboard.visibility = if (state.busy) View.VISIBLE else View.GONE
        setMessage(binding.tvAdminDashboardError, state.message)
        binding.btnPeriodToday.isEnabled = !state.busy
        binding.btnPeriodWeek.isEnabled = !state.busy
        binding.btnPeriodMonth.isEnabled = !state.busy
        listOf(
            binding.btnPeriodToday to "today",
            binding.btnPeriodWeek to "last_7_days",
            binding.btnPeriodMonth to "last_30_days",
        ).forEach { (button, period) ->
            val selected = state.period == period
            button.setTextAppearance(
                if (selected) R.style.AvPrimaryButton else R.style.AvChipButton,
            )
            button.setBackgroundResource(
                if (selected) R.drawable.bg_button_primary else R.drawable.bg_button_secondary,
            )
            button.setTextColor(getColor(if (selected) R.color.white else R.color.primary_dark))
        }
        val dashboard = state.dashboard ?: return
        binding.btnAdminPending.text = "Cần xác nhận\n${dashboard.needs_confirmation} đơn"
        binding.btnAdminShipping.text = "Đang giao\n${dashboard.shipping_orders} đơn"
        binding.tvAdminPeriodSummary.text = when (dashboard.period) {
            "last_7_days" -> "Trong 7 ngày"
            "last_30_days" -> "Trong 30 ngày"
            else -> "Hôm nay"
        }
        binding.tvAdminOrderCount.text = metricText("${dashboard.counts.orders}", "Đơn trong kỳ", 26)
        binding.tvAdminCompletedValue.text = metricText(
            money(dashboard.completed_value_vnd), "Giá trị hoàn thành", 17,
        )
        binding.tvAdminStatusSummary.text = "Phân bổ trạng thái\n" +
            "Chờ xác nhận  ${dashboard.counts.pending}   ·   Đã xác nhận  ${dashboard.counts.confirmed}\n" +
            "Đang giao  ${dashboard.counts.shipping}   ·   Hoàn thành  ${dashboard.counts.completed}   ·   Đã hủy  ${dashboard.counts.cancelled}"
        binding.adminLatestOrders.removeAllViews()
        if (dashboard.latest_orders.isEmpty()) {
            binding.adminLatestOrders.addView(bodyText("Chưa có đơn hàng trong kỳ này."))
        } else {
            dashboard.latest_orders.forEach { order ->
                binding.adminLatestOrders.addView(orderButton(order) {
                    viewModel.showOrder(order.id)
                })
            }
        }
    }

    private fun renderOrders(state: AdminUiState) {
        val binding = ActivityAdminOrdersBinding.inflate(layoutInflater)
        ordersBinding = binding
        setContentView(binding.root)
        applySystemBarInsets(binding.root)
        binding.btnAdminLogout.setOnClickListener { confirmLogout() }
        binding.btnAdminRefreshOrders.setOnClickListener { viewModel.refreshCurrentScreen() }
        binding.btnAdminDashboardTab.setOnClickListener { viewModel.showDashboard() }
        binding.btnAdminOrdersTab.setOnClickListener { viewModel.showOrders() }
        binding.btnAdminOrderSearch.setOnClickListener {
            viewModel.showOrders(
                state.statusFilter,
                binding.etAdminOrderSearch.text.toString(),
                page = 1,
                periodStart = state.periodStart,
                periodEnd = state.periodEnd,
            )
        }
        binding.etAdminOrderSearch.setText(state.query)
        binding.etAdminOrderSearch.setOnEditorActionListener { _, action, _ ->
            if (action == EditorInfo.IME_ACTION_SEARCH || action == EditorInfo.IME_ACTION_DONE) {
                binding.btnAdminOrderSearch.performClick()
                true
            } else {
                false
            }
        }
        renderOrdersState(state)
    }

    private fun renderOrderFilters(binding: ActivityAdminOrdersBinding, state: AdminUiState) {
        val filters = listOf(
            "" to "Tất cả",
            "pending" to "Chờ xác nhận",
            "confirmed" to "Đã xác nhận",
            "shipping" to "Đang giao",
            "completed" to "Hoàn thành",
            "cancelled" to "Đã hủy",
        )
        filters.forEach { (status, label) ->
            val button = Button(this).apply {
                text = label
                minWidth = 0
                setPadding(dp(14), dp(8), dp(14), dp(8))
                val selected = status == state.statusFilter
                setTextAppearance(if (selected) R.style.AvPrimaryButton else R.style.AvChipButton)
                setBackgroundResource(
                    if (selected) R.drawable.bg_button_primary else R.drawable.bg_button_secondary,
                )
                setTextColor(getColor(if (selected) R.color.white else R.color.primary_dark))
                contentDescription = "Lọc đơn: $label"
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                ).apply { marginEnd = dp(6) }
                setOnClickListener {
                    viewModel.showOrders(
                        status, state.query, 1, state.periodStart, state.periodEnd,
                    )
                }
            }
            binding.adminOrderFilters.addView(button)
        }
    }

    private fun renderOrdersState(state: AdminUiState) {
        val binding = ordersBinding ?: return
        binding.pbAdminOrders.visibility = if (state.busy) View.VISIBLE else View.GONE
        setMessage(binding.tvAdminOrdersError, state.message)
        binding.tvAdminOrdersSubtitle.text = if (state.query.isBlank()) {
            "Tìm đơn và theo dõi từng bước giao hàng"
        } else {
            "Đang tìm mã đơn: ${state.query}"
        }
        binding.adminOrderFilters.removeAllViews()
        renderOrderFilters(binding, state)
        binding.adminOrderList.removeAllViews()
        val results = state.orderPage
        if (results == null) {
            if (!state.busy && state.message == null) {
                binding.adminOrderList.addView(bodyText("Không thể tải danh sách đơn."))
            }
            return
        }
        if (results.items.isEmpty()) {
            binding.adminOrderList.addView(bodyText("Không tìm thấy đơn hàng phù hợp."))
        } else {
            results.items.forEach { order ->
                binding.adminOrderList.addView(orderButton(order) {
                    viewModel.showOrder(order.id)
                })
            }
        }
        binding.tvAdminPage.text = "Trang ${results.page} / ${results.pages} · ${results.total} đơn"
        binding.btnAdminPreviousPage.isEnabled = !state.busy && results.page > 1
        binding.btnAdminNextPage.isEnabled = !state.busy && results.page < results.pages
        binding.btnAdminPreviousPage.setOnClickListener {
            viewModel.showOrders(state.statusFilter, state.query, results.page - 1,
                                 state.periodStart, state.periodEnd)
        }
        binding.btnAdminNextPage.setOnClickListener {
            viewModel.showOrders(state.statusFilter, state.query, results.page + 1,
                                 state.periodStart, state.periodEnd)
        }
    }

    private fun orderButton(order: AdminOrderSummary, action: () -> Unit): View {
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.bg_card)
            setPadding(dp(16), dp(14), dp(16), dp(14))
            isClickable = true
            isFocusable = true
            contentDescription = "Đơn hàng ${order.id}, ${order.customer}, ${statusName(order.status)}, ${money(order.total_price_vnd)}"
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
            ).apply { bottomMargin = dp(10) }
            val topLine = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            topLine.addView(TextView(context).apply {
                text = "Đơn #${order.id}"
                setTextAppearance(R.style.AvHeading)
            }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            topLine.addView(statusChip(order.status))
            addView(topLine)
            addView(TextView(context).apply {
                text = order.customer.ifBlank { "Khách hàng" }
                setTextAppearance(R.style.AvBody)
                setPadding(0, dp(7), 0, 0)
            })
            addView(TextView(context).apply {
                text = shortDate(order.created_at)
                setTextAppearance(R.style.AvMuted)
                setPadding(0, dp(2), 0, 0)
            })
            addView(TextView(context).apply {
                text = money(order.total_price_vnd)
                setTextColor(getColor(R.color.primary_dark))
                textSize = 16f
                typeface = Typeface.DEFAULT_BOLD
                setPadding(0, dp(8), 0, 0)
            })
            setOnClickListener { action() }
        }
    }

    private fun statusChip(status: String): TextView = TextView(this).apply {
        text = statusName(status)
        textSize = 12f
        typeface = Typeface.DEFAULT_BOLD
        setPadding(dp(10), dp(6), dp(10), dp(6))
        val (background, color) = when (status) {
            "pending" -> R.drawable.bg_warning_soft to R.color.warning
            "confirmed", "shipping" -> R.drawable.bg_primary_soft to R.color.primary_dark
            "completed" -> R.drawable.bg_success_soft to R.color.success
            else -> R.drawable.bg_card to R.color.text_secondary
        }
        setBackgroundResource(background)
        setTextColor(getColor(color))
    }

    private fun metricText(value: String, label: String, sizeSp: Int): CharSequence {
        val text = SpannableString("$value\n$label")
        text.setSpan(StyleSpan(Typeface.BOLD), 0, value.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        text.setSpan(AbsoluteSizeSpan(sizeSp, true), 0, value.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        return text
    }

    private fun renderDetail(state: AdminUiState) {
        val binding = ActivityAdminOrderDetailBinding.inflate(layoutInflater)
        detailBinding = binding
        setContentView(binding.root)
        applySystemBarInsets(binding.root)
        binding.btnAdminBackToOrders.setOnClickListener { returnToOrders() }
        binding.btnAdminLogout.setOnClickListener { confirmLogout() }
        binding.btnAdminUpdateStatus.setOnClickListener {
            val order = viewModel.state.value.detail ?: return@setOnClickListener
            if (order.allowed_transitions.isEmpty()) return@setOnClickListener
            val target = order.allowed_transitions[binding.spAdminNextStatus.selectedItemPosition]
            AlertDialog.Builder(this)
                .setTitle("Cập nhật đơn #${order.id}")
                .setMessage("Chuyển trạng thái sang ${statusName(target)}?")
                .setNegativeButton("Kiểm tra lại", null)
                .setPositiveButton("Xác nhận") { _, _ -> viewModel.updateStatus(target) }
                .show()
        }
        renderDetailState(state)
    }

    private fun renderDetailState(state: AdminUiState) {
        val binding = detailBinding ?: return
        binding.pbAdminDetail.visibility = if (state.busy) View.VISIBLE else View.GONE
        binding.btnAdminUpdateStatus.isEnabled = !state.busy
        setMessage(binding.tvAdminDetailError, state.message)
        val order = state.detail ?: return
        binding.tvAdminDetailHeading.text = "Đơn #${order.id}"
        binding.tvAdminDetailSummary.text = "Đơn #${order.id}\n" +
            "Trạng thái  ${statusName(order.status)}\n" +
            "Đặt lúc  ${shortDate(order.created_at)}\n" +
            "Tổng cộng  ${money(order.total_price_vnd)}"
        binding.adminDetailItems.removeAllViews()
        order.items.forEach { item ->
            binding.adminDetailItems.addView(bodyText(
                "${item.product_name}  × ${item.quantity}\n" +
                    "${money(item.unit_price_vnd)} / sản phẩm  ·  ${money(item.unit_price_vnd * item.quantity)}",
                card = true,
            ))
        }
        binding.tvAdminDetailAddress.text = addressText(order)
        binding.adminDetailHistory.removeAllViews()
        order.status_history.forEach { event ->
            val actor = event.actor?.takeIf { it.isNotBlank() }?.let { " · $it" }.orEmpty()
            binding.adminDetailHistory.addView(bodyText(
                "${statusName(event.status)} · ${shortDate(event.created_at)}$actor",
                card = true,
            ))
        }
        val options = order.allowed_transitions
        val visibleOptions = if (options.isEmpty()) listOf("finished") else options
        binding.spAdminNextStatus.adapter = ArrayAdapter(
            this,
            android.R.layout.simple_spinner_item,
            visibleOptions.map(::statusName),
        ).also { it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item) }
        binding.spAdminNextStatus.isEnabled = !state.busy && options.isNotEmpty()
        binding.btnAdminUpdateStatus.isEnabled = !state.busy && options.isNotEmpty()
        if (options.isEmpty()) binding.btnAdminUpdateStatus.text = "Đơn đã kết thúc"
    }

    private fun addressText(order: AdminOrder): String {
        val address = order.address_snapshot
        if (address == null) {
            val legacy = order.legacy_address?.takeIf { it.isNotBlank() }
            return if (legacy == null) "Địa chỉ giao hàng chưa được lưu." else "Địa chỉ giao hàng\n$legacy"
        }
        val location = listOf(address.detail, address.ward, address.district, address.province)
            .filterNotNull().filter { it.isNotBlank() }.joinToString(", ")
        return listOfNotNull(
            "Địa chỉ giao hàng",
            address.recipient?.takeIf { it.isNotBlank() },
            address.phone?.takeIf { it.isNotBlank() },
            location.takeIf { it.isNotBlank() },
        ).joinToString("\n")
    }

    private fun returnToOrders() {
        val current = viewModel.state.value
        viewModel.showOrders(
            current.statusFilter,
            current.query,
            current.page,
            current.periodStart,
            current.periodEnd,
        )
    }

    private fun confirmLogout() {
        AlertDialog.Builder(this)
            .setTitle("Đăng xuất quản trị")
            .setMessage("Bạn muốn kết thúc phiên quản trị trên thiết bị này?")
            .setNegativeButton("Tiếp tục làm việc", null)
            .setPositiveButton("Đăng xuất") { _, _ -> viewModel.logout() }
            .show()
    }

    private fun setMessage(view: TextView, message: String?) {
        if (message.isNullOrBlank()) {
            view.visibility = View.GONE
            return
        }
        view.text = message
        view.setTextColor(getColor(
            if (message.startsWith("Đã cập nhật")) R.color.success else R.color.error,
        ))
        view.visibility = View.VISIBLE
    }

    private fun bodyText(value: String, card: Boolean = false): TextView {
        return TextView(this).apply {
            text = value
            setTextAppearance(R.style.AvBody)
            if (card) {
                setBackgroundResource(R.drawable.bg_card)
                setPadding(dp(16), dp(14), dp(16), dp(14))
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                ).apply { bottomMargin = dp(8) }
            } else {
                setPadding(dp(4), dp(12), dp(4), dp(12))
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                )
            }
        }
    }

    private fun statusName(status: String): String = when (status) {
        "pending" -> "Chờ xác nhận"
        "confirmed" -> "Đã xác nhận"
        "shipping" -> "Đang giao"
        "completed" -> "Hoàn thành"
        "cancelled" -> "Đã hủy"
        "finished" -> "Đơn đã kết thúc"
        else -> status
    }

    private fun money(value: Long): String =
        NumberFormat.getNumberInstance(Locale("vi", "VN")).format(value) + " đ"

    private fun shortDate(value: String): String {
        return runCatching {
            val input = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.ROOT).apply {
                timeZone = TimeZone.getTimeZone("UTC")
            }
            val output = SimpleDateFormat("dd/MM/yyyy · HH:mm", Locale("vi", "VN")).apply {
                timeZone = TimeZone.getTimeZone("Asia/Ho_Chi_Minh")
            }
            output.format(input.parse(value) ?: Date())
        }.getOrDefault(value)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun applySystemBarInsets(root: View) {
        val initialLeft = root.paddingLeft
        val initialTop = root.paddingTop
        val initialRight = root.paddingRight
        val initialBottom = root.paddingBottom
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, windowInsets ->
            val safeArea = windowInsets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(
                initialLeft + safeArea.left,
                initialTop + safeArea.top,
                initialRight + safeArea.right,
                initialBottom + safeArea.bottom,
            )
            windowInsets
        }
        ViewCompat.requestApplyInsets(root)
    }
}
