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
Post 'votes' @{anime_id=$anime[0].id} $h | Out-Null
$order=Post 'orders' @{product_id=$products[0].id;quantity=2;unit_price_vnd=1} $h
if ($order.total_price_vnd -ne (2*$products[0].price_vnd)) { throw 'Price mismatch' }
$history=Invoke-RestMethod "$base/votes/history" -Headers $h
if ($history.Count -ne 1) { throw 'History mismatch' }
Post 'auth/logout' @{} $h | Out-Null
Write-Host 'HTTP smoke PASS (created demo account, vote and order in running database).'
