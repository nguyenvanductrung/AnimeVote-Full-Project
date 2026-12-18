package com.example.animevote.data

data class User(val id: Long, val name: String, val email: String, val phone:String, val avatar:String)
data class Anime(val id: Long, val title: String)
data class Product(val id: Long, val name: String, val price_vnd: Long, val category:String)
data class Vote(val id: Long, val anime_id: Long)
data class VoteResult(val anime_id: Long, val title: String, val vote_count: Long)
data class Address(val recipient: String, val phone: String, val province: String,
                   val district: String, val ward: String, val detail: String) {
    fun display() = "$recipient · $phone\n$detail, $ward, $district, $province"
}
data class CartItem(val product_id: Long, val name: String, val price_vnd: Long, val quantity: Int)
data class Cart(val items: List<CartItem>, val total_price_vnd: Long)
data class OrderItem(val product_id: Long, val product_name: String, val quantity: Int, val unit_price_vnd: Long)
data class Order(val id: Long, val items: List<OrderItem>, val total_price_vnd: Long,
                 val status: String, val created_at: String, val address_snapshot: Address?,
                 val legacy_address:String?, val product_name:String, val quantity:Int)
data class ApiResponse<T>(val data: T)
