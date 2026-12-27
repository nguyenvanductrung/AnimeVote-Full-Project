# AnimeVote — dự án Android và Server (bản demo mở rộng 15 màn hình)

## Giỏ hàng và quản lý đơn

Giỏ hàng lưu trên server theo tài khoản. Thêm sản phẩm từ Cửa hàng, mở Giỏ hàng
để chỉnh số lượng, sau đó lưu địa chỉ và xác nhận đơn. Đơn hàng có trang chi tiết
và có thể hủy khi còn chờ hoặc đã xác nhận. Khi mất phản hồi, ứng dụng lưu khóa
và cho phép kiểm tra lại cùng yêu cầu.

Trước khi nâng cấp database đang dùng, dừng server và sao lưu SQLite bằng
SQLite Backup API. Khi khởi động, server tự chuyển dữ liệu đơn cũ vào
`order_items` và tạo lịch sử trạng thái. Kiểm tra bản sao trước khi triển khai.

## Trang quản trị đơn hàng

Từ thư mục `Server`, dùng Python trong `.venv` sau khi cài các thư viện ở
phần khởi động backend. Tạo tài khoản quản trị và chạy web trên máy cục bộ:

```powershell
$env:ANIMEVOTE_ADMIN_SESSION_SECRET = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
$env:ANIMEVOTE_ADMIN_INSECURE_HTTP = '1'  # Chỉ thử trên máy cục bộ
.\.venv\Scripts\python.exe -m flask --app app admin create-user --name 'Quản trị đơn hàng' --email 'admin@example.test'
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5000
```

Lệnh tạo tài khoản sẽ hỏi mật khẩu và xác nhận. Dùng địa chỉ email riêng
chưa đăng ký trong database. Chạy lệnh tạo tài khoản một lần cho mỗi tài
khoản. Mở [trang quản trị](http://127.0.0.1:5000/admin), lọc theo mã hoặc
trạng thái rồi chọn mã đơn để xem chi tiết và cập nhật. Trên Android, mở
lại danh sách hoặc chi tiết đơn để lấy trạng thái mới. Chọn **Đăng nhập quản trị**
trên màn hình đăng nhập để xử lý đơn trong Android với tài khoản admin.

Khi triển khai qua HTTPS, giữ `ANIMEVOTE_ADMIN_SESSION_SECRET` ổn định và
bí mật, đồng thời bỏ `ANIMEVOTE_ADMIN_INSECURE_HTTP` để cookie yêu cầu HTTPS.
Trang web dùng phiên riêng, hết hạn sau 8 giờ. Quy tắc trạng thái và yêu
cầu cho API quản trị dùng dòng lệnh nằm trong `docs/API.md`.

### Dữ liệu mẫu riêng cho Admin Android

Lệnh sau tạo 40 đơn hàng, 8 khách hàng giả và một tài khoản admin trong một
SQLite riêng. Lệnh sẽ hỏi mật khẩu admin khi tạo lần đầu. Chạy lại sẽ cập nhật
đúng 40 đơn mẫu, giữ nguyên tài khoản admin và không nhân bản đơn. Không chạy
lệnh này với database cửa hàng đang dùng.

```powershell
cd .\Server
$env:ANIMEVOTE_DB = (Join-Path (Get-Location) 'instance\animevote-demo.sqlite3')
$env:ANIMEVOTE_ADMIN_SESSION_SECRET = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe -m flask --app app demo seed --database $env:ANIMEVOTE_DB
$env:ANIMEVOTE_ADMIN_INSECURE_HTTP = '1'  # Chỉ dùng khi thử local
.\.venv\Scripts\python.exe -m flask --app app run --host 0.0.0.0 --port 5001
```

Để mở app Android với database demo, build debug với
`-PverificationInstall -PapiUrl=http://10.0.2.2:5001/`, rồi đăng nhập bằng
email và mật khẩu sau:

| Tài khoản demo | Giá trị |
|---|---|
| Email | `admin.demo@example.test` |
| Mật khẩu | Nhập khi seed database lần đầu; lệnh seed không lưu mật khẩu vào repo. |

Seed lại không đổi mật khẩu của tài khoản đã có. Nếu Android Studio đang dùng
server port 5000, đổi port server hoặc URL build cho khớp. Database demo nằm ở
`Server/instance/animevote-demo.sqlite3` và không được tự tạo khi app mở.

Kiểm thử Pixel 6 dùng bản cài song song với
`gradle :app:assembleDebug -PverificationInstall`. Script
`tools/verify_commerce_ui.py` cần backend thử riêng và cờ `--run`.
`tools/fault_server.py` mô phỏng mất phản hồi sau khi ghi đơn. Đặt
`ANIMEVOTE_DB` tới file SQLite thử riêng trước khi chạy script này, build với
`-PapiUrl=http://10.0.2.2:5001/` và thêm `--fault` khi chạy UI test.
Ảnh nghiệm thu nằm trong `evidence/commerce-ui/`.

## Đọc trước
Dự án dùng Kotlin, XML, RecyclerView, Retrofit/Gson, Coroutines và AndroidX ViewModel; backend Python Flask và SQLite. Catalog gồm 65 sản phẩm và 25 tựa anime. Metadata chưa có nguồn được để trống. Hình ảnh là minh họa; giá và tồn kho chỉ phục vụ demo. Tài khoản, phiếu, địa chỉ, giỏ và đơn hàng lưu trên server. Token Android được mã hóa bằng Android Keystore.

### Trạng thái
- Bản nâng cấp giao diện 18/12/2026 đã build và chạy trên Pixel 6. Xem `PROJECT_STATE.md`, `docs/ART-DIRECTION.md` và ảnh trong `evidence/ui/` để đối chiếu.
- Có mã nguồn 15 màn hình/trạng thái và layout hỗ trợ, API và dữ liệu seed.
- 7 nhóm unittest service + SQLite đã chạy đạt; kiểm tra tài nguyên XML và ID đạt. Xem `evidence/`.
- APK debug đã build và kiểm thử trên Pixel 6. Xem giới hạn kiểm thử trong `PROJECT_STATE.md`.
- Chưa đối chiếu Figma từng pixel. Chưa có email khôi phục mật khẩu, thanh toán, vận chuyển thực hoặc giới hạn tốc độ tích hợp. Trang quản trị hỗ trợ xử lý đơn hàng. HTTPS và cấu hình triển khai bảo mật cần hoàn thiện trước khi phát hành. Không dùng dữ liệu cá nhân thật với HTTP local.
- Khác yêu cầu bài thực hành gốc dùng SQLiteOpenHelper và file Android; xác nhận giảng viên.

## 1. Cài môi trường Windows
1. Cài Android Studio từ https://developer.android.com/studio. Trong SDK Manager cài Android SDK Platform 35, Android SDK Build-Tools 35.x, Platform-Tools, Android Emulator; tạo thiết bị ảo API 35 (Google APIs, x86_64/arm64 phù hợp máy).
2. Cài Python 3.11 hoặc 3.12 từ https://www.python.org/downloads/ (chọn Add Python to PATH). Kiểm tra `py -3 --version`.
3. JDK 17 trở lên phù hợp Gradle 8.9; dùng Embedded JDK/JBR của Android Studio nếu tương thích. Trong PowerShell, nếu `java -version` lỗi, gán `$env:JAVA_HOME='C:\Program Files\Android\Android Studio\jbr'` (đổi đường dẫn theo máy), sau đó `$env:Path="$env:JAVA_HOME\bin;$env:Path"`.
4. Giải nén ZIP vào `C:\Projects\AnimeVote` hoặc đường dẫn tương tự (không làm việc ngay trong ZIP/Drive đồng bộ).

## 2. Khởi động backend
Mở PowerShell tại thư mục gốc dự án. Nếu chưa cài các gói Python, chuẩn bị môi trường một lần:
```powershell
py -3 -m venv .\Server\.venv
.\Server\.venv\Scripts\python.exe -m pip install -r .\Server\requirements.txt
```

Khởi động demo mặc định, sau đó nhấn **Run** trong Android Studio:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\start.ps1
Invoke-RestMethod http://127.0.0.1:5058/api/health
```

Lệnh dùng SQLite demo và giữ dữ liệu giữa các lần chạy. Xem [tài khoản mặc định](evidence/demo-btl/README.md). Để mở backend chính dùng `Server/instance/anime_shop.db`, chạy `start.ps1 -Main` và build Android với `-PapiUrl=http://10.0.2.2:5000/`.

## 3. Build Android
Mở PowerShell thứ hai, vào `Android` từ gốc dự án:
```powershell
cd C:\Projects\AnimeVote\Android
powershell -ExecutionPolicy Bypass -File .\bootstrap-gradle.ps1
```
Script tải Gradle 8.9 từ nguồn chính thức, kiểm SHA-256 rồi sinh Gradle wrapper. Gói không bao gồm wrapper JAR vì môi trường offline; bootstrap cần Internet. Mở Android Studio > Open > chọn **AnimeVote/Android** (không chọn cả thư mục Server). Chọn Gradle JDK 17 hoặc Embedded JDK tương thích, Sync Project with Gradle Files. Nếu hỏi SDK path, chọn SDK đã cài; `local.properties` tự sinh. Chọn emulator > Run app (Shift+F10). Có thể build terminal sau khi Sync:
```powershell
.\gradlew.bat :app:assembleDebug
```
APK dự kiến `Android/app/build/outputs/apk/debug/app-debug.apk` sau khi build thành công; không có sẵn trong ZIP.

## 4. Điện thoại thật
Cùng Wi-Fi với máy tính, chạy `ipconfig` tìm IPv4 của adapter đang dùng. Ví dụ `192.168.1.20`. Trong `Android/gradle.properties` thêm:
```
apiUrl=http://192.168.1.20:5058/
```
Đổi IP đúng, có dấu `/` cuối. Sync/rebuild app. Bật Developer Options, USB debugging, cắm USB và cho phép debug. Nếu máy không vào được API, kiểm tra kết nối Wi-Fi và quyền truy cập cổng TCP 5058 trên mạng riêng. Thử `http://IP:5058/api/health` trên điện thoại. Khi quay lại emulator, xóa dòng `apiUrl` để dùng `http://10.0.2.2:5058/`.

## 5. Thao tác demo
Đăng ký tài khoản thử, đăng nhập và chọn anime để bình chọn. Trong Cửa hàng, thêm nhiều sản phẩm vào giỏ, điều chỉnh số lượng, lưu địa chỉ rồi kiểm tra và xác nhận đơn. Mở Đơn hàng để xem chi tiết hoặc hủy khi còn hợp lệ. Dùng tài khoản thứ hai để kiểm tra phân quyền và bảng xếp hạng chung.

### Bộ dữ liệu demo bảo vệ bài tập lớn

Bộ demo bảo vệ dùng SQLite riêng ở `Server/instance/animevote-btl-demo.sqlite3`, cổng `5058` và bản Android cài song song. Mở PowerShell tại thư mục gốc, rồi chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\run_btl_demo.ps1 -BuildAndInstall
```

Lệnh seed **180 phiếu, 40 đơn đủ 5 trạng thái, 8 khách hàng và giỏ mẫu 85.000 đ**, chạy Flask và cài bản verification lên emulator. Emulator dùng API `http://10.0.2.2:5058/`. Xem [hướng dẫn tài khoản và demo](evidence/demo-btl/README.md) và [kế hoạch dữ liệu](docs/KE-HOACH-DU-LIEU-DEMO-BTL.md).

## 6. Kiểm thử và DB
Từ thư mục gốc:
```powershell
py -3 -m unittest discover -s Server/tests -v
py -3 tools/check_project.py
```
Các unittest dùng DB tạm, không thay đổi DB demo. Sau khi Flask hoạt động, có thể kiểm thử HTTP bằng `Server/smoke-http.ps1` hoặc Postman. Mở `Server/instance/anime_shop.db` trong DB Browser for SQLite để kiểm tra bảng. Không chỉnh/xóa khi server đang ghi. Backup an toàn sau khi dừng server hoặc dùng SQLite backup API.

## 7. Bản đồ dự án
- `Android/app/src/main/res/layout`: 23 layout; `docs/UI-REFERENCE.md` là danh sách và ID trước khi tích hợp (có một số ghi chú cũ về layout include, hiện đã bỏ include home khỏi activity_main).
- `Android/app/src/main/java/com/example/animevote/MainActivity.kt`: điều hướng, xử lý sự kiện, hiển thị, đăng nhập, chọn ảnh đại diện. Dùng chung các screen view thay vì 15 Activity.
- `network/ApiService.kt`: Retrofit, HTTP, JSON và lỗi.
- `Server/schema.sql`: bảng và ràng buộc. `database.py`: seed và migration. `service.py`: nghiệp vụ và xác thực. `app.py`: khởi tạo Flask. `admin.py` và `templates/admin`: phiên web và giao diện xử lý đơn.
- `Server/data/products_catalog.json`: catalog nguồn; `Server/tests`: kiểm thử; `docs/API.md`: hợp đồng API; `original-spec.md`: tài liệu gốc để đối chiếu; `PROJECT_STATE.md`: trạng thái; `AGENTS.md`: chỉ dẫn đọc theo task.

## 8. Khắc phục lỗi
| Lỗi | Kiểm tra |
|---|---|
| SDK location not found | Mở Android Studio SDK Manager; tạo local.properties theo SDK thật |
| Gradle/JDK incompatible | Đặt Gradle JDK phù hợp, AGP 8.7.3 và Gradle 8.9 |
| Không tải dependency | Kiểm tra mạng, proxy; không bật Gradle offline ở lần đầu |
| Connection refused/timeout | Flask còn chạy? URL đúng môi trường? Firewall? |
| HTTP 401 | Đăng nhập lại; token hết hạn sau 7 ngày |
| Database error | Xem terminal Flask; dùng DB mới đúng schema (không tự ghi đè DB cũ) |
| App bị crash | Android Studio Logcat, lọc `com.example.animevote`, ghi lại stack trace |

## 9. Deploy online (sau nghiệm thu local)
Chọn hosting Python có ổ lưu trữ bền vững, đặt ANIMEVOTE_DB tới đường dẫn persistent; chạy WSGI server production (Gunicorn/Waitress), HTTPS, backup, log, hạn chế request và bảo vệ thông tin cá nhân. Không công khai Flask development server. Trong `Android/gradle.properties` đặt `releaseApiUrl=https://ten-mien-thuc/`. Không dùng URL placeholder release. Trước khi phát hành cần kiểm thử bảo mật, quy định dữ liệu, quyền ảnh/tài nguyên và yêu cầu Google Play thực tế.
