# AnimeVote

AnimeVote là app Android để bình chọn anime và đặt mua sticker, móc khóa. Quản trị viên có thể xử lý đơn trên Android hoặc trình duyệt. Bản demo có **25 anime, 65 sản phẩm, 180 phiếu mẫu, 40 đơn mẫu** và một giỏ hàng **85.000 đ** khi tạo dữ liệu lần đầu.

[Chạy demo](#chạy-demo) · [Đăng nhập](#đăng-nhập-demo) · [Kịch bản trình bày](#kịch-bản-demo-5-phút) · [Xử lý lỗi](#xử-lý-lỗi)

## Chạy demo

Cần **Windows, Python 3.11 hoặc 3.12, Android Studio, JDK 17** và một emulator. Cài Android SDK Platform 35 trong **SDK Manager**. Gradle wrapper đã có trong dự án. Lần build đầu cần tải các thư viện.

1. Mở PowerShell ở thư mục chứa README này và chạy:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\Server\start.ps1
   ```

2. Mở thư mục `Android` trong Android Studio, chọn emulator rồi bấm **Run ▶**. App debug kết nối backend qua `http://10.0.2.2:5058/`.
3. Nếu chỉ cần trình diễn web quản trị, mở trang trên trình duyệt sau khi backend chạy. [Đăng nhập quản trị web](http://127.0.0.1:5058/admin/login)

Lệnh chạy lần đầu tạo dữ liệu mẫu trong `Server/instance/animevote-btl-demo.sqlite3`. Các lần sau giữ phiếu, giỏ và đơn đã phát sinh. Kiểm tra backend tại [API health](http://127.0.0.1:5058/api/health).

## Đăng nhập demo

Sau khi chạy backend, mở file `Server/instance/animevote-btl-logins.json` để lấy **mật khẩu đang dùng trên máy**. Mỗi máy mới tự tạo giá trị riêng khi chưa có file này.

| Vai trò | Mở ở đâu | Email | Trường mật khẩu | Mật khẩu mẫu có thể tự đặt |
| --- | --- | --- | --- | --- |
| Khách trình bày | Màn đăng nhập Android | `customer-1@example.test` | `customer_password` | `ViDu-Khach-AnimeVote` |
| Quản trị | **Đăng nhập quản trị** trên Android hoặc [trang web quản trị](http://127.0.0.1:5058/admin/login) | `admin-preview@example.test` | `admin_password` | `ViDu-QuanTri-AnimeVote` |
| Khách phụ | Màn đăng nhập Android | `demo.btl.customer08@example.test` | `sample_customer_password` | `ViDu-KhachPhu-AnimeVote` |

Trên máy đã chạy demo, có thể xem các mật khẩu đang dùng ngay trong PowerShell:

```powershell
Get-Content .\Server\instance\animevote-btl-logins.json
```

<details>
<summary>Dùng đúng các mật khẩu mẫu trong bảng trên bản cài mới</summary>

Chạy khối lệnh này từ thư mục gốc để tạo file mật khẩu mẫu và khởi động demo. Nếu đã có file, lệnh giữ cấu hình hiện tại.

```powershell
$demoLoginsPath = '.\Server\instance\animevote-btl-logins.json'
if (-not (Test-Path -LiteralPath $demoLoginsPath)) {
    New-Item -ItemType Directory -Path (Split-Path $demoLoginsPath) -Force | Out-Null
    @{
        customer_password = 'ViDu-Khach-AnimeVote'
        admin_password = 'ViDu-QuanTri-AnimeVote'
        sample_customer_password = 'ViDu-KhachPhu-AnimeVote'
    } | ConvertTo-Json | Set-Content -LiteralPath $demoLoginsPath -Encoding ASCII
}
powershell -ExecutionPolicy Bypass -File .\Server\start.ps1
```

Các giá trị `ViDu-...` là mật khẩu công khai dành cho bộ dữ liệu thử trên máy cục bộ. Git bỏ qua file chứa mật khẩu đang dùng.

</details>

## Kịch bản demo 5 phút

| Bước | Thao tác trên màn hình | Kết quả để chỉ khi trình bày |
| --- | --- | --- |
| 1. Đăng nhập khách | Mở Android và đăng nhập `customer-1@example.test`. | Trang chủ chào **Nguyễn Minh Anh** và hiển thị anime nổi bật. |
| 2. Bình chọn | Vào **Bình chọn**, tìm **Attack on Titan**, chọn phim rồi bấm **Bình chọn**. Dùng **Trước** và **Sau** để xem bảng xếp hạng. | Trên dữ liệu mới, tổng phiếu tăng **180 → 181**, phim tăng **22 → 23**. Bảng có 5 anime mỗi trang, thứ hạng tính trên toàn bộ bảng. |
| 3. Đặt hàng | Vào **Cửa hàng → Giỏ hàng → Kiểm tra và đặt hàng**. Kiểm tra địa chỉ mẫu rồi bấm **Đặt hàng**. Mở **Xem đơn hàng** và ghi lại mã đơn mới. | Giỏ mẫu có **1 bộ sticker Naruto** và **2 móc khóa Naruto & Sasuke**, tổng **85.000 đ**. Đơn hiện **Chờ xác nhận**. |
| 4. Admin xác nhận | Trên web, đăng nhập quản trị, tìm mã đơn, mở chi tiết, chọn **Đã xác nhận** rồi bấm **Cập nhật trạng thái**. Nếu dùng Android, đăng xuất khách, chọn **Đăng nhập quản trị**, mở mục **Đơn hàng** và xác nhận cùng mã. | Chi tiết hiển thị hai dòng hàng, địa chỉ, tổng tiền và mốc xác nhận trong lịch sử. |
| 5. Khách kiểm tra | Quay lại **Đơn hàng của tôi** trên Android và mở lại đơn vừa đặt. | Cùng mã đơn chuyển sang **Đã xác nhận**. |

Mã đơn được cấp khi đặt. Số phiếu trong bảng là mốc của dữ liệu mới. Nếu đã diễn tập, đối chiếu số trước và sau mỗi thao tác.

Có thể giới thiệu thêm bộ lọc **Nhãn dán / Móc khóa**, **Lịch sử bình chọn** trong Cài đặt và dashboard quản trị Android theo **Hôm nay / 7 ngày / 30 ngày**.

[Ảnh bảng xếp hạng](evidence/ui/06-vote-result.png) · [Ảnh giỏ hàng](evidence/commerce-ui/01-cart.png) · [Ảnh dashboard quản trị](evidence/admin-android/dashboard.png) · [Tài liệu ôn bảo vệ](docs/ON-THI-BTL-ANIMEVOTE.md)

## Diễn tập lại

Để nạp lại giỏ mẫu, các phiếu và đơn đã đánh dấu là dữ liệu mẫu, chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\run_btl_demo.ps1
```

Các phiếu và đơn bạn tự tạo vẫn còn. Thêm `-BuildAndInstall` để build và cài APK song song `com.example.animevote.verification` lên emulator đang mở. [Nhật ký nghiệm thu demo](evidence/demo-btl/README.md)

## Xử lý lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| App không tải được anime hoặc sản phẩm | Mở [API health](http://127.0.0.1:5058/api/health). Kiểm tra bản debug đang dùng `http://10.0.2.2:5058/` trên emulator và xem log trong `evidence/demo-btl/`. |
| Báo sai mật khẩu hoặc hết phiên | Đối chiếu đúng trường trong `Server/instance/animevote-btl-logins.json` và đăng nhập lại. Với quản trị Android, chọn **Đăng nhập quản trị** ở màn đăng nhập. |
| App dùng nhầm backend | Build lại sau khi kiểm tra thiết lập `apiUrl` trong `Android/gradle.properties`. Khi chạy emulator với bộ demo mặc định, có thể bỏ dòng cấu hình riêng để dùng cổng `5058`. |
| Báo thiếu SDK hoặc JDK | Cài SDK Platform 35 trong Android Studio và chọn JDK 17 cho Gradle. |
| Giỏ mẫu đã trống | Nạp lại bộ mẫu hoặc thêm 1 bộ sticker Naruto và 2 móc khóa Naruto & Sasuke từ Cửa hàng. |

## Môi trường phát triển

- **Build APK bằng terminal.** Từ thư mục `Android`, chạy `.\gradlew.bat :app:assembleDebug`. APK nằm trong `app/build/outputs/apk/debug/`.
- **Dùng điện thoại thật.** Cắm USB để cài app, kết nối cùng mạng Wi-Fi với máy chủ và đặt `apiUrl=http://IP_MAY_TINH:5058/` trong `Android/gradle.properties`. Kiểm tra `http://IP_MAY_TINH:5058/api/health` trên điện thoại rồi build lại.
- **Chạy backend chính.** Dùng `powershell -ExecutionPolicy Bypass -File .\Server\start.ps1 -Main` và build với `-PapiUrl=http://10.0.2.2:5000/` để làm việc với `Server/instance/anime_shop.db`. Cấu hình web quản trị và các endpoint ở tài liệu API. [Tài liệu API](docs/API.md)
- **Kiểm tra dự án.** Chạy `py -3 -m unittest discover -s Server/tests -v` và `py -3 tools/check_project.py` từ thư mục gốc. Bộ unittest dùng SQLite thử.

### Mã nguồn

| Thư mục | Nội dung |
| --- | --- |
| [Android](Android/) | Kotlin, XML, RecyclerView, Retrofit và Gson. Chứa app khách, app quản trị và hình minh họa. |
| [Server](Server/) | Flask, SQLite, xử lý đăng nhập, bình chọn, giỏ, đơn hàng và web quản trị. |
| [docs](docs/) | Hợp đồng API, kịch bản demo và tài liệu ôn bảo vệ. |
| [evidence](evidence/) | Ảnh màn hình và kết quả kiểm tra trên emulator. |

Dữ liệu và giá bán phục vụ bài tập lớn. Trạng thái vận chuyển dùng để minh họa quy trình xử lý đơn. Lịch sử thay đổi được ghi trong [PROJECT_STATE.md](PROJECT_STATE.md).
