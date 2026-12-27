# Hướng thiết kế AnimeVote

Nền sáng, màu tím #7054E8, điểm nhấn hồng #FF719A và chữ Roboto hỗ trợ tiếng Việt. Banner dùng cảnh thành phố lúc hoàng hôn. Danh sách khám phá ưu tiên ảnh, còn bảng xếp hạng ưu tiên số phiếu và thanh tiến độ. Cửa hàng dùng ảnh minh họa theo loại sản phẩm, tên và giá lấy từ API.

## Minh họa

Tạo bằng công cụ ImageGen tích hợp, sau đó cắt và nén WebP bằng `tools/prepare_art.py`. Tất cả ảnh dùng trong ứng dụng nằm ở `Android/app/src/main/res/drawable-nodpi`.

- `editorial_rooftop.webp` — banner và đăng nhập.
- `editorial_cover_0.webp` đến `editorial_cover_5.webp` — minh họa khám phá và xem trước.
- `editorial_cover_btl_0.webp` — minh họa bìa nhân vật hư cấu tại đền phủ sắc tím và hồng, dùng cho anime ID 7.
- `editorial_cover_btl_1.webp` — minh họa bìa nhà thám hiểm hư cấu trên mái nhà nhìn ra thành phố ven biển lúc hoàng hôn, dùng cho anime ID 8.
- `merch_studio_0.webp` đến `merch_studio_3.webp` — minh họa sticker và móc khóa.

Các ảnh là minh họa hư cấu, chưa đại diện chính xác cho từng anime hay sản phẩm trong catalog.

### Prompt tạo banner

Create a polished original cinematic Japanese animation illustration for a premium anime community mobile app banner. Wide landscape composition, 3:2. A young adult anime fan in a dark indigo jacket seen from behind on a rooftop overlooking a richly detailed contemporary Japanese city at blue hour, distant mountains and warm pink sunset, wind gently moving hair, atmospheric layered clouds, sophisticated hand-painted animation background, subtle paper grain, lavender indigo and coral light, refined ink linework. Place the character and strongest visual interest on the right half; left half shows quieter dark indigo sky and distant city suitable for light text overlay. No text, no letters, no logos, no borders. Original fictional character, no recognizable franchise.

### Prompt tạo ảnh bìa

A clean production contact sheet of SIX original Japanese animation inspired illustrated cover artworks arranged in a precise 3-column 2-row grid, edge-to-edge panels with no gutters or borders, each panel the same size. Overall landscape 3:2. Each panel is a portrait composition, distinct original fictional characters and locations, high quality cinematic hand-painted anime art, sophisticated color grading and subtle texture. Top left young swordswoman in a misty teal mountain forest, top middle a red-haired courier against a coral sunset city, top right a quiet silver-haired student in a blue night observatory. Bottom left a dark-haired pilot in an amber retro futuristic hangar, bottom middle a cheerful girl by a pink flowering riverside, bottom right a mysterious traveler in a violet moonlit shrine. No letters, words, logos, watermarks or typography. Distinct clean compositions, editorial collectible poster art.

### Prompt tạo ảnh sản phẩm

Premium Japanese anime merchandise editorial product photography contact sheet, exactly four equal square panels in a 2 by 2 grid edge to edge, no gutters, no text or logos. Top left a neat fan of colorful original anime character die-cut vinyl stickers on a pale lavender studio surface. Top right an attractive clear acrylic anime character keychain with silver clasp on a warm pale peach studio surface. Bottom left a small set of original illustrated fantasy character stickers on a pale blue surface. Bottom right two translucent acrylic anime mascot keychains arranged on pale pink surface. Authentic physical materials, soft directional daylight, refined subtle shadows, polished ecommerce catalog photography, tightly framed objects centered with generous margin. All characters original and fictional.
