# AnimeVote – Bộ giao diện Android XML

Tài liệu ID ban đầu được giữ để đối chiếu. Giao diện hiện tại đã được nâng cấp theo `docs/ART-DIRECTION.md`. Kết quả chạy trên Pixel 6 nằm trong `PROJECT_STATE.md` và `evidence/ui/`.

15 màn hình/trạng thái theo danh sách Page 1 đã chốt; thêm layout hỗ trợ. Đây là bản dựng tham khảo, chưa đối chiếu từng pixel với Figma do không có bản xuất hình/layer gốc trong phiên hiện tại. Màu tím và icon vector là tài nguyên thay thế. Không sửa Figma.

## Cài vào Android Studio
1. Sao lưu thư mục res của dự án.
2. Giải nén và chép các file trong `app/src/main/res` sang thư mục cùng tên của dự án. Không ghi đè file trùng tên khi chưa đối chiếu. `animevote_colors.xml` dùng các tên màu như `primary`, `background` đã dùng ở bài trước: nếu `colors.xml` đã có tên trùng, giữ một bản khai báo duy nhất.
3. Dự án cần Android Views (Empty Views Activity), minSdk 26 đề xuất. Thêm RecyclerView nếu chưa có: `implementation("androidx.recyclerview:recyclerview:1.3.2")` trong dependencies của app/build.gradle.kts rồi Sync.
4. Mở từng layout, chọn Split/Design. Chọn thiết bị 360dp hoặc 411dp. Dữ liệu minh họa trong danh sách dùng `tools:text`, chỉ hiện Preview; runtime phải gắn adapter, LayoutManager và dữ liệu API.
5. Để chạy từng màn hình Activity: dùng `setContentView(R.layout.activity_login)` hoặc layout cần thử. Nếu template đang tìm R.id.main, thay bằng ID root đúng hoặc sửa đoạn xử lý insets. Với fragment, dùng layout tương ứng trong Fragment; dialog inflate bằng AlertDialog hoặc DialogFragment.
6. `activity_main` chứa `flContainer` và thanh điều hướng. `fragment_home` được include để xem trước; khi lập trình Fragment thật, bỏ include và nạp HomeFragment bằng FragmentManager. Các nút điều hướng cần sự kiện Kotlin.
7. Dùng theme NoActionBar và xử lý system bar insets ở Activity. Không tự vẽ status bar.
8. Mọi chức năng tài khoản, địa chỉ, đơn cá nhân và lịch sử cần API mới; tài liệu backend ban đầu chỉ có bình chọn và cửa hàng demo. Không có logic nghiệp vụ trong gói này.

## Danh sách 15 màn hình
| STT | Màn hình | XML |
|---:|---|---|
| 1 | Đăng nhập | `activity_login.xml` |
| 2 | Đăng ký | `activity_register.xml` |
| 3 | Đăng ký thành công | `activity_register_success.xml` |
| 4 | Đổi mật khẩu | `activity_change_password.xml` |
| 5 | Trang chủ | `activity_main.xml` |
| 6 | Bình chọn | `fragment_vote.xml` |
| 7 | Cửa hàng – Chưa có đơn | `fragment_shop_empty.xml` |
| 8 | Danh sách sản phẩm | `fragment_shop.xml` |
| 9 | Đặt hàng thành công | `activity_order_success.xml` |
| 10 | Địa chỉ giao hàng | `activity_shipping_address.xml` |
| 11 | Cài đặt | `fragment_settings.xml` |
| 12 | Thông tin cá nhân | `activity_profile.xml` |
| 13 | Hộp thoại đăng xuất | `dialog_logout.xml` |
| 14 | Đơn hàng của tôi | `activity_orders.xml` |
| 15 | Lịch sử bình chọn | `activity_vote_history.xml` |

## Layout phụ
`fragment_home`, `view_bottom_navigation`, `item_anime`, `item_vote_result`, `item_product`, `item_order`, `item_vote_history`, `dialog_order` (bổ sung để xác nhận số lượng).

## Kiểm tra
- Tất cả XML được parse bằng thư viện chuẩn Python.
- Kiểm tra tài nguyên @color/@drawable/@string/@layout/@style/@id, kích thước View và ID trùng trong từng file.
- Chưa chạy Gradle/AAPT2, Android Studio hoặc emulator; môi trường không có Android SDK.
- Các ảnh anime là placeholder, không phải ảnh gốc. Thay `ic_image_placeholder` bằng ảnh từ Figma hoặc load URL bằng thư viện ảnh sau này.
- Bản layout chưa đảm bảo giống Figma 100%.

## ID chính theo từng layout
- `activity_login.xml`: `loginRoot`, `imgLogo`, `tvAppName`, `tvLoginTitle`, `tvEmailLabel`, `edtEmail`, `tvPasswordLabel`, `edtPassword`, `tvForgotPassword`, `btnLogin`, `llRegister`, `tvRegister`
- `activity_register.xml`: `registerRoot`, `ibtnBack`, `tvRegisterTitle`, `imgLogo`, `tvFullNameLabel`, `edtFullName`, `tvEmailLabel`, `edtEmail`, `tvPasswordLabel`, `edtPassword`, `tvConfirmPasswordLabel`, `edtConfirmPassword`, `btnRegister`, `tvLogin`
- `activity_register_success.xml`: `registerSuccessRoot`, `imgSuccess`, `tvSuccessTitle`, `tvSuccessMessage`, `btnGoLogin`
- `activity_change_password.xml`: `changePasswordRoot`, `ibtnBack`, `tvScreenTitle`, `tvCurrentPasswordLabel`, `edtCurrentPassword`, `tvNewPasswordLabel`, `edtNewPassword`, `tvConfirmPasswordLabel`, `edtConfirmPassword`, `btnChangePassword`
- `view_bottom_navigation.xml`: `llBottomNavigation`, `btnNavHome`, `btnNavVote`, `btnNavShop`, `btnNavSettings`
- `activity_main.xml`: `main`, `flContainer`
- `fragment_home.xml`: `homeRoot`, `tvAppName`, `btnMenu`, `tvGreeting`, `llHomeBanner`, `btnGoVote`, `btnHomeVote`, `btnHomeShop`, `rvFeaturedAnime`
- `fragment_vote.xml`: `voteRoot`, `tvVoteTitle`, `spAnime`, `btnVote`, `pbVote`, `btnRefresh`, `tvResults`, `rvVoteResults`, `voteResultsHeader`, `votePagination`, `btnVotePreviousPage`, `tvVotePage`, `btnVoteNextPage`
- `fragment_shop_empty.xml`: `shopEmptyRoot`, `tvShopTitle`, `imgEmpty`, `tvEmptyTitle`, `tvEmptyMessage`, `btnBrowseProducts`, `btnMyOrders`
- `fragment_shop.xml`: `shopRoot`, `tvShopTitle`, `edtSearchProduct`, `btnFilterAll`, `btnFilterSticker`, `btnFilterKeychain`, `pbProducts`, `rvProducts`, `btnMyOrders`
- `activity_order_success.xml`: `orderSuccessRoot`, `imgSuccess`, `tvSuccessTitle`, `tvSuccessMessage`, `btnViewOrders`, `btnContinueShopping`
- `activity_shipping_address.xml`: `shippingAddressRoot`, `ibtnBack`, `tvScreenTitle`, `tvRecipientNameLabel`, `edtRecipientName`, `tvPhoneLabel`, `edtPhone`, `tvProvinceLabel`, `edtProvince`, `tvDistrictLabel`, `edtDistrict`, `tvWardLabel`, `edtWard`, `tvAddressDetailLabel`, `edtAddressDetail`, `cbDefaultAddress`, `btnSaveAddress`
- `fragment_settings.xml`: `settingsRoot`, `tvSettingsTitle`, `imgAvatar`, `tvUserName`, `tvUserEmail`, `btnProfile`, `tvAccountSection`, `btnChangePassword`, `btnShippingAddress`, `btnMyOrders`, `btnVoteHistory`, `btnLogout`
- `activity_profile.xml`: `profileRoot`, `ibtnBack`, `tvScreenTitle`, `imgAvatar`, `tvChangeAvatar`, `tvFullNameLabel`, `edtFullName`, `tvEmailLabel`, `edtEmail`, `tvPhoneLabel`, `edtPhone`, `btnSaveProfile`
- `dialog_logout.xml`: `logoutDialogRoot`, `tvDialogTitle`, `tvDialogMessage`, `btnCancelLogout`, `btnConfirmLogout`
- `activity_orders.xml`: `ordersRoot`, `ibtnBack`, `tvScreenTitle`, `btnAllOrders`, `btnPendingOrders`, `btnCompletedOrders`, `pbOrders`, `tvEmptyOrders`, `rvOrders`
- `activity_vote_history.xml`: `voteHistoryRoot`, `ibtnBack`, `tvScreenTitle`, `pbVoteHistory`, `tvEmptyVoteHistory`, `rvVoteHistory`
- `item_anime.xml`: `cvAnime`, `imgAnimePoster`, `tvAnimeName`, `tvAnimeYear`, `tvAnimeInfo`
- `item_vote_result.xml`: `cvVoteResult`, `tvRank`, `tvAnimeName`, `tvVoteCount`, `pbVotePercent`
- `item_product.xml`: `cvProduct`, `imgProduct`, `tvProductName`, `tvProductCategory`, `tvProductPrice`, `btnDecrease`, `tvQuantity`, `btnIncrease`, `btnOrder`
- `item_order.xml`: `cvOrder`, `tvOrderId`, `tvOrderStatus`, `tvOrderProduct`, `tvOrderDate`, `tvOrderTotal`
- `item_vote_history.xml`: `cvVoteHistory`, `imgAnimePoster`, `tvAnimeName`, `tvVoteDate`, `tvVoteStatus`
- `dialog_order.xml`: `orderDialogRoot`, `tvSelectedProduct`, `tvQuantityLabel`, `edtQuantity`, `tvOrderTotal`, `btnConfirmOrder`, `btnCancelOrder`
