package com.example.animevote.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.animevote.data.*
import com.example.animevote.network.ApiException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class CartViewModel(application:Application):AndroidViewModel(application) {
    private val repository=CartRepository(AnimeRepository(application))
    private val mutable=MutableStateFlow<UiState<Cart>>(UiState.Loading)
    val state=mutable.asStateFlow()
    private var job:Job?=null
    fun load(token:String?, message:(Exception)->String) {
        job?.cancel()
        job=viewModelScope.launch {
            mutable.value=UiState.Loading
            try {
                val cart=repository.load(token)
                mutable.value=if(cart.items.isEmpty()) UiState.Empty else UiState.Success(cart)
            } catch(e:CancellationException) { throw e }
            catch(e:Exception) { mutable.value=UiState.Error(message(e),(e as? ApiException)?.code) }
        }
    }
}

class VoteViewModel(application:Application):AndroidViewModel(application) {
    private val repository=VoteRepository(AnimeRepository(application))
    private val mutable=MutableStateFlow<UiState<List<VoteResult>>>(UiState.Loading)
    val state=mutable.asStateFlow()
    private var job:Job?=null
    fun load(token:String?, message:(Exception)->String) {
        job?.cancel()
        job=viewModelScope.launch {
            try {
                val results=repository.results(token)
                mutable.value=if(results.isEmpty()) UiState.Empty else UiState.Success(results)
            } catch(e:CancellationException) { throw e }
            catch(e:Exception) { mutable.value=UiState.Error(message(e),(e as? ApiException)?.code) }
        }
    }
}

class ProductViewModel(application:Application):AndroidViewModel(application) {
    private val repository=ProductRepository(AnimeRepository(application))
    private val mutable=MutableStateFlow<UiState<List<Product>>>(UiState.Loading)
    val state=mutable.asStateFlow()
    fun load(token:String?, message:(Exception)->String) {
        viewModelScope.launch {
            mutable.value=UiState.Loading
            try {
                val products=repository.list(token)
                mutable.value=if(products.isEmpty()) UiState.Empty else UiState.Success(products)
            } catch(e:CancellationException) { throw e }
            catch(e:Exception) { mutable.value=UiState.Error(message(e),(e as? ApiException)?.code) }
        }
    }
}

class OrderViewModel(application:Application):AndroidViewModel(application) {
    private val repository=OrderRepository(AnimeRepository(application))
    private val mutable=MutableStateFlow<UiState<List<Order>>>(UiState.Loading)
    val state=mutable.asStateFlow()
    private var job:Job?=null
    fun load(token:String?, message:(Exception)->String) {
        job?.cancel()
        job=viewModelScope.launch {
            mutable.value=UiState.Loading
            try {
                val orders=repository.list(token)
                mutable.value=if(orders.isEmpty()) UiState.Empty else UiState.Success(orders)
            } catch(e:CancellationException) { throw e }
            catch(e:Exception) { mutable.value=UiState.Error(message(e),(e as? ApiException)?.code) }
        }
    }
}
