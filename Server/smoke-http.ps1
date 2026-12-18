$ErrorActionPreference='Stop'
$base='http://127.0.0.1:5000/api'
$health=Invoke-RestMethod "$base/health"
if ($health.status -ne 'ok') { throw 'Health failed' }
$anime=Invoke-RestMethod "$base/anime"; $products=Invoke-RestMethod "$base/products"
if ($anime.Count -ne 25 -or $products.Count -ne 65) { throw 'Unexpected seed count' }
$email="smoke-$([guid]::NewGuid().ToString('N'))@example.test"
$pw='DemoPassword123!'
function Post($path,$body,$headers=@{}) { Invoke-RestMethod "$base/$path" -Method Post -ContentType 'application/json' -Headers $headers -Body ($body | ConvertTo-Json -Compress) }
Post 'auth/register' @{name='Smoke Test';email=$email;password=$pw} | Out-Null
$login=Post 'auth/login' @{email=$email;password=$pw}
$h=@{Authorization="Bearer $($login.token)"}
$voteHeaders=@{Authorization=$h.Authorization;'Idempotency-Key'=[guid]::NewGuid().ToString()}
Post 'votes' @{anime_id=$anime[0].id} $voteHeaders | Out-Null
$address=@{recipient='Smoke Test';phone='0901234567';province='Ha Noi';district='Ba Dinh';ward='Phuc Xa';detail='1 Test Street';is_default=$true}
Invoke-RestMethod "$base/address" -Method Put -ContentType 'application/json' -Headers $h -Body ($address | ConvertTo-Json -Compress) | Out-Null
$orderHeaders=@{Authorization=$h.Authorization;'Idempotency-Key'=[guid]::NewGuid().ToString()}
$body=@{items=@(@{product_id=$products[0].id;quantity=2},@{product_id=$products[1].id;quantity=1})}
$order=Post 'orders' $body $orderHeaders
$replay=Post 'orders' $body $orderHeaders
if ($order.id -ne $replay.id) { throw 'Duplicate order' }
if ($order.total_price_vnd -ne (2*$products[0].price_vnd+$products[1].price_vnd)) { throw 'Price mismatch' }
$history=Invoke-RestMethod "$base/votes/history" -Headers $h
if ($history.Count -ne 1) { throw 'History mismatch' }
Post 'auth/logout' @{} $h | Out-Null
Write-Host 'HTTP smoke PASS (created demo account, vote and order in running database).'
