package com.example.animevote

import android.app.Activity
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
class MainActivity: Activity() {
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
    override fun onCreate(state: Bundle?) { super.onCreate(state); token = prefs.getString("token",null); if(token==null) show("login") else show("home") }
    override fun onDestroy() { scope.cancel(); super.onDestroy() }
    @Deprecated("Legacy navigation for native Activity") override fun onBackPressed() {
        if(writing) return
        when(screen) { "login","home" -> super.onBackPressed(); "register","registered" -> show("login"); "order_success","empty" -> show("shop"); "profile","address","password","orders","history" -> show("settings"); else -> show("home") }
    }
    private fun show(name:String) {
        if(writing) { toast("Đang gửi yêu cầu, vui lòng chờ"); return }
        generation++; screen=name
        val layout = when(name) {
            "login"->R.layout.activity_login; "register"->R.layout.activity_register; "registered"->R.layout.activity_register_success
            "password"->R.layout.activity_change_password; "home"->R.layout.fragment_home; "vote"->R.layout.fragment_vote
            "shop"->R.layout.fragment_shop; "empty"->R.layout.fragment_shop_empty; "order_success"->R.layout.activity_order_success
            "address"->R.layout.activity_shipping_address; "settings"->R.layout.fragment_settings; "profile"->R.layout.activity_profile
            "orders"->R.layout.activity_orders; "history"->R.layout.activity_vote_history; else->R.layout.activity_login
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
        if (android.provider.Settings.Global.getFloat(contentResolver, android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f) > 0f) {
            findViewById<View>(android.R.id.content).apply { alpha = 0.65f; animate().alpha(1f).setDuration(160).start() }
        }
        val root=findViewById<ViewGroup>(android.R.id.content)
        root.setOnApplyWindowInsetsListener { v,i ->
            if(android.os.Build.VERSION.SDK_INT>=30) { val a=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime()); v.setPadding(a.left,a.top,a.right,a.bottom) }
            else { @Suppress("DEPRECATION") v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom) }; i
        }; root.requestApplyInsets()
        findViewById<View>(R.id.ibtnBack)?.setOnClickListener { onBackPressed() }
        when(name) { "login"->login(); "register"->register(); "registered"->click(R.id.btnGoLogin){show("login")}; "home"->home(); "vote"->vote(); "shop"->shop(); "empty"->{click(R.id.btnBrowseProducts){show("shop")};click(R.id.btnMyOrders){show("orders")}}; "order_success"->{click(R.id.btnViewOrders){show("orders")};click(R.id.btnContinueShopping){show("shop")}}; "settings"->settings(); "profile"->profile(); "password"->passwordScreen(); "address"->address(); "orders"->orders(); "history"->history() }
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
    private fun confirmVoteMotion() {
        if (!android.animation.ValueAnimator.areAnimatorsEnabled()) return
        val button=view(R.id.btnVote)
        button.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90).withEndAction {
            button.animate().scaleX(1f).scaleY(1f).setDuration(150).start()
        }.start()
    }
    private fun money(n:Long)=NumberFormat.getIntegerInstance(Locale.forLanguageTag("vi-VN")).format(n)+" đ"
    private fun time(s:String)=runCatching { LocalDateTime.parse(s,DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")).atOffset(ZoneOffset.UTC).atZoneSameInstant(ZoneId.of("Asia/Ho_Chi_Minh")).format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")) }.getOrDefault(s)
    private fun saveToken(t:String?){token=t;prefs.edit().apply { if(t==null) remove("token") else putString("token",t) }.apply()}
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
            try { result=RetrofitClient.request(method,path,token,body) } catch(e:CancellationException){throw e} catch(e:Exception){failure=e} finally {
                if(isWrite) writing=false
                if(g==generation){if(button!=0) view(button).isEnabled=true;if(busy!=0) visible(busy,false)}
            }
            if(g!=generation) return@launch
            if(failure!=null){
                val e=failure
                if(e is ApiException && e.code==401 && token!=null){saveToken(null);user=JsonObject();show("login")}
                if (method == "GET" && e !is ApiException) {
                    if (retryDialog?.isShowing != true) {
                        retryDialog = AlertDialog.Builder(this@MainActivity)
                            .setTitle(R.string.load_error).setMessage(R.string.load_error_detail)
                            .setNegativeButton(android.R.string.cancel, null)
                            .setPositiveButton(R.string.retry) { _, _ -> request(method, path, body, busy, button, success) }
                            .show()
                    }
                } else toast(when(e){is ApiException->e.message ?: "Lỗi máy chủ";is IOException->if(isWrite) "Chưa xác nhận kết quả. Hãy tải lại, không gửi lặp tự động." else "Không kết nối được máy chủ";else->"Không đọc được dữ liệu"})
            } else result?.let(success)
        }
    }
    private fun login(){
        click(R.id.tvRegister){show("register")};click(R.id.tvForgotPassword){toast("Demo chưa có dịch vụ gửi email khôi phục mật khẩu")}
        click(R.id.btnLogin){val e=input(R.id.edtEmail).trim();val p=input(R.id.edtPassword);if(!validEmail())return@click;if(p.length<8){invalid(R.id.edtPassword,"Nhập ít nhất 8 ký tự");return@click};request("POST","api/auth/login",json("email" to e,"password" to p),button=R.id.btnLogin){r->val o=r.asJsonObject;saveToken(o.str("token"));user=o.getAsJsonObject("user");show("home")}}
    }
    private fun register(){click(R.id.tvLogin){show("login")};click(R.id.btnRegister){val n=input(R.id.edtFullName).trim();val e=input(R.id.edtEmail).trim();val p=input(R.id.edtPassword);if(n.isBlank()){invalid(R.id.edtFullName,"Nhập họ và tên");return@click};if(!validEmail())return@click;if(p.length<8){invalid(R.id.edtPassword,"Nhập ít nhất 8 ký tự");return@click};if(p!=input(R.id.edtConfirmPassword)){invalid(R.id.edtConfirmPassword,"Mật khẩu chưa khớp");return@click};request("POST","api/auth/register",json("name" to n,"email" to e,"password" to p),button=R.id.btnRegister){show("registered")}}}
    private fun home(){
        click(R.id.btnGoVote){show("vote")};click(R.id.btnHomeVote){show("vote")};click(R.id.btnHomeShop){openShop()}
        click(R.id.btnMenu){val p=PopupMenu(this,view(R.id.btnMenu));listOf("Cài đặt","Đơn hàng","Lịch sử bình chọn").forEach{p.menu.add(it)};p.setOnMenuItemClickListener{show(when(it.title.toString()){ "Đơn hàng"->"orders";"Lịch sử bình chọn"->"history";else->"settings"});true};p.show()}
        request("GET","api/profile"){user=it.asJsonObject;text(R.id.tvGreeting,"Xin chào, ${user.str("name")}")}
        request("GET","api/anime"){r->list(R.id.rvFeaturedAnime,R.layout.item_anime,r.objects().take(8)){v,o->label(v,R.id.tvAnimeName,o.str("title"));label(v,R.id.tvAnimeYear,o.str("year").ifBlank{"Anime"});label(v,R.id.tvAnimeInfo,"Xem bình chọn");v.findViewById<ImageView>(R.id.imgAnimePoster).setImageResource(cover(o.num("id")));v.setOnClickListener{pendingAnimeId=o.num("id");show("vote")}}}
    }
    private fun vote(){
        val spinner=findViewById<Spinner>(R.id.spAnime)
        val search=findViewById<EditText>(R.id.edtSearchAnime)
        var anime=emptyList<JsonObject>()
        var filtered=emptyList<JsonObject>()
        view(R.id.btnVote).isEnabled=false
        fun updateChoices() {
            filtered=anime.filter { it.str("title").contains(search.text.toString().trim(), true) }
            spinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_dropdown_item,
                listOf("Chọn phim")+filtered.map{it.str("title")})
            val selectedIndex=filtered.indexOfFirst { it.num("id")==pendingAnimeId }
            if(selectedIndex>=0) spinner.setSelection(selectedIndex+1)
            pendingAnimeId=null
            view(R.id.btnVote).isEnabled=false
            visible(R.id.votePreview,false)
        }
        spinner.onItemSelectedListener=object:AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent:AdapterView<*>?) { view(R.id.btnVote).isEnabled=false }
            override fun onItemSelected(parent:AdapterView<*>?,v:View?,position:Int,id:Long) {
                val selected=filtered.getOrNull(position-1)
                view(R.id.btnVote).isEnabled=selected!=null
                visible(R.id.votePreview,selected!=null)
                if(selected!=null) {
                    findViewById<ImageView>(R.id.imgVotePoster).setImageResource(cover(selected.num("id")))
                    text(R.id.tvVoteSelection,selected.str("title"))
                }
            }
        }
        search.addTextChangedListener(watcher { updateChoices() })
        request("GET","api/anime",busy=R.id.pbVote){r->anime=r.objects();updateChoices()}
        fun refresh(){request("GET","api/votes/results"){r->val a=r.objects();val total=a.sumOf{it.num("vote_count")};text(R.id.tvResults,"Tổng số phiếu: $total");list(R.id.rvVoteResults,R.layout.item_vote_result,a){v,o->val rank=a.indexOf(o)+1;v.findViewById<View>(R.id.tvRank).setBackgroundResource(when(rank){1->R.drawable.bg_rank_gold;2->R.drawable.bg_rank_silver;3->R.drawable.bg_rank_bronze;else->R.drawable.bg_primary_soft});label(v,R.id.tvRank,"#$rank");label(v,R.id.tvAnimeName,o.str("title"));label(v,R.id.tvVoteCount,"${o.num("vote_count")} phiếu");v.findViewById<ProgressBar>(R.id.pbVotePercent).progress=if(total==0L)0 else (o.num("vote_count")*100/total).toInt()}}}
        click(R.id.btnRefresh){refresh()};click(R.id.btnVote){val a=filtered.getOrNull(spinner.selectedItemPosition-1);if(a==null){toast("Hãy chọn phim");return@click};request("POST","api/votes",json("anime_id" to a.num("id")),R.id.pbVote,R.id.btnVote){toast("Đã ghi nhận phiếu");confirmVoteMotion();refresh()}};refresh()
    }
    private fun openShop(){request("GET","api/orders/latest"){r->show(if(r.asJsonObject.get("order").isJsonNull) "empty" else "shop")}}
    private fun shop(){
        var items=emptyList<JsonObject>()
        var category=""
        var loaded=false
        val quantities=mutableMapOf<Long,Int>()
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
                v.findViewById<View>(R.id.btnOrder).setOnClickListener{orderDialog(o,q)}
            }
        }
        fun select(value:String) {
            category=value
            listOf(R.id.btnFilterAll to "",R.id.btnFilterSticker to "sticker",R.id.btnFilterKeychain to "keychain").forEach { (id, key) ->
                val button=findViewById<Button>(id)
                button.isSelected=key==value
                button.setBackgroundResource(if(key==value) R.drawable.bg_button_primary else R.drawable.bg_button_secondary)
                button.setTextColor(getColor(if(key==value) R.color.white else R.color.primary_dark))
            }
            render()
        }
        click(R.id.btnMyOrders){show("orders")}
        click(R.id.btnFilterAll){select("")}
        click(R.id.btnFilterSticker){select("sticker")}
        click(R.id.btnFilterKeychain){select("keychain")}
        select("")
        search.addTextChangedListener(watcher{render()})
        request("GET","api/products",busy=R.id.pbProducts){items=it.objects();loaded=true;render()}
    }
    private fun orderDialog(o:JsonObject,q:Int){if(writing)return;val v=layoutInflater.inflate(R.layout.dialog_order,null);val d=AlertDialog.Builder(this).setView(v).create();val qty=v.findViewById<EditText>(R.id.edtQuantity);qty.setText(q.toString());label(v,R.id.tvSelectedProduct,o.str("name"));fun update(){label(v,R.id.tvOrderTotal,money((qty.text.toString().toLongOrNull()?.coerceIn(0,99)?:0)*o.num("price_vnd")))};qty.addTextChangedListener(watcher{update()});update();v.findViewById<View>(R.id.btnCancelOrder).setOnClickListener{d.dismiss()};v.findViewById<View>(R.id.btnConfirmOrder).setOnClickListener{val n=qty.text.toString().toIntOrNull();if(n==null||n !in 1..99){toast("Số lượng từ 1 đến 99")}else{d.dismiss();request("POST","api/orders",json("product_id" to o.num("id"),"quantity" to n)){show("order_success")}}};d.show()}
    private fun settings(){click(R.id.btnProfile){show("profile")};click(R.id.btnChangePassword){show("password")};click(R.id.btnShippingAddress){show("address")};click(R.id.btnMyOrders){show("orders")};click(R.id.btnVoteHistory){show("history")};click(R.id.btnLogout){logoutDialog()};request("GET","api/profile"){user=it.asJsonObject;text(R.id.tvUserName,user.str("name"));text(R.id.tvUserEmail,user.str("email"));paintAvatar(user.str("avatar"))}}
    private fun logoutDialog(){val v=layoutInflater.inflate(R.layout.dialog_logout,null);val d=AlertDialog.Builder(this).setView(v).create();v.findViewById<View>(R.id.btnCancelLogout).setOnClickListener{d.dismiss()};v.findViewById<View>(R.id.btnConfirmLogout).setOnClickListener{d.dismiss();request("POST","api/auth/logout"){saveToken(null);user=JsonObject();show("login")}};d.show()}
    private fun paintAvatar(data:String){if(data.isNotBlank())runCatching{val bytes=Base64.decode(data,Base64.DEFAULT);findViewById<ImageView>(R.id.imgAvatar).setImageBitmap(android.graphics.BitmapFactory.decodeByteArray(bytes,0,bytes.size))}}
    private fun profile(){avatar=null;val email=findViewById<EditText>(R.id.edtEmail);email.isEnabled=false;view(R.id.btnSaveProfile).isEnabled=false;request("GET","api/profile"){user=it.asJsonObject;findViewById<EditText>(R.id.edtFullName).setText(user.str("name"));email.setText(user.str("email"));findViewById<EditText>(R.id.edtPhone).setText(user.str("phone"));paintAvatar(user.str("avatar"));view(R.id.btnSaveProfile).isEnabled=true};click(R.id.tvChangeAvatar){val intent=Intent(Intent.ACTION_OPEN_DOCUMENT).apply{type="image/*";addCategory(Intent.CATEGORY_OPENABLE)};startActivityForResult(intent,101)};click(R.id.btnSaveProfile){val body=json("name" to input(R.id.edtFullName).trim(),"phone" to input(R.id.edtPhone).trim());avatar?.let{body.addProperty("avatar",it)};request("PUT","api/profile",body,button=R.id.btnSaveProfile){user=it.asJsonObject;toast("Đã lưu");show("settings")}}}
    @Deprecated("Image picker result") override fun onActivityResult(requestCode:Int,resultCode:Int,data:Intent?){super.onActivityResult(requestCode,resultCode,data);if(requestCode!=101||resultCode!=RESULT_OK||screen!="profile")return;val uri=data?.data?:return;val g=generation;scope.launch{val encoded=withContext(Dispatchers.IO){runCatching{val bitmap=if(android.os.Build.VERSION.SDK_INT>=28)ImageDecoder.decodeBitmap(ImageDecoder.createSource(contentResolver,uri)){decoder,info,_->val max=maxOf(info.size.width,info.size.height);decoder.setTargetSampleSize((max/512).coerceAtLeast(1));decoder.allocator=ImageDecoder.ALLOCATOR_SOFTWARE}else{@Suppress("DEPRECATION") MediaStore.Images.Media.getBitmap(contentResolver,uri)};val scale=minOf(1f,256f/maxOf(bitmap.width,bitmap.height));val resized=Bitmap.createScaledBitmap(bitmap,(bitmap.width*scale).toInt().coerceAtLeast(1),(bitmap.height*scale).toInt().coerceAtLeast(1),true);val out=ByteArrayOutputStream();resized.compress(Bitmap.CompressFormat.JPEG,75,out);Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP)}.getOrNull()};if(g==generation){if(encoded==null)toast("Không đọc được ảnh")else{avatar=encoded;paintAvatar(encoded)}}}}
    private fun passwordScreen(){click(R.id.btnChangePassword){val old=input(R.id.edtCurrentPassword);val p=input(R.id.edtNewPassword);if(p.length<8||p!=input(R.id.edtConfirmPassword)){toast("Mật khẩu mới không hợp lệ");return@click};request("POST","api/auth/password",json("current_password" to old,"new_password" to p),button=R.id.btnChangePassword){toast("Đã đổi mật khẩu");show("settings")}}}
    private fun address(){val fields=mapOf("recipient" to R.id.edtRecipientName,"phone" to R.id.edtPhone,"province" to R.id.edtProvince,"district" to R.id.edtDistrict,"ward" to R.id.edtWard,"detail" to R.id.edtAddressDetail);view(R.id.btnSaveAddress).isEnabled=false;request("GET","api/address"){val a=it.asJsonObject.get("address");if(!a.isJsonNull){val o=a.asJsonObject;fields.forEach{(k,id)->findViewById<EditText>(id).setText(o.str(k))};findViewById<CheckBox>(R.id.cbDefaultAddress).isChecked=o.num("is_default")==1L};view(R.id.btnSaveAddress).isEnabled=true};click(R.id.btnSaveAddress){val b=JsonObject();fields.forEach{(k,id)->b.addProperty(k,input(id).trim())};b.addProperty("is_default",findViewById<CheckBox>(R.id.cbDefaultAddress).isChecked);request("PUT","api/address",b,button=R.id.btnSaveAddress){toast("Đã lưu địa chỉ");show("settings")}}}
    private fun orders(){var data=emptyList<JsonObject>();var filter="";fun render(){val a=data.filter{filter.isEmpty()||it.str("status")==filter};visible(R.id.tvEmptyOrders,a.isEmpty());list(R.id.rvOrders,R.layout.item_order,a){v,o->label(v,R.id.tvOrderId,"#${o.num("id")}");label(v,R.id.tvOrderStatus,if(o.str("status")=="completed")"Hoàn thành" else "Chờ xử lý");label(v,R.id.tvOrderProduct,"${o.str("product_name")} × ${o.num("quantity")}");label(v,R.id.tvOrderDate,time(o.str("created_at")));label(v,R.id.tvOrderTotal,money(o.num("total_price_vnd")))}};click(R.id.btnAllOrders){filter="";render()};click(R.id.btnPendingOrders){filter="pending";render()};click(R.id.btnCompletedOrders){filter="completed";render()};request("GET","api/orders",busy=R.id.pbOrders){data=it.objects();render()}}
    private fun history(){request("GET","api/votes/history",busy=R.id.pbVoteHistory){val a=it.objects();visible(R.id.tvEmptyVoteHistory,a.isEmpty());list(R.id.rvVoteHistory,R.layout.item_vote_history,a){v,o->label(v,R.id.tvAnimeName,o.str("title"));label(v,R.id.tvVoteDate,time(o.str("created_at")));label(v,R.id.tvVoteStatus,"Đã bình chọn")}}}
    private fun label(v:View,id:Int,s:String){v.findViewById<TextView>(id).text=s}
    private fun watcher(f:()->Unit)=object:TextWatcher{override fun beforeTextChanged(s:CharSequence?,start:Int,count:Int,after:Int){};override fun onTextChanged(s:CharSequence?,start:Int,before:Int,count:Int){f()};override fun afterTextChanged(s:Editable?){} }
    private fun cover(id:Long):Int {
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
    private class Holder(v:View):RecyclerView.ViewHolder(v)
}
