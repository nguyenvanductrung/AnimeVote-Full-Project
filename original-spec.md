# Hướng dẫn tự code AnimeVote — Kotlin, XML và SQLite trên server (bản 2)

> Bản viết lại từ `Huong-dan-tu-code-AnimeVote-SQLite-Server.md`. Các thay đổi chính:
> - Đưa cảnh báo về yêu cầu môn học lên đầu tài liệu (mục 0).
> - Sửa vị trí gọi `init_db()` để server luôn có bảng và dữ liệu seed khi chạy bằng `flask run`.
> - Tách địa chỉ server theo môi trường bằng `BuildConfig`, không hardcode `10.0.2.2`.
> - Làm rõ xử lý trạng thái giao diện khi gửi phiếu và đơn hàng.
> - Thêm ghi chú múi giờ UTC và các ca kiểm thử còn thiếu.
>
> Đây là tài liệu hướng dẫn thiết kế và tự code, chưa phải dự án mã nguồn đã chạy hoàn chỉnh. Các đoạn mã cần được ghép đúng package, phiên bản Gradle và dữ liệu thực tế của bạn.

## 0. Lưu ý trước khi bắt đầu

1. **Kiến trúc này khác yêu cầu gốc của bài thực hành.** Bài gốc yêu cầu đọc/ghi file nội bộ trên Android và dùng `SQLiteOpenHelper`. Phiên bản này chuyển toàn bộ dữ liệu nghiệp vụ lên server. Hãy xác nhận với giảng viên trước khi nộp bài. Không nên thêm lưu trữ cục bộ chỉ để đối chiếu nếu yêu cầu chính là dữ liệu chỉ nằm trên server.
2. **Dữ liệu đầu vào.** Hai file `anime.json` (8 phim) và `products.json` (4 sản phẩm) đã được đối chiếu với tài liệu: ID liên tục, các `anime_id` của sản phẩm (7, 4, 6, 2) đều tồn tại. Nội dung kiểm thử trong tài liệu là kế hoạch, chưa phải kết quả chạy thực tế.
3. **Múi giờ.** `CURRENT_TIMESTAMP` của SQLite lưu theo UTC. Server trả chuỗi thời gian theo UTC, Android chuyển sang giờ Việt Nam khi hiển thị (xem mục 11.4).

## 1. Mục tiêu và phạm vi

Ứng dụng Android online cho phép bình chọn phim anime yêu thích và đặt thử sản phẩm lưu niệm (nhãn dán, móc khóa). Có hai màn hình:

- `MainActivity`: chọn phim, bình chọn và xem kết quả chung.
- `ShopActivity`: chọn sản phẩm, nhập số lượng, đặt hàng thử và xem đơn gần nhất.

**Toàn bộ phim, sản phẩm, phiếu bình chọn và đơn hàng được lưu trong SQLite trên server.** Điện thoại chỉ gửi yêu cầu HTTP, nhận JSON và giữ dữ liệu trong bộ nhớ tạm khi ứng dụng đang chạy. Trên Android không tạo `votes.json`, `anime_shop.db`, `ShopDbHelper` hay Room. Ứng dụng không tự cộng phiếu rồi coi đó là kết quả chính thức.

Mỗi lần bình chọn thành công là một phiếu, không giới hạn một phiếu mỗi người. Đơn hàng là đơn mô phỏng, không có thanh toán, địa chỉ giao hàng hay tài khoản. Đơn gần nhất là đơn chung của môi trường demo. Nếu phát triển cửa hàng thật, cần xác thực và chỉ trả về đơn của người dùng tương ứng.

## 2. Công nghệ và kiến trúc

| Thành phần | Công nghệ | Nhiệm vụ |
| --- | --- | --- |
| Android | Kotlin, Android Views, XML | Giao diện và sự kiện |
| Thiết kế | Figma | Vẽ hai màn hình trước khi code XML |
| Kết nối | Retrofit, Gson, Kotlin coroutines | Gửi REST API và đọc JSON |
| Backend | Python, Flask | Kiểm tra dữ liệu, xử lý nghiệp vụ |
| Database | SQLite (`sqlite3` của Python) | Lưu dữ liệu tập trung trong `anime_shop.db` |
| Kiểm thử | Postman hoặc PowerShell, Android Studio, DB Browser for SQLite (tùy chọn) | Kiểm tra API, UI và dữ liệu |

```mermaid
flowchart TD
    A[Android A - Kotlin/XML] <-->|HTTP/JSON| S[Flask REST API]
    B[Android B - Kotlin/XML] <-->|HTTP/JSON| S
    S <-->|SQL| D[(SQLite - anime_shop.db)]
```

SQLite là cơ sở dữ liệu dạng file, không có tiến trình database server riêng. File nằm trên máy chạy Flask. Android không tải file `.db` về và không kết nối SQL trực tiếp. Ví dụ, A bình chọn Totoro 3 lần và B bình chọn 2 lần. Khi tải lại kết quả, cả hai thiết bị cùng thấy 5 phiếu, với điều kiện ban đầu bằng 0.

## 3. Tạo dự án và cây thư mục

Trong Android Studio, chọn **New Project → Empty Views Activity**, ngôn ngữ Kotlin. Ví dụ đặt dự án Android tại `C:\app_A\Ma_Nguon\AnimeVote\Android`, rồi tạo thư mục `Server` bên cạnh. Chạy màn hình mặc định của template trước khi sửa.

```text
AnimeVote/
├── Android/
│   ├── settings.gradle.kts
│   ├── build.gradle.kts
│   └── app/
│       ├── build.gradle.kts
│       └── src/
│           ├── debug/
│           │   └── AndroidManifest.xml        # HTTP nội bộ khi phát triển
│           └── main/
│               ├── AndroidManifest.xml
│               ├── java/com/example/animevote/
│               │   ├── MainActivity.kt
│               │   ├── ShopActivity.kt
│               │   ├── model/
│               │   │   ├── Anime.kt
│               │   │   ├── Vote.kt
│               │   │   ├── Product.kt
│               │   │   └── Order.kt
│               │   ├── network/
│               │   │   ├── ApiService.kt
│               │   │   └── RetrofitClient.kt
│               │   └── util/
│               │       └── TimeFormat.kt
│               └── res/
│                   ├── layout/
│                   │   ├── activity_main.xml
│                   │   └── activity_shop.xml
│                   ├── menu/main_menu.xml
│                   ├── drawable/
│                   └── values/
│                       ├── strings.xml
│                       ├── colors.xml
│                       └── themes.xml
└── Server/
    ├── app.py
    ├── database.py
    ├── schema.sql
    ├── requirements.txt
    ├── .gitignore
    ├── data/
    │   ├── anime.json
    │   └── products.json
    ├── instance/
    │   └── anime_shop.db                      # Sinh ra khi khởi tạo
    └── routes/
        ├── __init__.py
        ├── anime.py
        ├── votes.py
        ├── products.py
        └── orders.py
```

Đây là cây thư mục mục tiêu. Khi mới học, có thể viết toàn bộ route trong `app.py`. Sau khi chạy được, mới tách thành Blueprint trong `routes/`. Thay `com.example.animevote` bằng package thật của dự án.

## 4. Chuẩn bị dữ liệu đầu vào

Chuyển hai file dữ liệu của bài tập vào `Server/data/`, giữ nguyên ID và tên khóa. Không tự đổi ID hay ghi đè dữ liệu gốc.

| File | Các khóa |
| --- | --- |
| `anime.json` | `id`, `title`, `year`, `director`, `duration_minutes`, `source_url` |
| `products.json` | `id`, `anime_id`, `name`, `category`, `price_vnd` |

Bộ dữ liệu gốc gồm 8 phim (ID 1–8) và 4 sản phẩm (ID 1–4). Các `anime_id` của sản phẩm là 7, 4, 6, 2 và đều tồn tại trong danh sách phim. Quy tắc:

- `anime_id` của sản phẩm phải tồn tại trong danh sách phim.
- `category` chỉ nhận `sticker` hoặc `keychain`.
- Giá là số nguyên VND, ví dụ `15000`.

Nguồn tham khảo phim: [Studio Ghibli](https://www.ghibli.jp/works/). Tên và giá sản phẩm chỉ là dữ liệu thử nghiệm.

## 5. Thiết kế giao diện trên Figma trước khi code XML

Tạo hai frame Android, ví dụ 360 × 800 đơn vị thiết kế, dùng Auto Layout dọc, lề 16, khoảng cách 8–16. Khi code XML, dùng `dp` cho kích thước và `sp` cho chữ. Không cố định chiều cao màn hình theo Figma. Gợi ý: tiêu đề 22sp đậm, nội dung 16sp, chữ phụ 14sp, nút cao tối thiểu 48dp. Đây là thông số gợi ý, có thể điều chỉnh theo bản Figma của bạn.

### 5.1. Màn hình bình chọn — `activity_main.xml`

Dùng `ScrollView` chứa một `LinearLayout` dọc. Giữ ID `main` nếu template Android Studio đang tham chiếu `R.id.main` để xử lý system insets.

| View | ID | Nội dung và chức năng |
| --- | --- | --- |
| TextView | `tvVoteTitle` | Bình chọn phim anime yêu thích |
| Button | `btnMenu` | Mở menu |
| Spinner | `spAnime` | Dòng đầu “Chọn phim”, sau đó là danh sách phim từ API |
| Button | `btnVote` | Bình chọn |
| ProgressBar | `pbVote` | Hiện khi đang tải hoặc gửi dữ liệu |
| TextView | `tvResults` | Kết quả bình chọn chung, giảm dần theo số phiếu |
| Button | `btnRefresh` | Tải lại kết quả |

Các trạng thái cần vẽ: chưa tải dữ liệu, tải thành công, chưa có phiếu, đang gửi phiếu, lỗi kết nối. Nút bình chọn bị vô hiệu hóa khi đang gửi yêu cầu hoặc khi chưa tải được danh sách phim.

### 5.2. Màn hình cửa hàng — `activity_shop.xml`

| View | ID | Nội dung và chức năng |
| --- | --- | --- |
| TextView | `tvShopTitle` | Cửa hàng lưu niệm |
| Spinner | `spProduct` | Dòng đầu “Chọn sản phẩm”, sau đó là tên và đơn giá |
| EditText | `etQuantity` | Số lượng, `inputType="number"`, mặc định 1 |
| Button | `btnOrder` | Đặt hàng thử |
| ProgressBar | `pbOrder` | Hiện khi đang gửi đơn |
| TextView | `tvLatestOrder` | Đơn hàng gần nhất (đơn chung của demo) |

Thêm chuỗi hiển thị vào `res/values/strings.xml`. Dùng nút Back của hệ thống để quay về màn hình bình chọn. Chưa cần Activity đăng nhập hay quản trị.

### 5.3. Menu và Intent

Tạo `res/menu/main_menu.xml` với item `action_shop`, tiêu đề “Cửa hàng”. Trong sự kiện `btnMenu`, tạo `PopupMenu`, inflate menu và mở `ShopActivity` bằng Intent tường minh:

```kotlin
val popup = PopupMenu(this, btnMenu)
popup.menuInflater.inflate(R.menu.main_menu, popup.menu)
popup.setOnMenuItemClickListener { item ->
    if (item.itemId == R.id.action_shop) {
        startActivity(Intent(this, ShopActivity::class.java))
        true
    } else false
}
popup.show()
```

Đăng ký `ShopActivity` trong `<application>` nếu chưa có:

```xml
<activity android:name=".ShopActivity" android:exported="false" />
```

**Mốc kiểm tra:** mở được hai màn hình. Bấm Menu → Cửa hàng → Back không gây lỗi. Làm bước này trước khi kết nối backend.

## 6. Thiết kế SQLite trên server

### 6.1. Quan hệ dữ liệu

```mermaid
erDiagram
    ANIME ||--o{ VOTES : receives
    ANIME ||--o{ PRODUCTS : has
    PRODUCTS ||--o{ ORDERS : ordered
    ANIME {
        int id PK
        string title
        int year
        string director
        int duration_minutes
        string source_url
    }
    VOTES {
        int id PK
        int anime_id FK
        string created_at
    }
    PRODUCTS {
        int id PK
        int anime_id FK
        string name
        string category
        int price_vnd
    }
    ORDERS {
        int id PK
        int product_id FK
        int quantity
        int unit_price_vnd
        string created_at
    }
```

Mỗi phiếu là một dòng trong `votes`. Mỗi đơn thử là một dòng trong `orders`, cho một loại sản phẩm. `unit_price_vnd` là đơn giá tại thời điểm mua, do server lấy từ bảng `products`. Tổng tiền được tính bằng `quantity * unit_price_vnd`.

### 6.2. File `Server/schema.sql`

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS anime (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    year INTEGER NOT NULL,
    director TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    source_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS votes (
    id INTEGER PRIMARY KEY,
    anime_id INTEGER NOT NULL REFERENCES anime(id),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    anime_id INTEGER NOT NULL REFERENCES anime(id),
    name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('sticker', 'keychain')),
    price_vnd INTEGER NOT NULL CHECK (price_vnd >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 99),
    unit_price_vnd INTEGER NOT NULL CHECK (unit_price_vnd >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_votes_anime ON votes(anime_id);
CREATE INDEX IF NOT EXISTS idx_products_anime ON products(anime_id);
CREATE INDEX IF NOT EXISTS idx_orders_product ON orders(product_id);
```

Mọi câu lệnh dùng `IF NOT EXISTS`, nên chạy lại file này không làm hỏng dữ liệu.

### 6.3. File `Server/database.py`

Mỗi lần mở kết nối cần bật khóa ngoại. Dùng đường dẫn tuyệt đối dựa trên vị trí file, không phụ thuộc thư mục đang đứng trong terminal.

```python
from pathlib import Path
import json
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'instance' / 'anime_shop.db'
SCHEMA_PATH = BASE_DIR / 'schema.sql'
DATA_DIR = BASE_DIR / 'data'


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    return db


def init_db():
    """Tạo bảng và seed dữ liệu. An toàn khi gọi nhiều lần."""
    anime_list = json.loads((DATA_DIR / 'anime.json').read_text(encoding='utf-8'))
    products = json.loads((DATA_DIR / 'products.json').read_text(encoding='utf-8'))
    schema = SCHEMA_PATH.read_text(encoding='utf-8')

    db = get_db()
    try:
        db.executescript(schema)
        with db:  # commit khi thành công, rollback khi có lỗi
            for film in anime_list:
                db.execute(
                    '''INSERT INTO anime (id, title, year, director, duration_minutes, source_url)
                       VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING''',
                    (film['id'], film['title'], film['year'], film['director'],
                     film['duration_minutes'], film['source_url'])
                )
            for item in products:
                db.execute(
                    '''INSERT INTO products (id, anime_id, name, category, price_vnd)
                       VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING''',
                    (item['id'], item['anime_id'], item['name'],
                     item['category'], item['price_vnd'])
                )
    finally:
        db.close()
```

Giải thích các điểm quan trọng:

- `executescript` chạy toàn bộ `schema.sql`. Vì các câu lệnh đều có `IF NOT EXISTS`, gọi lại không gây lỗi.
- `ON CONFLICT(id) DO NOTHING` bảo đảm seed không nhân bản bản ghi khi chạy lại.
- `with db:` commit khi xong và rollback khi có exception. Khối `finally` đóng kết nối trong mọi trường hợp.
- `init_db()` **không xóa** bảng phiếu và đơn hàng. Khi server khởi động lại, dữ liệu người dùng vẫn còn.
- Không cần gọi `init_db()` thủ công sau lần chạy đầu. Mục 7.2 đặt lệnh gọi ở cấp module để chạy tự động.

**Mốc kiểm tra:** sau khi chạy server lần đầu, file `instance/anime_shop.db` tồn tại. Với bộ dữ liệu gốc, database có 8 phim, 4 sản phẩm và 0 phiếu, 0 đơn. Kiểm tra bằng DB Browser for SQLite hoặc:

```python
import sqlite3
db = sqlite3.connect('instance/anime_shop.db')
print(db.execute('SELECT COUNT(*) FROM anime').fetchone())     # (8,)
print(db.execute('SELECT COUNT(*) FROM products').fetchone())  # (4,)
```

## 7. Xây dựng backend Flask

### 7.1. Cài môi trường trên Windows

Mở terminal tại thư mục `Server/`:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install Flask
.venv\Scripts\python.exe -m pip freeze > requirements.txt
```

Không cần cài MySQL hay package `sqlite3` riêng, vì `sqlite3` có sẵn trong thư viện chuẩn của Python. Thêm `.venv/`, `__pycache__/` và `instance/` vào `.gitignore` để không đẩy database thật lên Git.

### 7.2. File `app.py`

```python
from flask import Flask, jsonify
from database import init_db

app = Flask(__name__)

# Đặt ở cấp module, không đặt trong if __name__ == '__main__'.
# Lý do: lệnh `flask run` không chạy khối __main__, nên bảng và seed sẽ không được tạo.
init_db()


@app.errorhandler(404)
def not_found(_e):
    return jsonify(message='Không tìm thấy tài nguyên'), 404


@app.errorhandler(500)
def server_error(_e):
    # Không trả stack trace cho client; lỗi chi tiết ghi vào log phía server.
    return jsonify(message='Lỗi máy chủ'), 500


@app.get('/api/health')
def health():
    return jsonify(status='ok')
```

Lưu ý: khi chạy với `--debug`, reloader của Flask có thể import module hai lần, nên `init_db()` sẽ chạy hai lần. Điều này an toàn vì hàm đã idempotent.

Chạy server cục bộ:

```powershell
.venv\Scripts\python.exe -m flask --app app run --host 0.0.0.0 --port 5000
```

Mở `http://127.0.0.1:5000/api/health` trên máy tính để kiểm tra. Chỉ dùng server phát triển của Flask khi học và thử nghiệm. Không công khai debug server ra Internet.

### 7.3. Hợp đồng REST API

| Method | Đường dẫn | Input | Output thành công |
| --- | --- | --- | --- |
| GET | `/api/health` | Không | 200: trạng thái |
| GET | `/api/anime` | Không | 200: mảng phim |
| POST | `/api/votes` | `anime_id` | 201: phiếu đã tạo |
| GET | `/api/votes/results` | Không | 200: mảng kết quả |
| GET | `/api/products` | Không | 200: mảng sản phẩm |
| POST | `/api/orders` | `product_id`, `quantity` | 201: đơn hàng |
| GET | `/api/orders/latest` | Không | 200: `{ "order": ... }` hoặc `{ "order": null }` |

Các API GET danh sách trả về mảng JSON trực tiếp, không bọc trong `data`. Lỗi có dạng `{"message": "..."}`. Quy ước mã lỗi:

- 400: input sai hoặc thiếu trường.
- 404: ID không tồn tại.
- 500: lỗi server.
- 503: database tạm bận (nếu có xử lý riêng).

Mọi request POST gửi header `Content-Type: application/json`.

### 7.4. API lấy phim và bình chọn

**`GET /api/anime`**: truy vấn `SELECT * FROM anime ORDER BY id`, chuyển từng `sqlite3.Row` thành `dict` rồi trả JSON.

**`POST /api/votes`**: nhận body ví dụ `{"anime_id": 7}`. Ví dụ dùng ID 7 theo dữ liệu gốc. Trình tự xử lý:

1. Đọc JSON bằng `request.get_json(silent=True)`. Kiểm tra body là object.
2. Kiểm tra `anime_id` là số nguyên dương (`type(x) is int and x > 0`). Không chấp nhận chuỗi, số thực hay boolean.
3. Kiểm tra phim tồn tại. Nếu không, trả 404.
4. Ghi phiếu bằng câu lệnh có tham số, commit, rồi trả 201:

```sql
INSERT INTO votes (anime_id) VALUES (?);
```

Response ví dụ: `{"id": 1, "anime_id": 7}`. Server không nhận số phiếu tùy ý từ client.

**`GET /api/votes/results`**: dùng `LEFT JOIN` để phim chưa có phiếu vẫn xuất hiện:

```sql
SELECT a.id AS anime_id, a.title, COUNT(v.id) AS vote_count
FROM anime a
LEFT JOIN votes v ON a.id = v.anime_id
GROUP BY a.id, a.title
ORDER BY vote_count DESC, a.id ASC;
```

Response ví dụ (chỉ hai dòng minh họa):

```json
[
  {"anime_id": 4, "title": "Spirited Away", "vote_count": 2},
  {"anime_id": 7, "title": "My Neighbor Totoro", "vote_count": 1}
]
```

### 7.5. API cửa hàng dùng SQLite

**`GET /api/products`**: `SELECT * FROM products ORDER BY id`.

**`POST /api/orders`**: Android chỉ gửi ID sản phẩm và số lượng. Ví dụ dưới đây dùng ID 1 để minh họa. Hãy chọn ID có thật từ `GET /api/products`:

```json
{"product_id": 1, "quantity": 2}
```

Trình tự xử lý:

1. Đọc JSON bằng `request.get_json(silent=True)`. Kiểm tra là object.
2. Kiểm tra `type(product_id) is int` và `type(quantity) is int`. ID phải dương. Số lượng từ 1 đến 99. Không chấp nhận chuỗi, số thực hay boolean.
3. Truy vấn sản phẩm: `SELECT id, name, price_vnd FROM products WHERE id = ?`. Nếu không có, trả 404.
4. Lấy đơn giá từ database. Tuyệt đối không tin đơn giá hay tổng tiền do client gửi.
5. Ghi đơn trong transaction ngắn:

```sql
INSERT INTO orders (product_id, quantity, unit_price_vnd)
VALUES (?, ?, ?);
```

6. Lấy `cursor.lastrowid`, truy vấn lại đơn bằng JOIN để có tên sản phẩm, commit và trả HTTP 201. Nếu ghi lỗi, rollback và trả lỗi. Không báo đặt hàng thành công.

Response ví dụ (giả định sản phẩm 1 là nhãn dán Totoro giá 15.000đ):

```json
{
  "id": 1,
  "product_id": 1,
  "product_name": "Nhãn dán Totoro",
  "quantity": 2,
  "unit_price_vnd": 15000,
  "total_price_vnd": 30000,
  "created_at": "2026-01-01 10:00:00"
}
```

Thời gian `created_at` là UTC.

**`GET /api/orders/latest`**: lấy đơn gần nhất:

```sql
SELECT o.id, o.product_id, p.name AS product_name, o.quantity,
       o.unit_price_vnd, o.quantity * o.unit_price_vnd AS total_price_vnd,
       o.created_at
FROM orders o
JOIN products p ON p.id = o.product_id
ORDER BY o.id DESC LIMIT 1;
```

Trả `{"order": {...}}` nếu có đơn, hoặc `{"order": null}` nếu chưa có. Đây là **đơn chung của demo**. Không dùng API này công khai cho đơn hàng có thông tin cá nhân.

### 7.6. Nguyên tắc xử lý SQLite

- Mỗi request mở và đóng kết nối riêng. Không dùng chung một connection toàn cục giữa các thread.
- Dùng SQL tham số hóa (`?`), không nối trực tiếp input vào câu SQL.
- Transaction ghi phải ngắn. Có thể bật WAL khi khởi tạo để cải thiện đọc và ghi đồng thời, nhưng SQLite vẫn chỉ có một writer tại một thời điểm.
- Giữ file database trên ổ đĩa bền vững. Sao lưu bằng cơ chế backup của SQLite (ví dụ lệnh `.backup` hoặc `sqlite3.Connection.backup`). Không chỉ copy file `.db` khi đang ghi ở chế độ WAL.

## 8. Kiểm thử API trước khi code Android

Dùng Postman với base URL `http://127.0.0.1:5000`, hoặc PowerShell. Thử các GET trước, lấy ID thật, rồi thử POST phiếu và đơn. Kiểm tra status code và cấu trúc response đúng với mục 7.3.

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/anime
Invoke-RestMethod http://127.0.0.1:5000/api/products
Invoke-RestMethod http://127.0.0.1:5000/api/votes/results
Invoke-RestMethod http://127.0.0.1:5000/api/votes -Method Post -ContentType 'application/json' -Body '{"anime_id":7}'
Invoke-RestMethod http://127.0.0.1:5000/api/orders -Method Post -ContentType 'application/json' -Body '{"product_id":1,"quantity":2}'
```

Thay ID nếu dữ liệu gốc của bạn dùng ID khác. Kiểm thử thêm các trường hợp lỗi: body sai, số lượng 0 và 100, sản phẩm không tồn tại, thiếu trường. Kiểm tra dữ liệu bằng DB Browser for SQLite hoặc Python `sqlite3`. Android Database Inspector không xem được database trên server.

## 9. Kết nối Android với API bằng Retrofit

### 9.1. Cấu hình Gradle và quyền mạng

Thêm dependency cho Retrofit, converter Gson, `lifecycle-runtime-ktx` và Kotlin coroutines, với phiên bản tương thích với project. Nếu dự án dùng `libs.versions.toml`, khai báo trong đó và không khai báo trùng. Tài liệu không ghi số phiên bản cụ thể vì cần đối chiếu với file Gradle thật.

Trong `AndroidManifest.xml` của `main`, đặt bên ngoài `<application>`:

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

Khi dùng HTTP trên mạng nội bộ khi phát triển, tạo `app/src/debug/AndroidManifest.xml`:

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:usesCleartextTraffic="true" />
</manifest>
```

Không bật cleartext cho bản phát hành. Server online phải dùng HTTPS.

### 9.2. Địa chỉ server theo môi trường

Bảng dưới đây dành cho **ứng dụng Android**:

| Môi trường chạy app | Base URL |
| --- | --- |
| Android Emulator, server trên cùng máy | `http://10.0.2.2:5000/` |
| Điện thoại thật, cùng Wi-Fi với máy chạy server | `http://<IP-LAN-may-tinh>:5000/` |
| Bản phát hành (online) | `https://<ten-mien-server>/` |

Bảng dưới đây dành cho **Postman hoặc trình duyệt trên máy tính** chạy server: `http://127.0.0.1:5000/`.

Xem IPv4 của máy tính bằng lệnh `ipconfig`. Nếu cần, mở cổng 5000 trong Windows Firewall cho mạng riêng. Điện thoại thật không dùng được `localhost` hay `127.0.0.1` để gọi máy tính. Base URL của Retrofit phải kết thúc bằng `/`.

### 9.3. Cấu hình base URL bằng BuildConfig

Không hardcode địa chỉ trong `RetrofitClient`. Khai báo trong `app/build.gradle.kts`:

```kotlin
android {
    buildFeatures {
        buildConfig = true
    }
    buildTypes {
        debug {
            // Emulator: 10.0.2.2. Điện thoại thật: đổi thành IP LAN của máy tính.
            buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:5000/\"")
        }
        release {
            buildConfigField("String", "API_BASE_URL", "\"https://ten-mien-server.example/\"")
        }
    }
}
```

Khi chuyển từ Emulator sang điện thoại thật, chỉ cần sửa dòng của `debug` rồi build lại.

### 9.4. Tạo model Kotlin

Đặt các model vào thư mục `model/`. Tên trường giữ theo snake_case đúng hợp đồng JSON, để dễ đối chiếu khi học. Có thể đổi sang camelCase bằng `@SerializedName` sau.

```kotlin
data class Anime(
    val id: Int,
    val title: String,
    val year: Int,
    val director: String,
    val duration_minutes: Int,
    val source_url: String
)

data class VoteRequest(val anime_id: Int)
data class VoteResponse(val id: Long, val anime_id: Int)
data class VoteResult(val anime_id: Int, val title: String, val vote_count: Long)

data class Product(
    val id: Int,
    val anime_id: Int,
    val name: String,
    val category: String,
    val price_vnd: Long
)

data class OrderRequest(val product_id: Int, val quantity: Int)
data class Order(
    val id: Long,
    val product_id: Int,
    val product_name: String,
    val quantity: Int,
    val unit_price_vnd: Long,
    val total_price_vnd: Long,
    val created_at: String
)
data class LatestOrderResponse(val order: Order?)
```

### 9.5. Tạo `ApiService.kt`

```kotlin
package com.example.animevote.network

import com.example.animevote.model.*
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST

interface ApiService {
    @GET("api/anime")
    suspend fun getAnime(): Response<List<Anime>>

    @POST("api/votes")
    suspend fun vote(@Body request: VoteRequest): Response<VoteResponse>

    @GET("api/votes/results")
    suspend fun getResults(): Response<List<VoteResult>>

    @GET("api/products")
    suspend fun getProducts(): Response<List<Product>>

    @POST("api/orders")
    suspend fun createOrder(@Body request: OrderRequest): Response<Order>

    @GET("api/orders/latest")
    suspend fun getLatestOrder(): Response<LatestOrderResponse>
}
```

Dùng `Response<T>` thay vì trả thẳng `T` để đọc được mã HTTP (201, 404, 500) và thông báo lỗi từ server.

### 9.6. Tạo `RetrofitClient.kt`

```kotlin
package com.example.animevote.network

import com.example.animevote.BuildConfig
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

object RetrofitClient {
    val api: ApiService by lazy {
        Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }
}
```

Nếu `BuildConfig` báo lỗi không tìm thấy, hãy Build → Rebuild Project để Gradle sinh lại lớp này.

## 10. Tự code `MainActivity.kt`

### 10.1. Các hàm cần tự viết

| Hàm | Nhiệm vụ |
| --- | --- |
| `onCreate()` | `setContentView`, ánh xạ View, gắn sự kiện, gọi tải phim và kết quả |
| `loadAnime()` | GET danh sách phim, lưu tạm trong `animeList`, tạo ArrayAdapter cho Spinner |
| `loadResults()` | GET kết quả, hiển thị `tvResults` |
| `submitVote()` | Kiểm tra lựa chọn rồi POST phiếu |
| `setBusy(busy)` | Bật hoặc tắt nút và ProgressBar theo trạng thái |
| `showMenu()` | Hiện PopupMenu và mở cửa hàng |

Trong `loadAnime`, tạo danh sách nhãn gồm dòng “Chọn phim” và các phim dạng `"${film.title} (${film.year})"`. Không lấy ID theo vị trí Spinner. Phim được chọn là phần tử `animeList[position - 1]`.

```kotlin
val labels = listOf("Chọn phim") + animeList.map { "${it.title} (${it.year})" }
val adapter = ArrayAdapter(this, android.R.layout.simple_spinner_item, labels)
adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
spAnime.adapter = adapter
```

### 10.2. Gửi phiếu bình chọn

Gắn `btnVote.setOnClickListener { submitVote() }`. Quy trình của `submitVote`:

1. Kiểm tra `spAnime.selectedItemPosition > 0` và nằm trong phạm vi `animeList`. Nếu không, báo “Hãy chọn phim” và dừng.
2. Lấy `val animeId = animeList[position - 1].id`.
3. Gọi `setBusy(true)`: khóa nút, hiện ProgressBar.
4. Gọi API trong `lifecycleScope.launch`:

```kotlin
private fun submitVote() {
    val position = spAnime.selectedItemPosition
    val film = animeList.getOrNull(position - 1)
    if (film == null) {
        showError("Hãy chọn phim trước khi bình chọn")
        return
    }

    lifecycleScope.launch {
        setBusy(true)
        try {
            val res = RetrofitClient.api.vote(VoteRequest(film.id))
            if (res.code() == 201) {
                Toast.makeText(this@MainActivity, "Đã ghi nhận phiếu", Toast.LENGTH_SHORT).show()
                loadResults()
            } else {
                showError("Máy chủ từ chối phiếu (mã ${res.code()})")
            }
        } catch (e: CancellationException) {
            throw e // Để coroutine hủy đúng khi Activity bị đóng
        } catch (e: IOException) {
            showError("Không kết nối được máy chủ")
        } catch (e: Exception) {
            showError("Có lỗi khi gửi phiếu")
        } finally {
            setBusy(false)
        }
    }
}
```

Các quy tắc bắt buộc:

- **Thành công** chỉ là HTTP 201. Sau đó gọi `loadResults()` để đọc số phiếu từ server. Không tự cộng phiếu trên máy.
- **Lỗi mạng hoặc lỗi server** chỉ hiện thông báo. Không tự gửi lại POST, vì có thể phiếu đã được ghi trước đó (xem mục 11.3).
- **`CancellationException`** phải được ném lại. Nếu nuốt exception này, coroutine không hủy đúng.
- **`finally`** luôn gọi `setBusy(false)`. Hàm này chỉ bật lại nút `btnVote` khi danh sách phim đã tải thành công.

Hàm `setBusy` ví dụ:

```kotlin
private fun setBusy(busy: Boolean) {
    pbVote.visibility = if (busy) View.VISIBLE else View.GONE
    btnVote.isEnabled = !busy && animeList.isNotEmpty()
}
```

### 10.3. Hiển thị bảng xếp hạng

Dùng danh sách từ `GET /api/votes/results`. Server đã sắp xếp giảm dần theo số phiếu, và tăng dần theo ID khi hòa. Có thể hiển thị bằng:

```kotlin
tvResults.text = if (results.all { it.vote_count == 0L }) {
    "Chưa có lượt bình chọn"
} else {
    results.joinToString("\n") { "${it.title}: ${it.vote_count} phiếu" }
}
```

Nút `btnRefresh` tải lại kết quả. Có thể gọi `loadResults()` trong `onResume` để cập nhật khi quay lại màn hình. Không bắt buộc realtime hay WebSocket.

## 11. Tự code `ShopActivity.kt`

### 11.1. Các hàm cần viết

| Hàm | Nhiệm vụ |
| --- | --- |
| `onCreate()` | Ánh xạ View, gắn nút đặt hàng, tải sản phẩm và đơn gần nhất |
| `loadProducts()` | GET sản phẩm, tạo ArrayAdapter |
| `submitOrder()` | Kiểm tra input, POST đơn hàng |
| `loadLatestOrder()` | GET đơn gần nhất khi mở cửa hàng |
| `renderOrder(order)` | Hiển thị tên, số lượng, đơn giá, tổng tiền |
| `setBusy(busy)` | Bật hoặc tắt nút và ProgressBar |

Spinner hiển thị dạng `Nhãn dán Totoro · 15.000 đ`. Dùng `NumberFormat.getIntegerInstance(Locale("vi", "VN"))` để định dạng VND. Dữ liệu gửi lên API vẫn là số nguyên.

### 11.2. Đặt hàng

Lấy input:

```kotlin
val position = spProduct.selectedItemPosition
val product = productList.getOrNull(position - 1)
val quantity = etQuantity.text.toString().trim().toIntOrNull()
```

Kiểm tra theo thứ tự:

- Nếu `product == null`, báo “Hãy chọn sản phẩm”.
- Nếu `quantity == null || quantity !in 1..99`, báo “Số lượng phải từ 1 đến 99”.

Khi input hợp lệ, gửi bằng coroutine, theo cùng mẫu `try / catch / finally` như mục 10.2. Chỉ hiện thông báo thành công khi API trả HTTP 201 và body hợp lệ. Sau khi thành công, hiển thị đơn vừa tạo bằng `renderOrder` và không gọi lại API latest nếu không cần.

Hiển thị đơn từ server:

```kotlin
private fun renderOrder(order: Order) {
    val fmt = NumberFormat.getIntegerInstance(Locale("vi", "VN"))
    tvLatestOrder.text = "${order.product_name}\n" +
        "Số lượng: ${order.quantity}\n" +
        "Đơn giá: ${fmt.format(order.unit_price_vnd)} đ\n" +
        "Tổng tiền: ${fmt.format(order.total_price_vnd)} đ\n" +
        "Thời gian: ${TimeFormat.toVietnam(order.created_at)}"
}
```

Khi mở lại cửa hàng, gọi `GET /api/orders/latest`. Nếu `order == null`, hiện “Chưa có đơn hàng”. Không lưu đơn vào SharedPreferences, file hay SQLite trên Android. Không hiển thị đơn chung như thể đó là đơn riêng của người dùng.

### 11.3. Xử lý mất kết nối khi đặt hàng

Phân biệt hai loại lỗi:

- **Lỗi đọc dữ liệu** (tải sản phẩm, tải đơn gần nhất): hiện thông báo và nút “Tải lại”.
- **Lỗi khi tạo đơn**: nếu timeout xảy ra sau khi POST đã gửi đi, server có thể đã ghi đơn thành công. Khi đó hiện “Chưa xác nhận được kết quả, hãy tải lại dữ liệu”. Không tự động POST lần nữa.

Khi nâng cấp lên môi trường thật, nên thêm idempotency key cho phiếu và đơn. Nhờ đó server nhận diện được yêu cầu trùng khi client thử lại.

### 11.4. Hiển thị thời gian theo giờ Việt Nam

Server lưu và trả thời gian theo UTC, dạng `yyyy-MM-dd HH:mm:ss`. Android chuyển sang múi giờ Việt Nam khi hiển thị, để tránh lệch 7 tiếng:

```kotlin
package com.example.animevote.util

import java.time.LocalDateTime
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

object TimeFormat {
    private val input = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
    private val output = DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")

    fun toVietnam(serverUtc: String): String {
        val utc = LocalDateTime.parse(serverUtc, input).atOffset(ZoneOffset.UTC)
        return utc.atZoneSameInstant(ZoneId.of("Asia/Ho_Chi_Minh")).format(output)
    }
}
```

Lưu ý: `java.time` cần `minSdk` 26 trở lên, hoặc bật core library desugaring nếu hỗ trợ đời máy cũ hơn.

## 12. Kiểm thử toàn hệ thống

| ID | Tình huống | Kết quả mong đợi |
| --- | --- | --- |
| TC01 | Mở app với bộ dữ liệu gốc | Spinner có 8 phim và dòng nhắc |
| TC02 | Bấm bình chọn khi chưa chọn phim | Báo lỗi, không gửi POST |
| TC03 | Trên DB mới: bình chọn 2 phiếu Spirited Away, 1 phiếu Totoro | Server có 3 dòng trong `votes`, kết quả 2 và 1 |
| TC04 | Hai thiết bị cùng bình chọn, rồi tải lại | Cùng thấy tổng phiếu đúng |
| TC05 | Hai phim hòa phiếu | Cùng số phiếu, thứ tự theo ID ổn định |
| TC06 | Menu → Cửa hàng → Back | Điều hướng đúng |
| TC07 | Mở cửa hàng với bộ dữ liệu gốc | Có 4 sản phẩm và dòng nhắc |
| TC08 | Đặt 2 nhãn dán giá 15.000đ | Server lưu đơn, tổng 30.000đ |
| TC09 | Nhập để trống, nhập 0, 100, ký tự không phải số | Không tạo đơn |
| TC10 | POST với ID phim hoặc sản phẩm không tồn tại | HTTP 404, không thêm dữ liệu |
| TC11 | Client gửi giá giả trong body | Giá lưu vẫn theo database, hoặc request bị từ chối |
| TC12 | Đóng app, xóa dữ liệu app, mở lại | Đọc lại kết quả và đơn demo từ server |
| TC13 | Khởi động lại Flask | Dữ liệu SQLite vẫn còn |
| TC14 | Tắt server hoặc ngắt Wi-Fi | Báo lỗi, không báo thành công giả |
| TC15 | Bấm nút liên tục khi đang gửi | Nút bị khóa, không phát sinh request trùng từ cùng nút |
| TC16 | Database mới chưa có đơn | API latest trả `order: null` |
| TC17 | Xoay màn hình khi đang gửi phiếu hoặc đơn | Activity không crash, kết quả cuối cùng vẫn hiển thị đúng |
| TC18 | Server trả về nội dung không phải JSON (ví dụ trang lỗi HTML của proxy) | App báo lỗi, không crash |
| TC19 | Server trả thời gian `2026-01-01 10:00:00` UTC | Hiển thị là `01/01/2026 17:00` theo giờ Việt Nam |

Dùng database kiểm thử riêng để không làm bẩn dữ liệu demo. Kiểm tra SQL bằng `SELECT * FROM votes;` và `SELECT * FROM orders;`. Các ca trên là kế hoạch kiểm thử. Kết quả thực tế cần được ghi lại khi bạn chạy.

## 13. Triển khai server online

1. Hoàn thành kiểm thử local trước. Chọn VPS hoặc dịch vụ hosting hỗ trợ Python và **persistent disk hoặc volume**. Không đặt SQLite trên filesystem tạm của serverless nếu cần dữ liệu tồn tại sau khi deploy lại.
2. Cài Python, tạo virtualenv, cài `requirements.txt`. Đặt đường dẫn database trên ổ đĩa bền vững. `init_db()` chạy tự động và an toàn khi khởi động lại, nên không cần reset dữ liệu khi deploy.
3. Dùng WSGI server phù hợp: Gunicorn trên Linux hoặc Waitress trên Windows. Đặt reverse proxy và bật HTTPS. Không dùng server phát triển của Flask để phục vụ Internet.
4. Đổi `API_BASE_URL` của bản release sang HTTPS (mục 9.3). Kiểm tra trên điện thoại dùng mạng di động, không chỉ Wi-Fi nội bộ.
5. Thiết lập sao lưu định kỳ, log lỗi và phân quyền file database. Không phục vụ trực tiếp thư mục `instance/` qua web.
6. Trước khi công khai cho người dùng thật, bổ sung: xác thực, phân quyền đơn hàng, giới hạn tần suất request, chống spam bình chọn, chống đơn trùng và chính sách dữ liệu. Bản demo hiện tại chưa đủ cho cửa hàng thương mại.

SQLite phù hợp với bài tập, demo quy mô nhỏ và ít thao tác ghi đồng thời. Chưa cần chuyển sang MySQL. Nếu sau này có nhiều instance backend cùng ghi hoặc tải ghi lớn, cần đánh giá lại kiến trúc database.

## 14. Thứ tự tự học và tự code

- [ ] Bước 1: Xác nhận yêu cầu môn học với giảng viên (mục 0).
- [ ] Bước 2: Vẽ hai màn hình trên Figma.
- [ ] Bước 3: Tạo dự án Android, code layout XML, chạy thử.
- [ ] Bước 4: Hoàn thành `findViewById`, Spinner, Menu, Intent và kiểm tra input bằng dữ liệu tạm trong bộ nhớ.
- [ ] Bước 5: Tạo `Server`, môi trường Python, `schema.sql`, `database.py`.
- [ ] Bước 6: Chạy server, kiểm tra 8 phim và 4 sản phẩm trong database.
- [ ] Bước 7: Code API phim, phiếu và kết quả. Thử bằng Postman hoặc PowerShell.
- [ ] Bước 8: Code API sản phẩm, đặt hàng và đơn gần nhất. Thử bằng Postman hoặc PowerShell.
- [ ] Bước 9: Tạo model Kotlin, `BuildConfig`, `ApiService`, `RetrofitClient`. Kết nối GET trước, POST sau.
- [ ] Bước 10: Hoàn thiện hai Activity, xử lý trạng thái loading, lỗi và refresh.
- [ ] Bước 11: Chạy kiểm thử trên nhiều thiết bị, khởi động lại server, kiểm tra mất mạng.
- [ ] Bước 12: Deploy online, cấu hình HTTPS và persistent disk khi cần.

## 15. Đối chiếu với nội dung môn học

| Nội dung tài liệu gốc | Phiên bản server |
| --- | --- |
| Chương 1 và Bài 2 | Hai Activity, layout XML và View cơ bản. Giữ nguyên |
| Chương 3, Bài 3 và Bài 4 | Sự kiện nút, kiểm tra lựa chọn và số lượng. Giữ nguyên, bổ sung gọi API |
| Chương 5 và Bài 6 | Menu XML và Intent tường minh. Giữ nguyên |
| Chương 7 và Bài 8 | JSON được đọc ở server khi khởi tạo. Android nhận JSON qua API. Không còn đọc hay ghi `votes.json` cục bộ |
| Chương 9 và Bài 10 | SQLite tạo bảng, SELECT và INSERT trên Python server. Không dùng `SQLiteOpenHelper` trên Android |

**Lưu ý:** nếu giảng viên bắt buộc thực hành đọc và ghi file nội bộ của Android hoặc dùng `SQLiteOpenHelper`, kiến trúc này không đáp ứng nguyên văn hai yêu cầu đó. Cần xác nhận trước khi nộp bài (xem mục 0).

## 16. Tài liệu tham khảo

- [Android Views: Layout XML](https://developer.android.com/develop/ui/views/layout/declaring-layout)
- [Android Menus](https://developer.android.com/develop/ui/views/components/menus)
- [Android Intent](https://developer.android.com/reference/android/content/Intent)
- [Android Emulator networking](https://developer.android.com/studio/run/emulator-networking)
- [Retrofit](https://square.github.io/retrofit/)
- [Flask documentation](https://flask.palletsprojects.com/)
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html)

---

**Kiến trúc chốt:** Kotlin và XML → Retrofit REST API → Flask → SQLite trên server. Hai màn hình như bài thực hành ban đầu. Không lưu phiếu hay đơn hàng lâu dài trên điện thoại. Tài liệu là bản hướng dẫn thiết kế và tự code. Các đoạn mã cần được tích hợp theo package, phiên bản Gradle và dữ liệu thực tế của bạn.
