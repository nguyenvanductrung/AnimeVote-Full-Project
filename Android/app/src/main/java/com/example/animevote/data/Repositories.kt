package com.example.animevote.data

import com.example.animevote.network.json

class VoteRepository(private val api:AnimeRepository) {
    suspend fun results(token:String?) = api.get("api/votes/results",token,Array<VoteResult>::class.java).toList()
}
class CartRepository(private val api:AnimeRepository) {
    suspend fun load(token:String?) = api.get("api/cart",token,Cart::class.java)
    suspend fun set(token:String?, productId:Long, quantity:Int) =
        api.request("PUT","api/cart",token,json("product_id" to productId,"quantity" to quantity))
}
class OrderRepository(private val api:AnimeRepository) {
    suspend fun list(token:String?) = api.get("api/orders",token,Array<Order>::class.java).toList()
    suspend fun detail(token:String?,id:Long) = api.get("api/orders/$id",token,Order::class.java)
    suspend fun submit(token:String?, body:com.google.gson.JsonObject):Order =
        api.gson.fromJson(api.request("POST","api/orders",token,body),Order::class.java)
}
class ProductRepository(private val api:AnimeRepository) {
    suspend fun list(token:String?) = api.get("api/products",token,Array<Product>::class.java).toList()
}
class AuthRepository(private val api:AnimeRepository) {
    suspend fun login(email:String,password:String) =
        api.request("POST","api/auth/login",null,json("email" to email,"password" to password))
}
class UserRepository(private val api:AnimeRepository) {
    suspend fun profile(token:String?) = api.get("api/profile",token,User::class.java)
}
