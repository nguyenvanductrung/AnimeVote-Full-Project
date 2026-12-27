# Ôn bảo vệ bài tập lớn AnimeVote

**Phát triển ứng dụng trên thiết bị di động · HaUI · TS. Lê Nguyên Khôi**

**Nếu chỉ còn 30 phút**, đọc mục 1, nói thử phần giới thiệu ở mục 2, mở `MainActivity.vote()` và `commerce.idempotent()`, rồi tập bốn bước demo đầu ở mục 8. **Nếu còn 90 phút**, làm thêm lịch tự luyện ở cuối.

## 1. Phạm vi môn học và điểm cần đối chiếu

- Cổng Quản lý đào tạo HaUI công bố học phần **SC6219**, 3 tín chỉ, gồm 2 tín chỉ lý thuyết và 1 tín chỉ thực hành trong chương trình được tra cứu. Hồ sơ giảng viên của HaUI liệt kê học phần này trong lĩnh vực giảng dạy của TS. Lê Nguyên Khôi. [Chương trình đào tạo HaUI](https://qldt.haui.edu.vn/daotao/program?course=155&courseindustry=1458) · [Hồ sơ giảng viên](https://sict.haui.edu.vn/vn/html/can-bo-giang-vien/ts-le-nguyen-khoi)
- Giáo trình của trường bao quát Android, Activity và Fragment, layout và tương tác, menu, dialog, Intent, SQLite, Content Provider và Firebase. Sách bài tập được nghiệm thu năm 2025 cũng nhấn mạnh các thành phần Android, lưu dữ liệu trên thiết bị và triển khai ứng dụng Android ở mức cơ bản. [Giáo trình tại thư viện HaUI](https://lib.haui.edu.vn/Opac80/EDetail.aspx?id=17735) · [Sách bài tập HaUI](https://khcn.haui.edu.vn/vn/trong-truong/nghiem-thu-giao-trinh-an-ninh-mang-may-tinh-va-sach-huong-dan-bai-tap-phat-trien-ung-dung-tren-thiet-bi-di-dong/68833)
- Chưa tìm được công khai đề BTL, thang điểm, quy định nộp bài hoặc thời lượng vấn đáp của lớp thầy Khôi. Nếu đề đã được phát qua LMS hoặc nhóm lớp, dùng bản đó để chốt các yêu cầu. Các câu bên dưới là câu luyện theo giáo trình và mã nguồn.

| Nội dung | Minh chứng trong AnimeVote |
|---|---|
| Layout, tài nguyên, sự kiện | Màn bình chọn dùng XML, Spinner, TextWatcher, nút gửi, ProgressBar và danh sách kết quả. |
| Activity, Intent, vòng đời | MainActivity chứa giao diện người dùng. AdminActivity có lối vào riêng. Intent tường minh mở Admin, Intent ngầm định mở trình chọn ảnh. |
| Danh sách, Adapter, ViewHolder | ScreenAdapter và RecyclerView hiển thị anime, sản phẩm, bảng xếp hạng và danh sách đơn. |
| Giao tiếp và lưu dữ liệu | Retrofit gọi REST API, Gson xử lý JSON, SQLite trên máy chạy Flask lưu dữ liệu nghiệp vụ. Android dùng SharedPreferences cho phiên và yêu cầu chưa xác nhận. |
| SQLite và file nội bộ Android | Tài liệu bài thực hành đi kèm ghi yêu cầu SQLiteOpenHelper và đọc/ghi file nội bộ. Bản hiện tại thiếu hai phần triển khai cục bộ này. |

**Câu trả lời khi được hỏi về lưu cục bộ**

> Bản em trình bày đặt SQLite trên máy chạy Flask. Hai thiết bị cùng đọc một bảng xếp hạng và người dùng mở lại được giỏ, lịch sử phiếu hoặc đơn theo tài khoản. Android lưu phiên và yêu cầu chưa xác nhận trong SharedPreferences. Nếu đề lớp yêu cầu SQLiteOpenHelper và file nội bộ Android, bản hiện tại còn thiếu hai phần đó. Em có thể trình bày cách dùng SQLiteOpenHelper hoặc file để lưu bản nháp cục bộ, còn kết quả bình chọn chính thức lấy từ server.

Tài liệu `original-spec.md` mô tả một phiên bản cũ trong repo, với hai màn hình và luồng đặt đơn cũ. Khi thầy hỏi app hiện tại làm gì, mở manifest, mã nguồn và schema đang chạy. [Đối chiếu bài thực hành](../original-spec.md) · [Manifest hiện tại](../Android/app/src/main/AndroidManifest.xml)

## 2. Lời mở đầu 45–60 giây

> Em trình bày AnimeVote, ứng dụng Android cho phép bình chọn anime và đặt thử sản phẩm lưu niệm. Người dùng đăng nhập, chọn anime, xem bảng xếp hạng chung và lịch sử phiếu của mình. Ở cửa hàng, người dùng thêm sản phẩm vào giỏ, lưu địa chỉ rồi xác nhận đơn. Quản trị viên xem chi tiết và cập nhật trạng thái đơn. Giao diện dùng Kotlin và XML, Retrofit gửi HTTP, Gson xử lý JSON, Flask xác thực và lưu SQLite. Em sẽ demo một phiếu mới và một đơn hai sản phẩm, rồi mở mã để giải thích vì sao gửi thử lại sau khi mất phản hồi chỉ ghi một lần.

**Phần đóng góp cá nhân** nên nói trong 20–30 giây và điền theo việc bạn đã thực sự làm. “Em phụ trách [tính năng]. Hàm em làm là [tên hàm]. Em gặp [tình huống]. Em xử lý bằng [quyết định]. Em kiểm tra bằng [ca thử và kết quả].” Mở sẵn file hoặc commit tương ứng nếu có.

## 3. Kiến trúc và Android

```mermaid
flowchart LR
    UI["Android · Kotlin và XML"] --> STATE["Activity / ViewModel"]
    STATE --> REPO["Repository"]
    REPO <-->|"Retrofit · HTTP / JSON"| FLASK["Flask · REST API"]
    WEB["Trang quản trị web"] --> FLASK
    FLASK <--> DB[("SQLite trên máy chủ")]
```

| File mở khi được hỏi | Việc cần chỉ ra |
|---|---|
| [AndroidManifest.xml](../Android/app/src/main/AndroidManifest.xml), [app/build.gradle.kts](../Android/app/build.gradle.kts) | Hai Activity, launcher, quyền mạng, View Binding, `minSdk 26`, `compileSdk 35`, `targetSdk 35`, URL theo build. |
| [MainActivity.kt](../Android/app/src/main/java/com/example/animevote/MainActivity.kt) | `show()`, `vote()`, `cart()`, `reviewOrder()`, `openAdminLogin()`, `onSaveInstanceState()`. |
| [CommerceViewModels.kt](../Android/app/src/main/java/com/example/animevote/ui/CommerceViewModels.kt), [ScreenViewModel.kt](../Android/app/src/main/java/com/example/animevote/ui/ScreenViewModel.kt) | StateFlow cho giỏ, sản phẩm, kết quả, danh sách đơn. SavedStateHandle giữ trạng thái cần khôi phục. |
| [ApiService.kt](../Android/app/src/main/java/com/example/animevote/network/ApiService.kt), [AnimeRepository.kt](../Android/app/src/main/java/com/example/animevote/data/AnimeRepository.kt) | HTTP, Bearer token, lỗi API, gửi lại yêu cầu đang chờ. |
| [AdminActivity.kt](../Android/app/src/main/java/com/example/animevote/admin/AdminActivity.kt), [AdminViewModel.kt](../Android/app/src/main/java/com/example/animevote/admin/AdminViewModel.kt) | Đăng nhập, dashboard, lọc, chi tiết, xác nhận đổi trạng thái, tải lại khi xung đột. |
| [app.py](../Server/app.py), [service.py](../Server/service.py), [commerce.py](../Server/commerce.py), [admin_api.py](../Server/admin_api.py) | Flask nhận HTTP, service xác thực và điều phối, commerce xử lý giỏ/đơn, admin API phục vụ quản trị. |
| [schema.sql](../Server/schema.sql), [database.py](../Server/database.py) | Bảng, khóa ngoại, chỉ mục, kết nối, seed và migration dữ liệu cũ. |

### Activity, Fragment và Intent

- Activity là thành phần Android có vòng đời. `MainActivity.show()` đổi layout hoặc inflate XML vào `FrameLayout` của tab. Những file `fragment_vote.xml` và `fragment_shop.xml` là tài nguyên layout. Điều hướng các tab chạy trong MainActivity và dùng View trực tiếp.
- Fragment là thành phần giao diện có thể tái sử dụng, gắn vào host và có vòng đời view riêng. Trong mã hiện tại, Menu nhanh trên Trang chủ dùng `PopupMenu` và tạo các mục bằng Kotlin.
- Intent tường minh chỉ tên lớp. `openAdminLogin()` gọi `Intent(this, AdminActivity::class.java)`. Intent ngầm định mô tả hành động. Màn hồ sơ gửi `ACTION_OPEN_DOCUMENT` cho kiểu `image/*`, nhận URI và đọc qua `ContentResolver`. [Intent và Intent filter](https://developer.android.com/guide/components/intents-filters)
- Manifest khai báo launcher qua `MAIN` và `LAUNCHER`. `MainActivity` được export để launcher mở. AdminActivity khai báo `exported=false`. Kiểm tra vai trò cho thao tác quản trị vẫn nằm ở Flask.

### Layout, sự kiện và danh sách

- XML định nghĩa View và bố cục. `R.layout`, `R.id`, `R.string` và `R.drawable` tham chiếu tài nguyên. `dp` dùng cho bố cục theo mật độ màn hình. `sp` áp dụng thêm tỷ lệ cỡ chữ người dùng. `match_parent` theo phạm vi cha, `wrap_content` theo nội dung.
- `findViewById` truy cập View theo ID sau khi nạp layout. View Binding sinh lớp kiểu `ActivityCartBinding` và `ActivityAdminDashboardBinding` để truy cập View có kiểu. AnimeVote dùng cả hai cách.
- `setOnClickListener` xử lý nhấn nút. `TextWatcher` lọc theo chữ nhập. Ví dụ Spinner có vị trí 0 là “Chọn phim”. Code dùng `position - 1` lấy đối tượng trong danh sách đã lọc rồi gửi `anime_id`.
- LayoutManager bố trí danh sách. Adapter tạo và gắn dữ liệu vào item. ViewHolder giữ view đã inflate để tái sử dụng. Trang chủ dùng danh sách ngang. Cửa hàng dùng lưới 2 cột, 3 cột từ chiều rộng 600dp. DiffUtil tính thay đổi giữa hai danh sách. [RecyclerView](https://developer.android.com/develop/ui/views/layout/recyclerview)

### Vòng đời, ViewModel và coroutine

- Khi Activity xuất hiện, nhớ `onCreate → onStart → onResume`. Khi rời màn, hệ thống gọi `onPause`, rồi `onStop` nếu màn bị che hoàn toàn. `onDestroy` có thể xảy ra khi đóng hoặc tái tạo Activity. Xoay máy thường tạo lại Activity vì cấu hình đổi. [Vòng đời Activity](https://developer.android.com/guide/components/activities/activity-lifecycle)
- ViewModel có thể giữ dữ liệu trong bộ nhớ qua thay đổi cấu hình. ScreenViewModel dùng SavedStateHandle cho màn đang mở, phim đã chọn, bộ lọc, vị trí cuộn và một số ô nhập. `onSaveInstanceState()` chụp các giá trị đó. Mật khẩu được loại khỏi lưu trạng thái view. Khi tiến trình bị hệ thống thu hồi, ViewModel cũ mất, hệ thống có thể khôi phục phần saved state đã lưu. Dữ liệu nghiệp vụ tải lại qua API. [Lưu trạng thái UI](https://developer.android.com/topic/libraries/architecture/saving-states)
- `viewModelScope` chạy tác vụ gắn với ViewModel. UI thu thập StateFlow qua `lifecycleScope` và `repeatOnLifecycle(STARTED)`. Các trạng thái Loading, Success, Empty, Error giúp UI phân biệt đang tải, đã có dữ liệu, giỏ trống và lỗi.
- Dự án tách repository và ViewModel cho một số màn. `MainActivity.request()` vẫn điều phối nhiều thao tác ghi và callback. Có thể gọi đây là kiến trúc phân lớp có sử dụng ViewModel. Retrofit dùng hàm `suspend` để chờ mạng bất đồng bộ. Đọc và nén ảnh hồ sơ được đưa sang `Dispatchers.IO`.

## 4. Luồng bình chọn

1. `MainActivity.vote()` gọi `GET /api/anime`. Người dùng tìm và chọn anime, app hiện ảnh xem trước.
2. Listener kiểm tra lựa chọn và tạo body như `{"anime_id":1}`. `request()` khóa nút trong lúc gửi. AnimeRepository ghi UUID và body của thao tác đang chờ. Retrofit gửi `POST /api/votes` với Bearer token và `Idempotency-Key`.
3. `service.dispatch()` tra phiên còn hiệu lực, lấy `user_id` từ phiên, kiểm tra anime tồn tại rồi chèn một dòng vào `votes`.
4. Khi nhận thành công, app xóa yêu cầu đang chờ, hiện phản hồi rồi gọi `GET /api/votes/results`. Nút tải lại cũng gọi API này. Lịch sử cá nhân dùng `GET /api/votes/history`.
5. Server dùng `LEFT JOIN` để giữ anime chưa có phiếu. `COUNT(v.id)` trả 0 khi không có phiếu. Server sắp theo số phiếu giảm dần rồi theo ID. Android tính hạng bằng 1 cộng số anime có nhiều phiếu hơn. Ví dụ 5, 5, 2 phiếu có hạng 1, 1, 3. Thanh tiến độ lấy số phiếu nhân 100 chia tổng phiếu, với tổng 0 thì hiện 0.

```sql
SELECT a.id AS anime_id, a.title, COUNT(v.id) AS vote_count
FROM anime a
LEFT JOIN votes v ON a.id = v.anime_id
GROUP BY a.id
ORDER BY vote_count DESC, a.id;
```

Người dùng chủ động bình chọn thêm tạo thao tác mới với UUID mới và có thể được tính thêm phiếu. Nếu server đã ghi phiếu rồi phản hồi bị mất, app gửi lại cùng UUID và cùng JSON. Server trả kết quả đã lưu. Cùng khóa với nội dung khác bị trả `409`. Cơ chế này áp dụng cho gửi phiếu và tạo đơn. Khóa được phân theo tài khoản và loại thao tác.

## 5. Luồng đặt hàng và quản trị

### Giỏ hàng và checkout

1. Cửa hàng tải `GET /api/products`, lọc theo tên hoặc nhóm nhãn dán/móc khóa trên Android. Bản demo có 25 anime và 65 sản phẩm.
2. `PUT /api/cart` gửi `product_id` và **số lượng mới trong giỏ**. Giá trị từ 0 tới 99, trong đó 0 xóa dòng. Khi bấm thêm từ cửa hàng, app cộng số đang có vào số muốn thêm. Ví dụ đang có 2 và thêm 1 thì gửi 3.
3. `reviewOrder()` tải địa chỉ qua `GET /api/address`. Thiếu địa chỉ thì app đưa tới form và lưu qua `PUT /api/address`. Khi xác nhận, app gửi `POST /api/orders` với mảng `items` gồm `product_id` và `quantity` mỗi dòng.
4. Server kiểm tra địa chỉ, danh sách, số lượng và ID sản phẩm. Server lấy giá và tên từ catalog, ghi đầu đơn, dòng hàng, bản chụp địa chỉ, sự kiện `pending`, trừ phần đã đặt khỏi giỏ và lưu kết quả theo khóa. Các bước ghi chạy trong cùng transaction.
5. Khi xem đơn cũ, tổng tiền là tổng của số lượng nhân đơn giá lúc đặt. Địa chỉ lúc đặt được giữ theo đơn dù người dùng sửa thông tin sau đó. Người dùng chỉ tải và hủy đơn thuộc tài khoản mình, với điều kiện hủy là đơn còn `pending` hoặc `confirmed`.

**Giải thích transaction bằng một lỗi cụ thể.** Nếu ghi đầu đơn thành công nhưng ghi dòng thứ hai thất bại, rollback giúp tránh để lại đơn thiếu dòng hoặc trừ giỏ dù đặt thất bại. `BEGIN IMMEDIATE` giành quyền ghi trước khi xem khóa đã dùng. Hai request ghi cùng khóa được xử lý tuần tự trong SQLite, request thứ hai thấy kết quả đã lưu. `database.connection()` đóng kết nối sau commit hoặc rollback.

### Admin xử lý đơn

```mermaid
flowchart LR
    P["Chờ xử lý · pending"] --> C["Đã xác nhận · confirmed"]
    C --> S["Đang giao · shipping"]
    S --> F["Hoàn thành · completed"]
    P --> X["Đã hủy · cancelled"]
    C --> X
```

- Admin đăng nhập qua `POST /api/admin/v1/auth/login`. Admin Android dùng Bearer token riêng, web `/admin` dùng phiên cookie riêng. Server kiểm tra vai trò, loại phiên và thời hạn. Phiên khách hạn 7 ngày, phiên Admin Android hạn 8 giờ.
- Khi đổi trạng thái, app gửi `status` mới và `expected_status` từ lúc mở chi tiết. Nếu quản trị viên khác hoặc người mua đã đổi trước, server trả `409` để app tải lại. Trạng thái mới và nhật ký người thao tác được ghi cùng transaction.
- Dashboard đếm đơn theo kỳ và trạng thái. “Giá trị đơn hoàn thành” cộng theo giá lúc đặt của các đơn hoàn thành được tạo trong kỳ. Đây là chỉ số trên dữ liệu demo. Khách mở lại danh sách hoặc chi tiết để tải trạng thái mới.

## 6. Dữ liệu, HTTP và lưu cục bộ

| Quan hệ cần vẽ | Ý nghĩa |
|---|---|
| `users 1–N votes`, `anime 1–N votes` | Mỗi phiếu nối một tài khoản và một anime. |
| `anime 1–N products` | Một anime có thể liên kết nhiều sản phẩm. |
| `users 1–0..1 addresses`, `users 1–0..1 carts` | Mỗi tài khoản có tối đa một địa chỉ lưu và một giỏ vì `user_id` là khóa chính ở mỗi bảng. |
| `carts 1–N cart_items`, `products 1–N cart_items` | Khóa ghép `(user_id, product_id)` giữ một dòng cho mỗi sản phẩm trong giỏ. |
| `users 1–N orders`, `orders 1–N order_items / order_status_history` | Một đơn có nhiều dòng hàng và nhiều sự kiện. Orders còn giữ cột sản phẩm của thiết kế cũ để tương thích dữ liệu. |

PK định danh dòng, FK bảo vệ tham chiếu khi SQLite bật `PRAGMA foreign_keys=ON`. `UNIQUE` ở email bảo vệ tính duy nhất. `CHECK` ràng buộc số lượng và trạng thái. Truy vấn nhận đầu vào dùng tham số `?` để truyền giá trị. Dữ liệu thời gian lưu UTC và quy đổi khi hiển thị sang `Asia/Ho_Chi_Minh`. [Schema thực tế](../Server/schema.sql) · [Kết nối và migration](../Server/database.py)

### HTTP, xác thực và lỗi

- GET đọc, POST tạo hoặc kích hoạt nghiệp vụ, PUT cập nhật. Lần đầu tạo phiếu, tài khoản hoặc đơn trả `201`. Đọc dữ liệu và lưu giỏ thành công trả `200`. Gson chuyển JSON thành model ở các phần có kiểu như Cart, Product, VoteResult và Order.
- `400` dữ liệu sai, ví dụ thiếu địa chỉ khi checkout. `401` thông tin đăng nhập hoặc phiên không hợp lệ. `403` thiếu quyền hoặc mật khẩu hiện tại sai trong luồng đổi mật khẩu. `404` tài nguyên không tồn tại hoặc đơn không thuộc người đọc. `409` xung đột như email trùng, khóa yêu cầu dùng lại sai hoặc chuyển trạng thái sai. Timeout có thể xảy ra ngay cả khi server đã ghi thành công. [Hợp đồng API](API.md)
- Server lưu mật khẩu đã băm với salt, lưu giá trị băm của token và thời hạn. Android lưu token đã mã hóa với khóa do Android Keystore quản lý. Server xác định tài khoản từ token ở endpoint riêng tư. Đăng xuất thu hồi phiên và xóa token trên Android sau phản hồi thành công.
- API đọc danh mục và kết quả bình chọn công khai. Gửi phiếu, lịch sử, giỏ, địa chỉ và đơn yêu cầu phiên. Biến thể debug cho phép HTTP local. Biến thể release cần cấu hình địa chỉ HTTPS thực khi triển khai. [Manifest chính](../Android/app/src/main/AndroidManifest.xml) · [Manifest debug](../Android/app/src/debug/AndroidManifest.xml)

### Nếu thầy hỏi lưu dữ liệu ngay trên Android

| Cơ chế | Trả lời và liên hệ |
|---|---|
| SharedPreferences | Cặp khóa–giá trị trong vùng riêng của app, phù hợp dữ liệu nhỏ. AnimeVote dùng cho token đã mã hóa, định danh và JSON yêu cầu chưa xác nhận. |
| File nội bộ | `openFileOutput(..., MODE_PRIVATE)` ghi vào `filesDir`, `openFileInput()` đọc lại. Có thể áp dụng cho bản nháp JSON nhỏ. |
| SQLiteOpenHelper | Mở và quản lý phiên bản SQLite local. `onCreate()` tạo bảng lần đầu, `onUpgrade()` chuyển schema khi tăng version. Dùng `writableDatabase` cho ghi và `readableDatabase` cho đọc. |
| SavedStateHandle | Giữ dữ liệu nhỏ để khôi phục UI. Phiếu và đơn hoàn chỉnh thuộc SQLite của Flask. |
| Firebase | Nền tảng backend của Google với các dịch vụ như Authentication và Firestore. Đây là nội dung giáo trình. AnimeVote dùng Flask và SQLite cho backend. |

Ví dụ luyện viết từ một Activity. Chạy I/O file và SQLite ngoài luồng giao diện khi tích hợp vào app.

```kotlin
val draft = """{"anime_id":1}"""
openFileOutput("vote_draft.json", MODE_PRIVATE).bufferedWriter().use { writer ->
    writer.write(draft)
}
val savedDraft = openFileInput("vote_draft.json").bufferedReader().use { reader ->
    reader.readText()
}
```

Nếu cần mô tả SQLite local, vẽ bảng `vote_drafts(id INTEGER PRIMARY KEY, anime_id INTEGER NOT NULL)`. Giải thích chèn bằng ContentValues, đọc bằng Cursor trong `use` và đưa thao tác gửi phiếu chính thức qua API. [File riêng của ứng dụng](https://developer.android.com/training/data-storage/app-specific) · [SQLite trên Android](https://developer.android.com/training/data-storage/sqlite)

## 7. Hai mươi lăm câu hỏi vấn đáp tự luyện

| Câu hỏi | Trả lời ngắn để luyện nói |
|---|---|
| 1. Vì sao chọn Android native Kotlin/XML? | Em dùng trực tiếp Android Views, Activity và tài nguyên XML. Kotlin hỗ trợ kiểu nullable và coroutine cho tác vụ bất đồng bộ. |
| 2. Có bao nhiêu Activity? | Hai Activity khai báo trong manifest, Main và Admin. Các XML tên `fragment_*` được inflate thành View trong Main. |
| 3. Hãy chỉ một Intent mỗi loại. | Tường minh mở AdminActivity. Ngầm định dùng ACTION_OPEN_DOCUMENT để chọn ảnh. |
| 4. Bấm bình chọn chạy đến đâu? | Listener btnVote → sendVote → AnimeRepository → POST API → service chèn bảng votes → tải xếp hạng. |
| 5. Tại sao gửi ID từ Spinner? | Vị trí thay đổi khi lọc và có mục hướng dẫn đầu. ID là khóa ổn định của anime. |
| 6. Vì sao hai máy thấy cùng kết quả? | Cả hai tải bảng xếp hạng qua API từ cùng nguồn SQLite. |
| 7. Một tài khoản được mấy phiếu? | Một thao tác chủ động thành công tạo một phiếu. Thao tác chủ động mới dùng khóa mới và có thể tạo thêm phiếu. |
| 8. Rớt mạng ngay sau khi đặt đơn thì sao? | App giữ key và body. Thử lại cùng yêu cầu để lấy đơn đã ghi hoặc ghi lần đầu nếu request trước chưa đến. |
| 9. Xoay máy có mất phim đã chọn? | App lưu ID trong onSaveInstanceState qua SavedStateHandle rồi chọn lại khi danh sách tải xong. |
| 10. RecyclerView hoạt động thế nào? | Adapter nạp layout và bind dữ liệu. ViewHolder tái sử dụng view. LayoutManager xếp dọc, ngang hoặc lưới. |
| 11. Tại sao LEFT JOIN và COUNT(v.id)? | Anime chưa có phiếu vẫn hiện. Dòng phía phiếu có ID null nên COUNT(v.id) bằng 0. |
| 12. Mật khẩu và token nằm ở đâu? | Server lưu mật khẩu đã băm với salt và giá trị băm của token. Android lưu token mã hóa rồi gửi Bearer khi cần. |
| 13. Server biết khách nào đang mua bằng gì? | Tra phiên Bearer để lấy user_id. Truy vấn đơn khách theo cả mã đơn và user_id. |
| 14. Vì sao lưu giá và địa chỉ trong đơn? | Đơn ghi nhận dữ liệu tại thời điểm mua. Thay thông tin hiện tại vẫn xem được chi tiết của lần mua cũ. |
| 15. Vì sao đặt hàng cần transaction? | Đầu đơn, các dòng, lịch sử, giỏ và kết quả theo khóa phải cùng commit hoặc cùng rollback. |
| 16. Nếu hai admin cập nhật cùng đơn? | Request sau đối chiếu expected_status, nhận 409 và tải lại nếu trạng thái đã thay đổi. |
| 17. Đơn đang giao có hủy được không? | Khách hủy khi chờ xử lý hoặc đã xác nhận. Đang giao chỉ có bước hoàn thành trong quy tắc hiện tại. |
| 18. Có SQLiteOpenHelper và file JSON nội bộ không? | Dữ liệu nghiệp vụ nằm ở SQLite của Flask. Android dùng SharedPreferences. Nếu đề bắt buộc hai API local, đây là phần còn thiếu. |
| 19. Vì sao emulator dùng 10.0.2.2? | Địa chỉ đặc biệt trỏ về loopback máy phát triển. 127.0.0.1 bên trong emulator trỏ về chính emulator. |
| 20. minSdk, targetSdk và compileSdk khác gì? | Mức thấp nhất chạy được, mức hành vi Android app nhắm tới và bộ API dùng khi biên dịch. |
| 21. Mất Internet có demo được không? | Emulator vẫn demo được nếu còn kết nối Flask cục bộ. Nếu mất đường tới Flask, app báo lỗi và cho thử lại. |
| 22. Giới hạn của bản hiện tại? | Đặt hàng mô phỏng. App phụ thuộc backend, chưa có đồng bộ offline, thanh toán thật hoặc email khôi phục mật khẩu. |
| 23. Nếu muốn mỗi người một phiếu mỗi anime, sửa đâu? | Đổi quy tắc nghiệp vụ ở server, thêm ràng buộc duy nhất `(user_id, anime_id)` qua migration có xử lý dữ liệu cũ, rồi cập nhật UI. |
| 24. Nếu tăng giới hạn số lượng, sửa đâu? | Mở shop/cart, validation trong commerce.py và CHECK trong schema. Khi đổi đặc tả cần chỉnh cả ba tầng và kiểm tra migration. |
| 25. Kiểm thử nào chứng minh gửi lại không ghi trùng? | test_vote_replay_and_intentional_repeat thử gửi lại và gửi mới. test_concurrent_retries thử yêu cầu đồng thời. test_idempotency_cart_and_status thử giỏ và đơn. |

## 8. Kịch bản demo 5–7 phút

| Thời gian | Thao tác | Câu nói khi thao tác |
|---|---|---|
| 0:00–0:45 | Giới thiệu, vào tài khoản khách demo. | “Em sẽ đi từ dữ liệu chung đến dữ liệu riêng theo tài khoản.” |
| 0:45–1:45 | Chọn anime, bấm Bình chọn một lần, xem số phiếu và mở lịch sử. | “Server ghi một phiếu. Bảng xếp hạng chung và lịch sử riêng dùng hai truy vấn khác nhau.” |
| 1:45–3:20 | Lọc sản phẩm, thêm hai món, sửa số lượng, kiểm tra địa chỉ và đặt. | “App gửi mã và số lượng. Server lấy giá, chụp địa chỉ rồi ghi đơn bằng transaction.” |
| 3:20–4:10 | Mở chi tiết đơn, ghi nhớ mã và trạng thái Chờ xử lý. | “Em sẽ dùng mã đơn này ở Admin. Chi tiết có các dòng hàng và trạng thái.” |
| 4:10–5:30 | Nếu đã chuẩn bị admin trên cùng backend, đăng nhập quản trị, tìm mã, chuyển sang Đã xác nhận. | “Android gửi cả trạng thái hiện tại để server phát hiện xung đột.” |
| 5:30–6:30 | Quay lại khách, mở lại chi tiết. Nếu còn giờ, mở `vote()` hoặc SQL. | “App lấy trạng thái mới khi tải lại. Đây là hàm xuất phát khi bấm Bình chọn.” |

**Nếu chỉ có 3 phút**, demo một phiếu, mở một đơn đã chuẩn bị và chỉ vào code ghi phiếu. **Nếu dùng bộ dữ liệu BTL riêng ở port 5058**, mở cả khách và quản trị trong bản verification để cùng làm việc trên bộ database đó. Mã đơn chỉ có ý nghĩa trong cơ sở dữ liệu đang phục vụ phiên đó.

### Mở app trên máy này

Chạy từ thư mục `AnimeVote` để mở backend demo mặc định:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\start.ps1
```

Kiểm tra API từ máy tính:

```powershell
Invoke-RestMethod http://127.0.0.1:5058/api/health
(Invoke-RestMethod http://127.0.0.1:5058/api/anime).Count
(Invoke-RestMethod http://127.0.0.1:5058/api/products).Count
```

1. Mở thư mục `AnimeVote/Android` trong Android Studio, chọn emulator và chạy app debug. URL mặc định là `http://10.0.2.2:5058/`. [Mạng Android Emulator](https://developer.android.com/studio/run/emulator-networking-address)
2. Đăng nhập bằng tài khoản khách hoặc chọn **Đăng nhập quản trị** trên màn đăng nhập Android. [Tài khoản demo mặc định](../evidence/demo-btl/README.md)
3. Nếu dùng điện thoại thật, kết nối cùng Wi-Fi và build debug với `-PapiUrl=http://IP_MAY_TINH:5058/`. Thử URL health trên điện thoại trước. Khi dùng emulator, giữ URL mặc định.
4. Nếu không tải được, kiểm tra Flask, port và URL của bản đã cài. Nếu hết phiên, đăng nhập lại. Nếu demo trực tiếp gặp lỗi, dùng ảnh có sẵn rồi mở hàm tương ứng. [Màn bình chọn](../evidence/ui/06-vote-result.png) · [Xác nhận đơn](../evidence/commerce-ui/03-success.png) · [Dashboard admin](../evidence/admin-android/dashboard.png)

## 9. Kiểm thử và kế hoạch ôn

**Kết quả chạy lại khi soạn tài liệu:** backend đạt **24/24** bằng `python -B -m unittest discover -s Server/tests -v`. Kiểm tra tĩnh Android bằng `python -B tools/check_project.py` trả **30 layout, 227 ID, 0 lỗi**. Đã gọi HTTP thành công vào ba endpoint health, anime và sản phẩm. APK và ảnh emulator có sẵn từ lần kiểm thử trước. UI Android chưa được chạy lại trong lần soạn này. [Biên bản UI admin](../evidence/admin-android-ui-test.txt)

| Thời lượng | Tự kiểm tra |
|---|---|
| 20 phút | Vẽ Android → Flask → SQLite. Phân biệt Activity/Fragment, Intent, ViewModel, SharedPreferences và SQLite cục bộ. |
| 25 phút | Đọc `vote()`, `AnimeRepository.request()`, `commerce.idempotent()` và truy vấn xếp hạng. Giải thích một lần bấm mới khác một lần thử lại như thế nào. |
| 25 phút | Chạy demo khách đến chi tiết đơn. Nếu có admin, tìm đúng mã đó, cập nhật rồi tải lại ở app khách. |
| 20 phút | Tập trình bày không nhìn tài liệu. Trả lời câu 2, 4, 8, 11, 15, 16, 18, 19 theo thứ tự **khái niệm → file/hàm → điều người xem thấy**. |

**Ba bài tự luyện**

1. Vẽ dữ liệu của một anime chưa có phiếu và giải thích vì sao LEFT JOIN kết hợp COUNT(v.id) cho kết quả 0.
2. Mô tả server đã ghi đơn, client timeout rồi người dùng thử lại. Chỉ ra chỗ Android giữ UUID, chỗ SQLite lưu kết quả và câu lệnh mở transaction.
3. Viết trên giấy mã đọc/ghi file nội bộ và ba bước tạo, nâng cấp, truy vấn với SQLiteOpenHelper. Chỉ rõ phần kiến thức của môn và cách AnimeVote đang lưu dữ liệu.
