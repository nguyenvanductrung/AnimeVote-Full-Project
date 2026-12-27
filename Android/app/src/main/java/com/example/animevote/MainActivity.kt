package com.example.animevote
import android.app.Activity
import androidx.activity.ComponentActivity
import androidx.activity.viewModels
import androidx.core.view.doOnNextLayout
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.example.animevote.data.*
import com.example.animevote.ui.ScreenViewModel
import com.example.animevote.ui.UiState
import com.example.animevote.ui.CartViewModel
import com.example.animevote.ui.VoteViewModel
import com.example.animevote.ui.ProductViewModel
import com.example.animevote.ui.OrderViewModel
import com.example.animevote.databinding.ActivityCartBinding
import com.example.animevote.databinding.ItemCartBinding
import com.example.animevote.databinding.ActivityOrderDetailBinding
import android.app.AlertDialog
import android.os.Bundle
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.provider.MediaStore
import android.util.Base64
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.widget.*
import android.text.Editable
import android.text.TextWatcher
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.GridLayoutManager
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.RecyclerView
import com.example.animevote.network.*
import com.google.gson.*
import kotlinx.coroutines.*
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.text.NumberFormat
import java.time.*
import java.time.format.DateTimeFormatter
import java.util.Locale

/** One host Activity, XML screen views. No database on Android. */
class MainActivity: ComponentActivity() {
    private val stateModel: ScreenViewModel by viewModels()
    private val cartModel: CartViewModel by viewModels()
    private val voteModel: VoteViewModel by viewModels()
    private val productModel: ProductViewModel by viewModels()
    private val orderModel: OrderViewModel by viewModels()
    private var screenJob:Job?=null
    private val repository by lazy { AnimeRepository(applicationContext) }
    private val authRepository by lazy { AuthRepository(repository) }
    private val userRepository by lazy { UserRepository(repository) }
    private val orderRepository by lazy { OrderRepository(repository) }
    private var shopCategory = ""
    private val shopQuantities = mutableMapOf<Long,Int>()
    private val cartQuantities = mutableMapOf<Long,Int>()
    private var cartLoaded = false
    private var addressForCheckout = false
    private var selectedOrderId:Long = 0
    private var ordersOrigin="settings"
    private val restoreScroll = mutableMapOf<Int,Int>()
    private var restoreVoteScrollY: Int? = null
    private var votePage = 0
    private val restoreFields = mutableMapOf<Int,String>()
    private val scope = CoroutineScope(SupervisorJob()+Dispatchers.Main.immediate)
    private var generation = 0
    private var screen = "login"
    private var token: String? = null
    private var user = JsonObject()
    private var avatar: String? = null
    private var writing = false
    private var retryDialog: AlertDialog? = null
    private var pendingAnimeId: Long? = null
    private val prefs by lazy { getSharedPreferences("session", MODE_PRIVATE) }
    private val tabs = setOf("home","vote","shop","empty","settings")
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        token = SessionStore(this).token()
        val restored = if (state != null && stateModel.hasSnapshot()) stateModel.read("screen","home") else "home"
        if (state != null) {
            shopCategory = stateModel.read("category")
            pendingAnimeId = stateModel.read("anime").toLongOrNull()
            addressForCheckout = stateModel.read("checkout") == "true"
            selectedOrderId = stateModel.read("orderId").toLongOrNull() ?: 0
            ordersOrigin = stateModel.read("ordersOrigin","settings")
            runCatching {
                val q = JsonParser.parseString(stateModel.read("quantities","{}")).asJsonObject
                q.entrySet().forEach { shopQuantities[it.key.toLong()] = it.value.asInt }
            }
            restoreVoteScrollY = stateModel.read("voteScrollY").toIntOrNull()
            votePage = stateModel.read("votePage").toIntOrNull() ?: 0
            listOf(R.id.rvProducts,R.id.rvOrders,R.id.rvFeaturedAnime,R.id.rvVoteHistory).forEach {
                stateModel.read("scroll$it").toIntOrNull()?.let { pos -> restoreScroll[it] = pos }
            }
            listOf(R.id.edtSearchProduct,R.id.edtSearchAnime,R.id.edtFullName,R.id.edtPhone,
                R.id.edtRecipientName,R.id.edtProvince,R.id.edtDistrict,R.id.edtWard,R.id.edtAddressDetail).forEach {
                val saved=stateModel.read("field$it")
                if (saved.startsWith("v:")) restoreFields[it] = saved.removePrefix("v:")
            }
        }
        show(if (token == null) "login" else restored)
        restoreFields.toMap().forEach { (id,value) ->
            if (id == R.id.edtSearchProduct || id == R.id.edtSearchAnime) {
                findViewById<EditText>(id)?.setText(value)
                restoreFields.remove(id)
            }
        }
    }
    override fun onSaveInstanceState(outState: Bundle) {
        stateModel.snapshot()
        stateModel.save("screen",screen)
        stateModel.save("category",shopCategory)
        stateModel.save("checkout",addressForCheckout.toString())
        stateModel.save("orderId",selectedOrderId.toString())
        stateModel.save("ordersOrigin",ordersOrigin)
        stateModel.save("quantities",JsonObject().apply { shopQuantities.forEach { (id,q) -> addProperty(id.toString(),q) } }.toString())
        val selected = if (screen == "vote") findViewById<Spinner>(R.id.spAnime)?.selectedItemPosition else null
        stateModel.save("anime",(if (selected != null) currentAnimeId else pendingAnimeId)?.toString() ?: "")
        stateModel.save("voteScrollY", findViewById<ScrollView>(R.id.voteRoot)?.scrollY?.toString() ?: "")
        stateModel.save("votePage", votePage.toString())
        listOf(R.id.rvProducts,R.id.rvOrders,R.id.rvFeaturedAnime,R.id.rvVoteHistory).forEach { id ->
            val lm = findViewById<RecyclerView>(id)?.layoutManager as? LinearLayoutManager
            stateModel.save("scroll$id", (lm?.findFirstVisibleItemPosition() ?: 0).coerceAtLeast(0).toString())
        }
        listOf(R.id.edtSearchProduct,R.id.edtSearchAnime,R.id.edtFullName,R.id.edtPhone,
            R.id.edtRecipientName,R.id.edtProvince,R.id.edtDistrict,R.id.edtWard,R.id.edtAddressDetail).forEach { id ->
            val field=findViewById<EditText>(id)
            stateModel.save("field$id",if(field!=null) "v:${field.text}" else "")
        }
        super.onSaveInstanceState(outState)
    }
    private var currentAnimeId: Long? = null
    private fun restoreInput(id: Int, fallback: String) {
        findViewById<EditText>(id)?.setText(restoreFields.remove(id) ?: fallback)
    }
    override fun onDestroy() { scope.cancel(); super.onDestroy() }
    @Deprecated("Legacy navigation for native Activity") override fun onBackPressed() {
        if(writing) return
        when(screen) { "login","home" -> super.onBackPressed(); "register","registered" -> show("login"); "order_success","empty","cart" -> show("shop"); "order_detail" -> show("orders"); "orders" -> show(ordersOrigin); "address" -> { val target=if(addressForCheckout) "cart" else "settings"; addressForCheckout=false; show(target) }; "profile","password","history" -> show("settings"); else -> show("home") }
    }
    private fun show(name:String) {
        if(writing) { toast("Đang gửi yêu cầu, vui lòng chờ"); return }
        screenJob?.cancel()
        if(name=="orders" && screen !in setOf("login","order_detail","orders")) {
            ordersOrigin=when(screen) { "shop","cart","order_success","empty" -> "shop"; "home" -> "home"; else -> "settings" }
        }
        generation++; screen=name
        val layout = when(name) {
            "login"->R.layout.activity_login; "register"->R.layout.activity_register; "registered"->R.layout.activity_register_success
            "password"->R.layout.activity_change_password; "home"->R.layout.fragment_home; "vote"->R.layout.fragment_vote
            "shop"->R.layout.fragment_shop; "empty"->R.layout.fragment_shop_empty; "order_success"->R.layout.activity_order_success
            "address"->R.layout.activity_shipping_address; "settings"->R.layout.fragment_settings; "profile"->R.layout.activity_profile
            "orders"->R.layout.activity_orders; "history"->R.layout.activity_vote_history; "cart"->R.layout.activity_cart; "order_detail"->R.layout.activity_order_detail; else->R.layout.activity_login
        }
        if(name in tabs) {
            setContentView(R.layout.activity_main)
            val container=findViewById<FrameLayout>(R.id.flContainer)
            layoutInflater.inflate(layout,container,true)
            click(R.id.btnNavHome){show("home")}; click(R.id.btnNavVote){show("vote")}; click(R.id.btnNavShop){openShop()}; click(R.id.btnNavSettings){show("settings")}
            val nav = listOf(R.id.btnNavHome, R.id.btnNavVote, R.id.btnNavShop, R.id.btnNavSettings)
            val selected = when(name) { "home" -> 0; "vote" -> 1; "shop", "empty" -> 2; else -> 3 }
            nav.forEachIndexed { index, id ->
                val button = findViewById<Button>(id)
                button.isSelected = index == selected
                val color = getColor(if (index == selected) R.color.primary_dark else R.color.text_secondary)
                button.setTextColor(color)
                button.compoundDrawableTintList = android.content.res.ColorStateList.valueOf(color)
            }
        } else setContentView(layout)
        // Password fields must never be written to the Activity view-state bundle.
        listOf(R.id.edtPassword,R.id.edtConfirmPassword,R.id.edtCurrentPassword,R.id.edtNewPassword,R.id.edtConfirmPassword).forEach {
            findViewById<View>(it)?.isSaveEnabled = false
        }
        if (android.provider.Settings.Global.getFloat(contentResolver, android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f) > 0f) {
            findViewById<View>(android.R.id.content).apply { alpha = 0.65f; animate().alpha(1f).setDuration(160).start() }
        }
        val root=findViewById<ViewGroup>(android.R.id.content)
        root.setOnApplyWindowInsetsListener { v,i ->
            if(android.os.Build.VERSION.SDK_INT>=30) { val a=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime()); v.setPadding(a.left,a.top,a.right,a.bottom) }
            else { @Suppress("DEPRECATION") v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom) }; i
        }; root.requestApplyInsets()
        findViewById<View>(R.id.ibtnBack)?.setOnClickListener { onBackPressed() }
        if(name=="order_detail") { orderDetail(); return }
        when(name) { "login"->login(); "register"->register(); "registered"->click(R.id.btnGoLogin){show("login")}; "home"->home(); "vote"->vote(); "shop"->shop(); "cart"->cart(); "empty"->{click(R.id.btnBrowseProducts){show("shop")};click(R.id.btnMyOrders){show("orders")}}; "order_success"->{click(R.id.btnViewOrders){show("orders")};click(R.id.btnContinueShopping){show("shop")}}; "settings"->settings(); "profile"->profile(); "password"->passwordScreen(); "address"->address(); "orders"->orders(); "history"->history() }
    }
    private fun view(id:Int):View=findViewById(id)
    private fun text(id:Int,value:String){findViewById<TextView>(id).text=value}
    private fun input(id:Int)=findViewById<EditText>(id).text.toString()
    private fun invalid(id:Int, message:String):Boolean {
        findViewById<EditText>(id).apply { error=message; requestFocus() }
        return false
    }
    private fun validEmail():Boolean {
        return if (android.util.Patterns.EMAIL_ADDRESS.matcher(input(R.id.edtEmail).trim()).matches()) true
        else invalid(R.id.edtEmail,"Nhập email hợp lệ")
    }
    private fun click(id:Int, action:()->Unit){view(id).setOnClickListener { action() }}
    private fun visible(id:Int,on:Boolean){findViewById<View>(id)?.visibility=if(on) View.VISIBLE else View.GONE}
    private fun toast(s:String)=Toast.makeText(this,s,Toast.LENGTH_LONG).show()
    private fun errorMessage(e:Exception):String = when(e) {
        is ApiException -> when(e.code) {
            400 -> e.message ?: "Dữ liệu không hợp lệ"
            401 -> "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."
            403 -> "Bạn không có quyền thực hiện thao tác này."
            404 -> "Không tìm thấy dữ liệu."
            409 -> e.message ?: "Dữ liệu đã thay đổi."
            429 -> "Bạn thao tác quá nhanh. Vui lòng thử lại sau."
            500 -> "Máy chủ gặp lỗi. Vui lòng thử lại."
            503 -> "Máy chủ đang bảo trì. Vui lòng thử lại sau."
            else -> e.message ?: "Lỗi HTTP ${e.code}"
        }
        is java.net.SocketTimeoutException -> "Kết nối quá thời gian chờ."
        is com.google.gson.JsonParseException, is com.google.gson.stream.MalformedJsonException ->
            "Dữ liệu máy chủ không hợp lệ."
        is IOException -> {
            val cm=getSystemService(android.net.ConnectivityManager::class.java)
            if(cm?.activeNetwork==null) "Thiết bị không có kết nối Internet."
            else "Không kết nối được máy chủ."
        }
        else -> "Không đọc được dữ liệu."
    }
    private fun confirmVoteMotion() {
        if (!android.animation.ValueAnimator.areAnimatorsEnabled()) return
        val button=view(R.id.btnVote)
        button.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90).withEndAction {
            button.animate().scaleX(1f).scaleY(1f).setDuration(150).start()
        }.start()
    }
    private fun money(n:Long)=NumberFormat.getIntegerInstance(Locale.forLanguageTag("vi-VN")).format(n)+" đ"
    private fun time(s:String)=runCatching { LocalDateTime.parse(s,DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")).atOffset(ZoneOffset.UTC).atZoneSameInstant(ZoneId.of("Asia/Ho_Chi_Minh")).format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")) }.getOrDefault(s)
    private fun saveToken(t:String?, uid:Long?=null) {
        SessionStore(this).save(t,uid)
        token=t
    }
    private fun request(method:String,path:String,body:JsonObject=JsonObject(),busy:Int=0,button:Int=0,success:(JsonElement)->Unit) {
        val isWrite=method!="GET"
        if(isWrite && writing) return
        val g=generation
        if(isWrite) writing=true
        if(button!=0) view(button).isEnabled=false
        if(busy!=0) visible(busy,true)
        scope.launch {
            var result:JsonElement?=null
            var failure:Exception?=null
            try {
                result=when {
                    method=="POST" && path=="api/auth/login" ->
                        authRepository.login(body.str("email"),body.str("password"))
                    method=="GET" && path=="api/profile" ->
                        repository.gson.toJsonTree(userRepository.profile(token))
                    method=="POST" && path=="api/orders" ->
                        repository.gson.toJsonTree(orderRepository.submit(token,body))
                    else -> repository.request(method,path,token,body)
                }
            } catch(e:CancellationException){throw e} catch(e:Exception){failure=e} finally {
                if(isWrite) writing=false
                if(g==generation){if(button!=0) view(button).isEnabled=true;if(busy!=0) visible(busy,false)}
            }
            if(g!=generation) return@launch
            if(failure!=null){
                val e=failure
                if(e is ApiException && e.code==401 && token!=null){
                    saveToken(null);user=JsonObject();show("login");toast(errorMessage(e));return@launch
                }
                val uncertain = e !is ApiException || e.code >= 500 || e.code == 429
                if (method == "GET" || (uncertain && path in setOf("api/votes","api/orders"))) {
                    if (retryDialog?.isShowing != true) {
                        retryDialog = AlertDialog.Builder(this@MainActivity)
                            .setTitle(R.string.load_error).setMessage(errorMessage(e) +
                                if(isWrite) "\nKết quả chưa được xác nhận. Thử lại sẽ dùng cùng khóa yêu cầu." else "")
                            .setNegativeButton(android.R.string.cancel, null)
                            .setPositiveButton(R.string.retry) { _, _ -> request(method, path, body, busy, button, success) }
                            .show()
                    }
                } else toast(errorMessage(e))
            } else result?.let {
                if(method=="POST") repository.acknowledge(token,path)
                success(it)
            }
        }
    }
    private fun login(){
        click(R.id.tvRegister){show("register")};click(R.id.tvForgotPassword){toast("Demo chưa có dịch vụ gửi email khôi phục mật khẩu")}
        click(R.id.btnLogin){val e=input(R.id.edtEmail).trim();val p=input(R.id.edtPassword);if(!validEmail())return@click;if(p.length<8){invalid(R.id.edtPassword,"Nhập ít nhất 8 ký tự");return@click};request("POST","api/auth/login",json("email" to e,"password" to p),button=R.id.btnLogin){r->val o=r.asJsonObject;user=o.getAsJsonObject("user");saveToken(o.str("token"),user.num("id"));show("home")}}
    }
    private fun register(){click(R.id.tvLogin){show("login")};click(R.id.btnRegister){val n=input(R.id.edtFullName).trim();val e=input(R.id.edtEmail).trim();val p=input(R.id.edtPassword);if(n.isBlank()){invalid(R.id.edtFullName,"Nhập họ và tên");return@click};if(!validEmail())return@click;if(p.length<8){invalid(R.id.edtPassword,"Nhập ít nhất 8 ký tự");return@click};if(p!=input(R.id.edtConfirmPassword)){invalid(R.id.edtConfirmPassword,"Mật khẩu chưa khớp");return@click};request("POST","api/auth/register",json("name" to n,"email" to e,"password" to p),button=R.id.btnRegister){show("registered")}}}
    private fun home(){
        click(R.id.btnGoVote){show("vote")};click(R.id.btnHomeVote){show("vote")};click(R.id.btnHomeShop){openShop()}
        click(R.id.btnMenu){val p=PopupMenu(this,view(R.id.btnMenu));listOf("Cài đặt","Đơn hàng","Lịch sử bình chọn").forEach{p.menu.add(it)};p.setOnMenuItemClickListener{show(when(it.title.toString()){ "Đơn hàng"->"orders";"Lịch sử bình chọn"->"history";else->"settings"});true};p.show()}
        request("GET","api/profile"){user=it.asJsonObject;SessionStore(this).identify(user.num("id"));text(R.id.tvGreeting,"Xin chào, ${user.str("name")}")}
        request("GET","api/anime"){r->list(R.id.rvFeaturedAnime,R.layout.item_anime,r.objects().take(8)){v,o->label(v,R.id.tvAnimeName,o.str("title"));label(v,R.id.tvAnimeYear,o.str("year").ifBlank{"Anime"});label(v,R.id.tvAnimeInfo,"Xem bình chọn");v.findViewById<ImageView>(R.id.imgAnimePoster).setImageResource(cover(o.num("id")));v.setOnClickListener{pendingAnimeId=o.num("id");show("vote")}}}
    }
    private fun vote(){
        val spinner=findViewById<Spinner>(R.id.spAnime)
        val search=findViewById<EditText>(R.id.edtSearchAnime)
        val scroll = findViewById<ScrollView>(R.id.voteRoot)
        val resultsContainer = findViewById<LinearLayout>(R.id.rvVoteResults)
        val resultsHeader = view(R.id.voteResultsHeader)
        val previousPage = view(R.id.btnVotePreviousPage)
        val nextPage = view(R.id.btnVoteNextPage)
        val pageSize = 5
        var entries = emptyList<VoteResult>()
        scroll.isSaveEnabled = false
        spinner.isSaveEnabled=false
        search.isSaveEnabled=false
        var anime=emptyList<JsonObject>()
        var filtered=emptyList<JsonObject>()
        view(R.id.btnVote).isEnabled=false
        fun preview(selected:JsonObject?) {
            currentAnimeId=selected?.num("id")
            view(R.id.btnVote).isEnabled=selected!=null
            visible(R.id.votePreview,selected!=null)
            if(selected!=null) {
                findViewById<ImageView>(R.id.imgVotePoster).setImageResource(cover(selected.num("id")))
                text(R.id.tvVoteSelection,selected.str("title"))
            }
        }
        fun updateChoices() {
            filtered=anime.filter { it.str("title").contains(search.text.toString().trim(), true) }
            spinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_dropdown_item,
                listOf("Chọn phim")+filtered.map{it.str("title")})
            val selectedIndex=filtered.indexOfFirst { it.num("id")==pendingAnimeId }
            if(selectedIndex>=0) spinner.setSelection(selectedIndex+1)
            if(anime.isNotEmpty()) pendingAnimeId=null
            preview(filtered.getOrNull(selectedIndex))
        }
        spinner.onItemSelectedListener=object:AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent:AdapterView<*>?) { view(R.id.btnVote).isEnabled=false }
            override fun onItemSelected(parent:AdapterView<*>?,v:View?,position:Int,id:Long) {
                val selected=filtered.getOrNull(position-1)
                preview(selected)
            }
        }
        search.addTextChangedListener(watcher { updateChoices() })
        request("GET","api/anime",busy=R.id.pbVote){r->anime=r.objects();updateChoices()}
        fun renderResultsPage() {
            val pageCount = ((entries.size + pageSize - 1) / pageSize).coerceAtLeast(1)
            votePage = votePage.coerceIn(0, pageCount - 1)
            visible(R.id.votePagination, pageCount > 1)
            text(R.id.tvVotePage, getString(R.string.vote_page_indicator, votePage + 1, pageCount))
            previousPage.isEnabled = votePage > 0
            nextPage.isEnabled = votePage < pageCount - 1
            previousPage.alpha = if (previousPage.isEnabled) 1f else 0.5f
            nextPage.alpha = if (nextPage.isEnabled) 1f else 0.5f

            val total = entries.sumOf { it.vote_count }
            text(R.id.tvResults, if (entries.isEmpty()) getString(R.string.av_text_050) else "Tổng số phiếu: $total")
            resultsContainer.removeAllViews()
            entries.drop(votePage * pageSize).take(pageSize).forEach { item ->
                val count = item.vote_count
                val rank = 1 + entries.count { it.vote_count > count }
                val row = layoutInflater.inflate(R.layout.item_vote_result, resultsContainer, false)
                row.findViewById<View>(R.id.tvRank).setBackgroundResource(when (rank) {
                    1 -> R.drawable.bg_rank_gold
                    2 -> R.drawable.bg_rank_silver
                    3 -> R.drawable.bg_rank_bronze
                    else -> R.drawable.bg_primary_soft
                })
                label(row, R.id.tvRank, "#$rank")
                label(row, R.id.tvAnimeName, item.title)
                label(row, R.id.tvVoteCount, "$count phiếu")
                row.findViewById<ProgressBar>(R.id.pbVotePercent).progress =
                    if (total == 0L) 0 else (count * 100 / total).toInt()
                resultsContainer.addView(row)
            }
        }
        fun movePage(step: Int) {
            votePage += step
            renderResultsPage()
            scroll.doOnNextLayout { scroll.smoothScrollTo(0, resultsHeader.top) }
        }
        previousPage.setOnClickListener { movePage(-1) }
        nextPage.setOnClickListener { movePage(1) }
        fun refresh() { voteModel.load(token,::errorMessage) }
        screenJob=lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                voteModel.state.collect { state ->
                    entries = when (state) {
                        is UiState.Success -> state.data
                        UiState.Empty -> emptyList()
                        is UiState.Error -> {
                            toast(state.message)
                            return@collect
                        }
                        UiState.Loading -> return@collect
                    }
                    renderResultsPage()
                    restoreVoteScrollY?.let { y ->
                        restoreVoteScrollY = null
                        scroll.doOnNextLayout { scroll.scrollTo(0, y) }
                    }
                }
            }
        }
        fun sendVote(body:JsonObject) {
            request("POST","api/votes",body,R.id.pbVote,R.id.btnVote){toast("Đã ghi nhận phiếu");confirmVoteMotion();refresh()}
        }
        click(R.id.btnRefresh) { refresh() }
        refresh()
        click(R.id.btnVote) {
            val pending=repository.pending(token,"api/votes")
            if(pending!=null) { confirmPendingVote(pending) { sendVote(pending) }; return@click }
            val a=filtered.getOrNull(spinner.selectedItemPosition-1)
            if(a==null) { toast("Hãy chọn phim"); return@click }
            sendVote(json("anime_id" to a.num("id")))
        }
        repository.pending(token,"api/votes")?.let { pending ->
            confirmPendingVote(pending) { sendVote(pending) }
        }
    }
    private fun confirmPendingVote(pending:JsonObject, retry:()->Unit) {
        AlertDialog.Builder(this).setTitle("Phiếu chưa xác nhận")
            .setMessage("Kiểm tra lại phiếu cho anime #${pending.num("anime_id")} để tránh ghi nhận trùng.")
            .setPositiveButton("Kiểm tra lại") { _,_ -> retry() }
            .setNegativeButton("Để sau",null).show()
    }
    private fun openShop(){show("shop")}
    private fun shop(){
        var items=emptyList<JsonObject>()
        var category=shopCategory
        var loaded=false
        val quantities=shopQuantities
        cartLoaded=false
        fun loadCart() {
            request("GET","api/cart") { r ->
                val data=repository.gson.fromJson(r,Cart::class.java)
                cartQuantities.clear()
                data.items.forEach { cartQuantities[it.product_id]=it.quantity }
                cartLoaded=true
                text(R.id.btnCart,"Giỏ hàng (${data.items.sumOf { it.quantity }})")
            }
        }
        val search=findViewById<EditText>(R.id.edtSearchProduct)
        fun render(){
            val keyword=search.text.toString().trim()
            val filtered=items.filter{(category.isEmpty()||it.str("category")==category)&&it.str("name").contains(keyword,true)}
            visible(R.id.tvNoProducts,loaded && filtered.isEmpty())
            list(R.id.rvProducts,R.layout.item_product,filtered){v,o->
                val id=o.num("id")
                var q=quantities[id]?:1
                label(v,R.id.tvProductName,o.str("name"))
                label(v,R.id.tvProductCategory,if(o.str("category")=="sticker")"Nhãn dán" else "Móc khóa")
                label(v,R.id.tvProductPrice,money(o.num("price_vnd")))
                label(v,R.id.tvQuantity,q.toString())
                v.findViewById<View>(R.id.btnIncrease).setOnClickListener{q=(q+1).coerceAtMost(99);quantities[id]=q;label(v,R.id.tvQuantity,q.toString())}
                v.findViewById<View>(R.id.btnDecrease).setOnClickListener{q=(q-1).coerceAtLeast(1);quantities[id]=q;label(v,R.id.tvQuantity,q.toString())}
                v.findViewById<View>(R.id.btnOrder).setOnClickListener{
                    if (!cartLoaded) { toast("Đang tải giỏ hàng"); return@setOnClickListener }
                    val total=(cartQuantities[id] ?: 0)+q
                    if (total>99) { toast("Tối đa 99 sản phẩm mỗi loại"); return@setOnClickListener }
                    request("PUT","api/cart",json("product_id" to id,"quantity" to total)) {
                        cartQuantities[id]=total
                        toast("Đã thêm vào giỏ")
                        loadCart()
                    }
                }
            }
        }
        fun select(value:String) {
            category=value
            shopCategory=value
            listOf(R.id.btnFilterAll to "",R.id.btnFilterSticker to "sticker",R.id.btnFilterKeychain to "keychain").forEach { (id, key) ->
                val button=findViewById<Button>(id)
                button.isSelected=key==value
                button.setBackgroundResource(if(key==value) R.drawable.bg_button_primary else R.drawable.bg_button_secondary)
                button.setTextColor(getColor(if(key==value) R.color.white else R.color.primary_dark))
            }
            render()
        }
        click(R.id.btnMyOrders){show("orders")}
        click(R.id.btnCart){show("cart")}
        click(R.id.btnFilterAll){select("")}
        click(R.id.btnFilterSticker){select("sticker")}
        click(R.id.btnFilterKeychain){select("keychain")}
        select(category)
        search.addTextChangedListener(watcher{render()})
        screenJob=lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                productModel.state.collect { state ->
                    visible(R.id.pbProducts,state is UiState.Loading)
                    when(state) {
                        is UiState.Success -> {
                            items=repository.gson.toJsonTree(state.data).objects()
                            loaded=true; render()
                        }
                        is UiState.Empty -> { loaded=true; items=emptyList(); render() }
                        is UiState.Error -> {
                            toast(state.message)
                            AlertDialog.Builder(this@MainActivity).setMessage(state.message)
                                .setNegativeButton("Đóng",null)
                                .setPositiveButton("Thử lại") { _,_ -> productModel.load(token,::errorMessage) }.show()
                        }
                        else -> Unit
                    }
                }
            }
        }
        productModel.load(token,::errorMessage)
        loadCart()
    }
    private fun cart() {
        val binding=ActivityCartBinding.bind(findViewById<ViewGroup>(android.R.id.content).getChildAt(0))
        fun reload() {
            cartModel.load(token,::errorMessage)
        }
        fun change(item:CartItem, quantity:Int) {
            request("PUT","api/cart",json("product_id" to item.product_id,"quantity" to quantity)) { reload() }
        }
        binding.btnCartRetry.setOnClickListener { reload() }
        binding.btnCheckout.isEnabled=false
        screenJob=lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                cartModel.state.collect { state ->
                    binding.cartContent.removeAllViews()
                    binding.cartLoading.visibility=if(state is UiState.Loading) View.VISIBLE else View.GONE
                    binding.btnCartRetry.visibility=if(state is UiState.Error) View.VISIBLE else View.GONE
                    binding.btnCheckout.isEnabled=false
                    binding.cartTotal.text=""
                    when(state) {
                        is UiState.Loading -> Unit
                        is UiState.Error -> {
                            if(state.code==401) {
                                saveToken(null); show("login"); toast(state.message)
                            } else binding.cartTotal.text=state.message
                        }
                        is UiState.Empty -> binding.cartTotal.text="Giỏ hàng đang trống"
                        is UiState.Success -> {
                            val data=state.data
                            data.items.forEach { item ->
                                val row=ItemCartBinding.inflate(layoutInflater,binding.cartContent,false)
                                row.cartName.text=item.name
                                row.cartPrice.text=money(item.price_vnd)
                                row.cartQuantity.text=item.quantity.toString()
                                row.cartMinus.setOnClickListener { change(item,(item.quantity-1).coerceAtLeast(1)) }
                                row.cartPlus.setOnClickListener { change(item,(item.quantity+1).coerceAtMost(99)) }
                                row.cartRemove.setOnClickListener { change(item,0) }
                                binding.cartContent.addView(row.root)
                            }
                            binding.cartTotal.text="Tạm tính · ${money(data.total_price_vnd)}"
                            binding.btnCheckout.isEnabled=true
                            binding.btnCheckout.setOnClickListener { reviewOrder(data) }
                        }
                    }
                    val pending=repository.pending(token,"api/orders")
                    if(pending!=null && state !is UiState.Loading) {
                        binding.btnCartRetry.text="Kiểm tra đơn chưa xác nhận"
                        binding.btnCartRetry.visibility=View.VISIBLE
                        binding.btnCartRetry.setOnClickListener { submitOrder(pending) }
                        binding.btnCheckout.isEnabled=false
                    } else {
                        binding.btnCartRetry.text="Thử lại"
                        binding.btnCartRetry.setOnClickListener { reload() }
                    }
                }
            }
        }
        reload()
    }
    private fun reviewOrder(cart:Cart) {
        request("GET","api/address") { r ->
            val address=r.asJsonObject.get("address")
            if(address==null || address.isJsonNull) {
                AlertDialog.Builder(this).setTitle("Địa chỉ giao hàng")
                    .setMessage("Vui lòng lưu địa chỉ trước khi đặt hàng.")
                    .setPositiveButton("Nhập địa chỉ") { _,_ -> addressForCheckout=true; show("address") }
                    .setNegativeButton("Hủy",null).show()
            } else {
                val a=repository.gson.fromJson(address,Address::class.java)
                val lines=cart.items.joinToString("\n") { "${it.name} × ${it.quantity} · ${money(it.price_vnd*it.quantity)}" }
                val body=JsonObject().apply {
                    add("items",JsonArray().apply { cart.items.forEach { add(json("product_id" to it.product_id,"quantity" to it.quantity)) } })
                }
                AlertDialog.Builder(this).setTitle("Kiểm tra đơn hàng")
                    .setMessage("${a.display()}\n\n$lines\n\nTổng tiền · ${money(cart.total_price_vnd)}")
                    .setNeutralButton("Sửa địa chỉ") { _,_ -> addressForCheckout=true; show("address") }
                    .setNegativeButton("Hủy",null)
                    .setPositiveButton("Đặt hàng") { _,_ -> submitOrder(body) }.show()
            }
        }
    }
    private fun submitOrder(body:JsonObject) {
        request("POST","api/orders",body,button=R.id.btnCheckout) { addressForCheckout=false; show("order_success") }
    }
    private fun settings(){click(R.id.btnProfile){show("profile")};click(R.id.btnChangePassword){show("password")};click(R.id.btnShippingAddress){show("address")};click(R.id.btnMyOrders){show("orders")};click(R.id.btnVoteHistory){show("history")};click(R.id.btnLogout){logoutDialog()};request("GET","api/profile"){user=it.asJsonObject;text(R.id.tvUserName,user.str("name"));text(R.id.tvUserEmail,user.str("email"));paintAvatar(user.str("avatar"))}}
    private fun logoutDialog(){val v=layoutInflater.inflate(R.layout.dialog_logout,null);val d=AlertDialog.Builder(this).setView(v).create();v.findViewById<View>(R.id.btnCancelLogout).setOnClickListener{d.dismiss()};v.findViewById<View>(R.id.btnConfirmLogout).setOnClickListener{d.dismiss();request("POST","api/auth/logout"){saveToken(null);user=JsonObject();show("login")}};d.show()}
    private fun paintAvatar(data:String){if(data.isNotBlank())runCatching{val bytes=Base64.decode(data,Base64.DEFAULT);findViewById<ImageView>(R.id.imgAvatar).setImageBitmap(android.graphics.BitmapFactory.decodeByteArray(bytes,0,bytes.size))}}
    private fun profile() {
        avatar=null
        val email=findViewById<EditText>(R.id.edtEmail)
        email.isEnabled=false
        view(R.id.btnSaveProfile).isEnabled=false
        request("GET","api/profile") {
            user=it.asJsonObject
            restoreInput(R.id.edtFullName,user.str("name"))
            email.setText(user.str("email"))
            restoreInput(R.id.edtPhone,user.str("phone"))
            paintAvatar(user.str("avatar"))
            view(R.id.btnSaveProfile).isEnabled=true
        }
        click(R.id.tvChangeAvatar) {
            val intent=Intent(Intent.ACTION_OPEN_DOCUMENT).apply { type="image/*"; addCategory(Intent.CATEGORY_OPENABLE) }
            startActivityForResult(intent,101)
        }
        click(R.id.btnSaveProfile) {
            val body=json("name" to input(R.id.edtFullName).trim(),"phone" to input(R.id.edtPhone).trim())
            avatar?.let { body.addProperty("avatar",it) }
            request("PUT","api/profile",body,button=R.id.btnSaveProfile) {
                user=it.asJsonObject; toast("Đã lưu"); show("settings")
            }
        }
    }
    @Deprecated("Image picker result") override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?){super.onActivityResult(requestCode,resultCode,data);if(requestCode!=101||resultCode!=RESULT_OK||screen!="profile")return;val uri=data?.data?:return;val g=generation;scope.launch{val encoded=withContext(Dispatchers.IO){runCatching{val bitmap=if(android.os.Build.VERSION.SDK_INT>=28)ImageDecoder.decodeBitmap(ImageDecoder.createSource(contentResolver,uri)){decoder,info,_->val max=maxOf(info.size.width,info.size.height);decoder.setTargetSampleSize((max/512).coerceAtLeast(1));decoder.allocator=ImageDecoder.ALLOCATOR_SOFTWARE}else{@Suppress("DEPRECATION") MediaStore.Images.Media.getBitmap(contentResolver,uri)};val scale=minOf(1f,256f/maxOf(bitmap.width,bitmap.height));val resized=Bitmap.createScaledBitmap(bitmap,(bitmap.width*scale).toInt().coerceAtLeast(1),(bitmap.height*scale).toInt().coerceAtLeast(1),true);val out=ByteArrayOutputStream();resized.compress(Bitmap.CompressFormat.JPEG,75,out);Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP)}.getOrNull()};if(g==generation){if(encoded==null)toast("Không đọc được ảnh")else{avatar=encoded;paintAvatar(encoded)}}}}
    private fun passwordScreen(){click(R.id.btnChangePassword){val old=input(R.id.edtCurrentPassword);val p=input(R.id.edtNewPassword);if(p.length<8||p!=input(R.id.edtConfirmPassword)){toast("Mật khẩu mới không hợp lệ");return@click};request("POST","api/auth/password",json("current_password" to old,"new_password" to p),button=R.id.btnChangePassword){toast("Đã đổi mật khẩu");show("settings")}}}
    private fun address() {
        val fields=mapOf("recipient" to R.id.edtRecipientName,"phone" to R.id.edtPhone,
            "province" to R.id.edtProvince,"district" to R.id.edtDistrict,
            "ward" to R.id.edtWard,"detail" to R.id.edtAddressDetail)
        view(R.id.btnSaveAddress).isEnabled=false
        request("GET","api/address") {
            val a=it.asJsonObject.get("address")
            val o=if(a.isJsonNull) JsonObject() else a.asJsonObject
            fields.forEach { (k,id) -> restoreInput(id,o.str(k)) }
            if(!a.isJsonNull) findViewById<CheckBox>(R.id.cbDefaultAddress).isChecked=o.num("is_default")==1L
            view(R.id.btnSaveAddress).isEnabled=true
        }
        click(R.id.btnSaveAddress) {
            val b=JsonObject()
            fields.forEach { (k,id) -> b.addProperty(k,input(id).trim()) }
            b.addProperty("is_default",findViewById<CheckBox>(R.id.cbDefaultAddress).isChecked)
            request("PUT","api/address",b,button=R.id.btnSaveAddress) {
                toast("Đã lưu địa chỉ")
                val target=if(addressForCheckout) "cart" else "settings"
                addressForCheckout=false
                show(target)
            }
        }
    }
    private fun statusName(status:String)=when(status) {
        "pending" -> "Chờ xác nhận"
        "confirmed" -> "Đã xác nhận"
        "shipping" -> "Đang giao"
        "completed" -> "Hoàn thành"
        "cancelled" -> "Đã hủy"
        else -> status
    }
    private fun orders() {
        var data=emptyList<JsonObject>()
        var filter=""
        fun render() {
            val a=data.filter { filter.isEmpty() || it.str("status")==filter }
            visible(R.id.tvEmptyOrders,a.isEmpty())
            list(R.id.rvOrders,R.layout.item_order,a) { v,o ->
                label(v,R.id.tvOrderId,"#${o.num("id")}")
                label(v,R.id.tvOrderStatus,statusName(o.str("status")))
                label(v,R.id.tvOrderProduct,"${o.str("product_name")} · ${o.getAsJsonArray("items").size()} loại")
                label(v,R.id.tvOrderDate,time(o.str("created_at")))
                label(v,R.id.tvOrderTotal,money(o.num("total_price_vnd")))
                v.setOnClickListener { selectedOrderId=o.num("id"); show("order_detail") }
            }
        }
        fun load() { orderModel.load(token,::errorMessage) }
        screenJob=lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                orderModel.state.collect { state ->
                    visible(R.id.pbOrders,state is UiState.Loading)
                    when(state) {
                        is UiState.Success -> {
                            data=repository.gson.toJsonTree(state.data).objects()
                            render()
                        }
                        is UiState.Empty -> { data=emptyList(); render() }
                        is UiState.Error -> {
                            if(state.code==401) { saveToken(null); show("login"); toast(state.message) }
                            else AlertDialog.Builder(this@MainActivity).setMessage(state.message)
                                .setNegativeButton("Đóng",null).setPositiveButton("Thử lại") { _,_ -> load() }.show()
                        }
                        else -> Unit
                    }
                }
            }
        }
        click(R.id.btnAllOrders){filter="";render()}
        click(R.id.btnPendingOrders){filter="pending";render()}
        click(R.id.btnCompletedOrders){filter="completed";render()}
        load()
    }
    private fun orderDetail() {
        val binding=ActivityOrderDetailBinding.bind(findViewById<ViewGroup>(android.R.id.content).getChildAt(0))
        val id=selectedOrderId
        if(id<=0) { show("orders"); return }
        request("GET","api/orders/$id",busy=R.id.detailLoading) { r ->
            val order=repository.gson.fromJson(r,Order::class.java)
            binding.detailSummary.text="Đơn #$id\n${time(order.created_at)} · ${statusName(order.status)}"
            binding.detailItems.text=order.items.joinToString("\n\n") {
                "${it.product_name} × ${it.quantity}\n${money(it.unit_price_vnd)} / sản phẩm"
            }
            binding.detailAddress.text=order.address_snapshot?.display()
                ?: order.legacy_address?.takeIf { it.isNotBlank() } ?: "Chưa có địa chỉ"
            binding.detailTotal.text="Tổng tiền · ${money(order.total_price_vnd)}"
            binding.btnCancelOrder.visibility=if(order.status in setOf("pending","confirmed")) View.VISIBLE else View.GONE
            binding.btnCancelOrder.setOnClickListener {
                AlertDialog.Builder(this).setMessage("Bạn muốn hủy đơn hàng này?")
                    .setNegativeButton("Quay lại",null).setPositiveButton("Xác nhận") { _,_ ->
                        request("POST","api/orders/$id/cancel",button=R.id.btnCancelOrder) {
                            toast("Đã hủy đơn"); show("order_detail")
                        }
                    }.show()
            }
        }
    }
    private fun history(){request("GET","api/votes/history",busy=R.id.pbVoteHistory){val a=it.objects();visible(R.id.tvEmptyVoteHistory,a.isEmpty());list(R.id.rvVoteHistory,R.layout.item_vote_history,a){v,o->label(v,R.id.tvAnimeName,o.str("title"));label(v,R.id.tvVoteDate,time(o.str("created_at")));label(v,R.id.tvVoteStatus,"Đã bình chọn")}}}
    private fun label(v:View,id:Int,s:String){v.findViewById<TextView>(id).text=s}
    private fun watcher(f:()->Unit)=object:TextWatcher{override fun beforeTextChanged(s:CharSequence?,start:Int,count:Int,after:Int){};override fun onTextChanged(s:CharSequence?,start:Int,before:Int,count:Int){f()};override fun afterTextChanged(s:Editable?){} }
    private fun cover(id:Long):Int {
        when (id) {
            7L -> return R.drawable.editorial_cover_btl_0
            8L -> return R.drawable.editorial_cover_btl_1
        }
        val covers = intArrayOf(R.drawable.editorial_cover_0, R.drawable.editorial_cover_1,
            R.drawable.editorial_cover_2, R.drawable.editorial_cover_3,
            R.drawable.editorial_cover_4, R.drawable.editorial_cover_5)
        return covers[((id - 1).coerceAtLeast(0) % covers.size).toInt()]
    }
    private fun list(id:Int,layout:Int,data:List<JsonObject>,bind:(View,JsonObject)->Unit) {
        val rv=findViewById<RecyclerView>(id)
        if (rv.layoutManager == null) {
            rv.layoutManager = when(id) {
                R.id.rvFeaturedAnime -> LinearLayoutManager(this, LinearLayoutManager.HORIZONTAL, false)
                R.id.rvProducts -> GridLayoutManager(this, if (resources.configuration.screenWidthDp >= 600) 3 else 2)
                else -> LinearLayoutManager(this)
            }
        }
        val adapter = rv.adapter as? ScreenAdapter
        if (adapter != null && adapter.layout == layout) {
            adapter.update(data, bind)
        } else rv.adapter=ScreenAdapter(id, layout, data, bind)
        if(data.isNotEmpty()) restoreScroll.remove(id)?.let { position ->
            (rv.layoutManager as? LinearLayoutManager)?.scrollToPositionWithOffset(position.coerceAtMost(data.lastIndex),0)
        }
    }
    private inner class ScreenAdapter(
        private val listId:Int, val layout:Int, private var data:List<JsonObject>,
        private var bind:(View,JsonObject)->Unit
    ):RecyclerView.Adapter<Holder>() {
        fun update(next:List<JsonObject>, binder:(View,JsonObject)->Unit) {
            val old=data
            val diff=DiffUtil.calculateDiff(object:DiffUtil.Callback() {
                override fun getOldListSize()=old.size
                override fun getNewListSize()=next.size
                override fun areItemsTheSame(a:Int,b:Int)=old[a].get("id")==next[b].get("id") &&
                    old[a].get("anime_id")==next[b].get("anime_id")
                override fun areContentsTheSame(a:Int,b:Int)=a==b && old[a]==next[b]
            })
            data=next
            bind=binder
            diff.dispatchUpdatesTo(this)
        }
        override fun getItemCount()=data.size
        override fun onCreateViewHolder(parent:ViewGroup,viewType:Int)=Holder(layoutInflater.inflate(layout,parent,false))
        override fun onBindViewHolder(holder:Holder,position:Int) {
                val item=data[position]
                if (listId == R.id.rvProducts) {
                    val image = if (item.str("category") == "sticker") {
                        if (item.num("id") % 2L == 0L) R.drawable.merch_studio_2 else R.drawable.merch_studio_0
                    } else {
                        if (item.num("id") % 2L == 0L) R.drawable.merch_studio_3 else R.drawable.merch_studio_1
                    }
                    holder.itemView.findViewById<ImageView>(R.id.imgProduct).setImageResource(image)
                }
                bind(holder.itemView,item)
        }
    }
    fun openAdminLogin(view: View) {
        startActivity(android.content.Intent(this, com.example.animevote.admin.AdminActivity::class.java))
    }

    private class Holder(v:View):RecyclerView.ViewHolder(v)
}
