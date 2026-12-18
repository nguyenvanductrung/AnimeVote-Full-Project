# AnimeVote — dự án Android và Server (bản demo mở rộng 15 màn hình)

## Đọc trước
Dự án dùng Kotlin + XML, một Activity chứa các screen view, RecyclerView, Retrofit/Gson và Coroutines; Python Flask và SQLite trên server. Tái sử dụng bộ 15 giao diện XML ngày 26/11 và catalog 65 sản phẩm có sẵn. Có 25 tựa anime suy ra từ catalog (không phải bộ 8 phim/4 sản phẩm của tài liệu ban đầu). Các trường metadata chưa có nguồn để trống. Ảnh poster/sản phẩm là vector placeholder; URL nguồn catalog được giữ để đối chiếu, không tự hotlink hoặc phân phối ảnh thương mại. Dữ liệu sản phẩm là tham khảo, không xác nhận giá/tồn kho. Đơn đặt thử, không thanh toán/vận chuyển thật. Tài khoản, hồ sơ, phiếu, địa chỉ, đơn hàng ở SQLite server; Android chỉ lưu token đăng nhập trong SharedPreferences riêng của app để duy trì phiên demo.

### Trạng thái
- Bản nâng cấp giao diện 18/12/2026 đã build và chạy trên Pixel 6. Xem `PROJECT_STATE.md`, `docs/ART-DIRECTION.md` và ảnh trong `evidence/ui/` để đối chiếu.
- Có mã nguồn 15 màn hình/trạng thái và layout hỗ trợ, API và dữ liệu seed.
- 7 nhóm unittest service + SQLite đã chạy đạt; kiểm tra tài nguyên XML và ID đạt. Xem `evidence/`.
- APK debug đã build và kiểm thử trên Pixel 6. Xem giới hạn kiểm thử trong `PROJECT_STATE.md`.
- Chưa kiểm chứng giống Figma từng pixel; sử dụng bản XML lưu trước. Chưa có email reset, trang quản trị/chuyển trạng thái đơn, thanh toán, chống spam/rate limit, idempotency server. Đơn hàng demo mặc định pending; bộ lọc completed sẽ trống nếu chưa có quy trình quản trị. Xoay màn hình có thể làm mất trạng thái UI chưa lưu; POST không tự retry, phải kiểm tra kết quả trước khi gửi lại. HTTPS và bảo vệ token (ví dụ lưu mã hóa/Keystore) cần trước khi phát hành. Không sử dụng dữ liệu cá nhân thật trong môi trường HTTP local.
- Khác yêu cầu bài thực hành gốc dùng SQLiteOpenHelper và file Android; xác nhận giảng viên.

## 1. Cài môi trường Windows
1. Cài Android Studio từ https://developer.android.com/studio. Trong SDK Manager cài Android SDK Platform 35, Android SDK Build-Tools 35.x, Platform-Tools, Android Emulator; tạo thiết bị ảo API 35 (Google APIs, x86_64/arm64 phù hợp máy).
2. Cài Python 3.11 hoặc 3.12 từ https://www.python.org/downloads/ (chọn Add Python to PATH). Kiểm tra `py -3 --version`.
3. JDK 17 trở lên phù hợp Gradle 8.9; dùng Embedded JDK/JBR của Android Studio nếu tương thích. Trong PowerShell, nếu `java -version` lỗi, gán `$env:JAVA_HOME='C:\Program Files\Android\Android Studio\jbr'` (đổi đường dẫn theo máy), sau đó `$env:Path="$env:JAVA_HOME\bin;$env:Path"`.
4. Giải nén ZIP vào `C:\Projects\AnimeVote` hoặc đường dẫn tương tự (không làm việc ngay trong ZIP/Drive đồng bộ).

## 2. Khởi động backend
Mở PowerShell tại thư mục gốc dự án:
```powershell
cd Server
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app run --host 0.0.0.0 --port 5000
```
Hoặc chạy `powershell -ExecutionPolicy Bypass -File .\start.ps1` trong Server. Giữ terminal chạy. Không bật debug khi dùng LAN. SQLite được tạo tự động tại `Server/instance/anime_shop.db`.
Mở PowerShell thứ hai:
```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
(Invoke-RestMethod http://127.0.0.1:5000/api/anime).Count
(Invoke-RestMethod http://127.0.0.1:5000/api/products).Count
```
Kỳ vọng `status=ok`, 25 và 65. Nếu Flask báo cổng bị chiếm, đổi port và sửa apiUrl tương ứng. Không xóa DB nếu muốn giữ dữ liệu.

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
apiUrl=http://192.168.1.20:5000/
```
Đổi IP đúng, có dấu `/` cuối. Sync/rebuild app. Bật Developer Options, USB debugging, cắm USB và cho phép debug. Nếu máy không vào được API, kiểm tra Firewall (chỉ mở TCP 5000 trên mạng riêng), cùng Wi-Fi và thử URL `http://IP:5000/api/health` trên trình duyệt điện thoại. Emulator dùng mặc định `10.0.2.2` chứ không phải localhost. Điện thoại thật dùng IP LAN. Khi quay lại emulator, xóa dòng apiUrl.

## 5. Thao tác demo
Đăng ký tài khoản thử (email giả hợp lệ, ví dụ `demo@example.test`, mật khẩu từ 8 ký tự), đăng nhập. Vào Bình chọn, chọn anime, bấm Bình chọn rồi kiểm tra bảng xếp hạng. Cửa hàng lần đầu hiển thị chưa có đơn; chọn Xem sản phẩm, lọc/nhập tìm kiếm, tăng/giảm số lượng, xác nhận đơn. Vào Cài đặt kiểm tra hồ sơ, đổi mật khẩu, địa chỉ, đơn hàng, lịch sử; đăng xuất. Tạo tài khoản thứ hai để kiểm tra đơn/lịch sử riêng biệt và bảng xếp hạng dùng chung. Không dùng thông tin cá nhân thật cho demo.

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
- `Server/schema.sql`: bảng, ràng buộc; `database.py`: seed; `service.py`: nghiệp vụ, xác thực và phân quyền; `app.py`: Flask HTTP adapter.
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
