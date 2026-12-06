# Hướng dẫn Triển khai Hệ thống Tự động hóa Nội dung và Xuất bản Đa nền tảng (Automation)

Tài liệu này là bản hướng dẫn triển khai chuẩn định dạng Markdown (`DEPLOY.md`) dành cho kho mã nguồn `https://github.com/TranDaiPhu200/Automation.git`, được hiệu chuẩn theo trạng thái thực tế của các API, SDK và thư viện hệ thống tính đến tháng 12/2026.## 1. Tổng quan Kiến trúc và Thành phần Triển khai

Một hệ thống tự động hóa tin tức sang video ngắn và phân phối đa kênh hoàn chỉnh vận hành theo **bốn tầng tách biệt** nhằm hạn chế lỗi dây chuyền khi một dịch vụ bên thứ ba thay đổi giao diện hoặc giới hạn tần suất:
* **Tầng 1 (Thu thập dữ liệu):** Thu thập dữ liệu XML/RSS từ các nguồn báo chí Việt Nam như VnExpress, Tuổi Trẻ hoặc CafeF.
* **Tầng 2 (Sản xuất nội dung & Đa phương tiện):** Gọi các mô hình AI để tóm tắt hoặc viết kịch bản qua Google GenAI SDK, tạo hình ảnh minh họa qua Pollinations.ai, tổng hợp giọng đọc tiếng Việt bằng Microsoft Edge TTS (`edge-tts`), rồi ghép hình ảnh, phụ đề font tiếng Việt và âm thanh nền thành tệp MP4 bằng MoviePy v2 và FFmpeg.
* **Tầng 3 (Quản trị trạng thái):** Lưu vết lịch sử bài viết đã xử lý vào cơ sở dữ liệu SQLite cục bộ để tránh đăng trùng lặp.
* **Tầng 4 (Xuất bản đa kênh):** Đẩy thành phẩm lên TikTok (qua API chính thức hoặc tự động hóa trình duyệt), Facebook Page (qua Graph API) và Telegram (qua Bot API).

Lựa chọn môi trường vận hành ở tầng hạ tầng ảnh hưởng trực tiếp đến cách bạn quản trị trạng thái và bí mật xác thực:
* **Máy chủ Linux VPS hoặc máy cá nhân (macOS/Windows):** Bạn kiểm soát hoàn toàn thư mục tệp tin, cơ sở dữ liệu SQLite, tệp `cookies.txt` và tài nguyên dựng video, nhưng phải tự duy trì hoạt động liên tục và cập nhật hệ điều hành.
* **Đóng gói bằng Docker:** Toàn bộ FFmpeg, font tiếng Việt và nhân trình duyệt Playwright Chromium được cố định phiên bản đồng nhất giữa máy phát triển và máy chủ sản xuất.
* **GitHub Actions:** Cho phép chạy định kỳ không cần thuê máy chủ, nhưng đòi hỏi bật quyền ghi ngược tệp SQLite về kho mã nguồn và kiểm soát chặt cơ chế giải mã bí mật tạm thời.

---

## 2. Yêu cầu Hệ thống và Ma trận Phiên bản Tương thích (Cuối 2026)

Nhiều dự án tự động hóa Python xây dựng trong giai đoạn 2024–2025 gặp lỗi ngay khi cài mới bằng `pip install` vì các thư viện lõi đều đã phát hành phiên bản lớn mới trong năm 2025–2026. Bảng dưới đây tổng hợp phiên bản khuyến nghị cùng các ràng buộc kỹ thuật đã kiểm chứng đến cuối năm 2026 để bạn chuẩn bị đúng môi trường ngay từ đầu.

| Thành phần | Phiên bản khuyến nghị (Cuối 2026) | Yêu cầu nền tảng | Lưu ý tương thích và Breaking Changes bắt buộc |
| :--- | :--- | :--- | :--- |
| **Python Runtime** | `3.11` hoặc `3.12` (hỗ trợ đến `3.14`/`3.15`) | 64-bit (Linux / macOS / Windows) | Ghi chú phát hành `google-genai` v3.x xác nhận đã ngừng hỗ trợ Python 3.10 và bổ sung hỗ trợ đến Python 3.15; `edge-tts` v7.4 yêu cầu Python $\ge 3.9$ (kiểm thử CI đến 3.14). Chọn 3.11 hoặc 3.12 để đạt độ tương thích ổn định với các gói xử lý media. |
| **google-genai** | `>= 3.2.0` (mới nhất `3.7.0`) | Thay thế hoàn toàn gói cũ `google-generativeai` | Từ `3.0.0` (05/11/2026), API mặc định đổi sang `v1` (thay vì `v1beta`) và HTTP client mặc định đổi sang `httpx2`. |
| **moviepy** | `2.2.1` (hoặc cô lập nhánh `< 2.0` nếu mã nguồn cũ) | FFmpeg (tích hợp kèm `imageio-ffmpeg`), Pillow | Bản v2.x xóa `moviepy.editor`, đổi `set_*` thành `with_*`, đổi hiệu ứng sang `with_effects([...])`, bỏ ImageMagick/OpenCV/PyGame. Theo phân tích kỹ thuật trên Issoh, `moviepy 2.2.1` khóa `Pillow < 12.0` nên hạ Pillow về `11.3.0` (nằm trong diện ảnh hưởng của 39/40 khuyến cáo bảo mật Pillow ngày 17/10/2026 đã vá ở `13.0.0`). |
| **edge-tts** | `>= 7.4.1` (mới nhất `7.4.2`) | Kết nối mạng ổn định, không cần API key | Bản `7.3.0` (13/10/2026) thêm hỗ trợ token `Sec-MS-GEC v2`; bản `7.4.1` (29/11/2026) thêm `max_retries`/`retry_delay` và xóa `edge_tts.util`, `edge_tts.data_classes`; bản `7.4.2` (30/11/2026) sửa lỗi đóng connector tùy chỉnh. |
| **tiktok-uploader & Playwright** | `tiktok-uploader 1.2.0` (11/02/2026) / `playwright` khớp image | Debian/Ubuntu (`glibc`), không hỗ trợ Alpine | Nhánh hiện hành cài Playwright (`playwright install`) trong khi các bản cũ dùng Selenium. |
| **FFmpeg & Font tiếng Việt** | FFmpeg hệ thống + `fonts-dejavu-core` + `fonts-noto-core` | Bắt buộc trên Linux/Docker | Thiếu font phủ khối Unicode Latin Extended Additional (`U+1E00–U+1EFF`) sẽ làm vỡ dấu tiếng Việt khi Pillow/MoviePy dựng phụ đề. |
| **Tài nguyên tính toán (Playwright)** | Cấu hình tham chiếu: 2 vCPU, 2 GB RAM, `shm_size: 2gb` | Dung lượng trống cho cache trình duyệt và MP4 tạm | Theo hướng dẫn triển khai Docker của Thomas Bourimech, Chromium cần tối thiểu 512 MB cho trang đơn giản, 1–2 GB RAM cho tự động hóa chuyên sâu và 4 GB+ nếu mở nhiều tab song song. |

> **Lưu ý bảo mật vận hành:** Ràng buộc phiên bản giữa `moviepy 2.2.1` và `Pillow 11.3.0` là điểm đáng chú ý. Khi chạy `pip install moviepy`, trình cài đặt sẽ tự động gỡ bỏ `Pillow 13.0.0` (nếu có sẵn) để hạ về `11.3.0`. Do đó, nếu hệ thống tải hình ảnh từ nguồn web bên ngoài (như ảnh đại diện bài báo RSS) để đưa vào Pillow xử lý, bạn nên chạy toàn bộ tiến trình dựng video trong container Docker dưới người dùng không có quyền root (`non-root`) nhằm cô lập rủi ro cho đến khi MoviePy phát hành bản hỗ trợ Pillow 13+.

---

## 3. Cài đặt Môi trường Cục bộ (Local Setup)

Quy trình cài đặt cục bộ nên được thực hiện trong một môi trường ảo Python độc lập nhằm tránh xung đột giữa các thư viện media và các dự án khác trên cùng máy tính.

### Bước 1: Tải mã nguồn và kiểm tra cấu trúc nội bộ

Sao chép kho mã nguồn về máy và kiểm tra danh sách tệp thực tế (đặc biệt là tên tệp phụ thuộc `requirements.txt` hoặc `pyproject.toml`, tệp biến môi trường mẫu và tệp khởi chạy chính `<ENTRY_SCRIPT>.py`) để đối chiếu với các lệnh ở những bước sau:

```bash
git clone https://github.com/TranDaiPhu200/Automation.git
cd Automation
ls -la
```

### Bước 2: Cài đặt phụ thuộc hệ điều hành (FFmpeg và Font tiếng Việt)

Trên **Ubuntu / Debian**, cài đặt Python 3.12, FFmpeg cùng hai gói font Unicode đầy đủ thanh điệu tiếng Việt (`DejaVuSans.ttf` phủ toàn bộ khối Latin Extended Additional `U+1E00–U+1EFF`):

```bash
sudo apt-get update && sudo apt-get install -y --no-install-recommends \
  python3.12 python3.12-venv git ffmpeg \
  fonts-dejavu-core fonts-noto-core fonts-noto-color-emoji

# Xác nhận font tiếng Việt và đường dẫn thực tế để khai báo vào .env
fc-list :lang=vi | head -n 10
ls -l /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf /usr/share/fonts/truetype/DejaVuSans.ttf 2>/dev/null
```

Trên **macOS** (qua Homebrew):

```bash
brew install python@3.12 ffmpeg
```

Trên **Windows** (qua `winget` trên PowerShell):

```powershell
winget install Python.Python.3.12 Gyan.FFmpeg
```

### Bước 3: Khởi tạo môi trường ảo và cài đặt gói Python

Khởi tạo `.venv`, cập nhật `pip`, sau đó cài đặt gói phụ thuộc theo tệp sẵn có trong kho (hoặc `uv sync` nếu kho sử dụng `pyproject.toml` và `uv.lock`):

```bash
# Linux / macOS
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

```powershell
# Windows (PowerShell)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Kiểm tra nhanh phiên bản thực tế của các gói nhạy cảm với thay đổi năm 2026 ngay sau khi cài:

```bash
pip show google-genai moviepy Pillow edge-tts tiktok-uploader playwright
```

### Bước 4: Cài đặt trình duyệt Chromium cho Playwright (khi dùng luồng tự động hóa trình duyệt)

Nếu kho sử dụng `tiktok-uploader` hoặc bất kỳ tác vụ tự động hóa trình duyệt nào trên Playwright, cài riêng nhân Chromium cùng thư viện hệ thống cần thiết:

```bash
playwright install chromium

# Chỉ chạy thêm lệnh dưới trên Linux/Ubuntu để cài thư viện hệ thống cho Chromium:
playwright install-deps chromium
```

### Bước 5: Kiểm thử nhanh công cụ giọng đọc và FFmpeg

Trước khi điền khóa API, chạy kiểm tra cục bộ để chắc chắn `edge-tts` kết nối được tới máy chủ Microsoft Edge và FFmpeg vận hành bình thường:

```bash
# Liệt kê các giọng đọc tiếng Việt khả dụng
edge-tts --list-voices | grep -i "vi-VN"

# Thử xuất tệp MP3 ngắn (thay <VI_VOICE_NAME> bằng mã giọng từ lệnh trên)
edge-tts --voice <VI_VOICE_NAME> --text "Kiểm tra hệ thống tự động hóa tiếng Việt." --write-media test_tts.mp3

# Xác nhận FFmpeg sẵn sàng
ffmpeg -version | head -n 2
```

---

## 4. Cấu hình Biến Môi trường (`.env`) và Kết nối Dịch vụ Bên thứ ba

Không bao giờ ghi cứng khóa API, Page token hoặc cookie vào mã nguồn hay bất kỳ tệp nào bị Git theo dõi. Tạo tệp `.env` (không dùng dấu ngoặc kép thừa hay khoảng trắng cuối dòng vì một số bộ nạp `.env` giữ nguyên dấu ngoặc làm hỏng khóa xác thực), đồng thời kiểm tra để đảm bảo `.env`, `cookies.txt`, `*.session` và các tệp nhật ký nhạy cảm đã nằm trong `.gitignore`.

```env
# ==============================================================================
# TỆP CẤU HÌNH MẪU (.env) — ĐỐI CHIẾU TÊN BIẾN VỚI MÃ NGUỒN SAU KHI GIT CLONE
# Không bọc giá trị bằng dấu ngoặc kép thừa hoặc thêm khoảng trắng cuối dòng
# ==============================================================================

# --- 1. GOOGLE GEMINI (google-genai SDK v3.x) ---
# Chỉ nên đặt MỘT trong hai biến GEMINI_API_KEY hoặc GOOGLE_API_KEY
# (nếu đặt cả hai, GOOGLE_API_KEY sẽ luôn được ưu tiên đọc trước).
GEMINI_API_KEY=AQ.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# Mở dòng dưới nếu mã nguồn dùng bí danh *-latest, model -preview, Live API hoặc caching:
# GOOGLE_GENAI_API_VERSION=v1beta
GEMINI_MODEL=gemini-3.8-flash

# --- 2. POLLINATIONS.AI (Bắt buộc Secret Key sk_ tại gen.pollinations.ai) ---
POLLINATIONS_BASE_URL=https://gen.pollinations.ai
POLLINATIONS_API_KEY=sk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# --- 3. EDGE TTS, FONT & CƠ SỞ DỮ LIỆU TRẠNG THÁI ---
EDGE_TTS_VOICE=<VI_VOICE_NAME>
FONT_PATH=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
STATE_DB_PATH=./<STATE_DB>.db

# --- 4. TIKTOK — PHƯƠNG ÁN A: OFFICIAL CONTENT POSTING API v2 ---
TIKTOK_CLIENT_KEY=your_tiktok_client_key
TIKTOK_CLIENT_SECRET=your_tiktok_client_secret
TIKTOK_ACCESS_TOKEN=your_current_access_token
TIKTOK_REFRESH_TOKEN=your_current_refresh_token
# Bắt buộc SELF_ONLY nếu ứng dụng chưa vượt qua TikTok Direct Post Audit:
TIKTOK_PRIVACY_LEVEL=SELF_ONLY

# --- 4. TIKTOK — PHƯƠNG ÁN B: COOKIE UPLOADER (LƯU NGOÀI THƯ MỤC GIT) ---
TIKTOK_COOKIES_PATH=/secure/path/outside-repo/cookies.txt

# --- 5. FACEBOOK PAGE (Graph API v27.0) ---
FB_GRAPH_API_VERSION=v27.0
FB_PAGE_ID=123456789012345
FB_PAGE_ACCESS_TOKEN=EAAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# --- 6. TELEGRAM BOT API ---
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=-1001234567890
```

### 4.1. Google Gemini (`google-genai` SDK v3.x và Khóa `AQ.`)

Từ phiên bản `google-genai 3.0.0` phát hành ngày 05/11/2026, SDK Python chính thức của Google có hai thay đổi nền tảng ảnh hưởng trực tiếp tới mã nguồn cũ viết cho nhánh 1.x/2.x:
1. **API mặc định đổi sang `v1`:** Phiên bản API mặc định của Gemini Developer API đã chuyển từ `v1beta` sang `v1`, trong khi máy khách Gemini Enterprise (trước đây là Vertex AI) vẫn mặc định ở `v1beta1`. Do đó, mọi đoạn mã gọi các bí danh `gemini-flash-latest`, `gemini-flash-lite-latest`, `gemini-pro-latest`, một số mô hình `-preview`, Live API, cấu hình xuất/phiên âm âm thanh (Speech/Transcription Config) hoặc Explicit Context Caching sẽ gặp lỗi `404` trên `v1`. Để giữ tương thích mà không phải sửa nhiều mã nguồn, bạn chỉ cần đặt `GOOGLE_GENAI_API_VERSION=v1beta` (hoặc `=beta`), hoặc truyền `http_options=types.HttpOptions(api_version='v1beta')` khi khởi tạo `genai.Client(...)` — thiết lập trong mã nguồn luôn ghi đè biến môi trường.
2. **HTTP client mặc định đổi sang `httpx2`:** Thư viện HTTP mặc định đã chuyển từ `httpx` sang `httpx2` (xác thực chứng chỉ SSL theo kho tin cậy của hệ điều hành thay vì `certifi` khi không đặt `SSL_CERT_FILE`/`SSL_CERT_DIR`). Nếu mã nguồn có bắt các ngoại lệ riêng của `httpx` (`TimeoutException`, `ConnectError`, `HTTPError`) hoặc truyền đối tượng `client_args` của `httpx`, hãy cài bổ sung `pip install "google-genai[httpx]"` và đặt `GOOGLE_GENAI_HTTP_CLIENT=httpx`. Với mã nguồn phát triển mới, Google khuyến nghị chuyển từ `client.models.generate_content(...)` sang **Interactions API** (`client.interactions.create(...)`) và chấm dứt sử dụng gói cũ `google-generativeai`.

Về xác thực API key, theo hướng dẫn khắc phục lỗi từ DataStudios cùng các báo cáo trên diễn đàn nhà phát triển Google AI, kể từ ngày 28/05/2026 Google AI Studio mặc định cấp khóa ủy quyền dạng `AQ.` dài 53 ký tự gắn trực tiếp với service account, còn các khóa chuẩn `AIza` không đặt giới hạn API ở trạng thái không hoạt động đã bị chặn từ ngày 07/05/2026. Nếu gặp lỗi `401 UNAUTHENTICATED / ACCESS_TOKEN_TYPE_UNSUPPORTED` với khóa mới, nguyên nhân thường rơi vào bốn lỗi cấu hình chính:
* **Tồn dư biến môi trường cũ:** Khi cả `GOOGLE_API_KEY` và `GEMINI_API_KEY` cùng tồn tại trong shell (hoặc trong System/User Environment Variables trên Windows), `GOOGLE_API_KEY` luôn có quyền ưu tiên cao hơn và ghi đè lên khóa mới trong `.env`.
* **Sai loại header:** Các endpoint gốc tại `generativelanguage.googleapis.com` bắt buộc truyền `x-goog-api-key`, trong khi `Authorization: Bearer` chỉ được chấp nhận tại lớp tương thích OpenAI (`https://generativelanguage.googleapis.com/v1beta/openai/`).
* **Đổi tên khóa trong AI Studio:** Cộng đồng nhà phát triển ghi nhận việc đổi tên khóa sau khi tạo trong AI Studio có thể khiến khóa bị vô hiệu hóa (cách xử lý là xóa khóa lỗi, tạo khóa mới và giữ nguyên tên mặc định).
* **Model đã ngừng hoạt động:** Cần thay thế các model cũ như `gemini-2.0-flash` bằng các model hiện hành như `gemini-3.8-flash` hoặc `gemini-3.5-flash-lite`.

Kiểm thử khóa Gemini trong một phiên shell sạch (loại bỏ hoàn toàn biến môi trường tồn dư) trước khi chạy Python:

```bash
# Linux / macOS: kiểm tra liệt kê model trên môi trường sạch
env -u GOOGLE_API_KEY -u GEMINI_API_KEY \
  curl -sS "https://generativelanguage.googleapis.com/v1beta/models" \
  -H "x-goog-api-key: YOUR_NEW_KEY" | head -c 400

# Kiểm thử gọi Interactions API thực tế với gemini-3.8-flash
curl -sS -X POST "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-3.8-flash","input":"Trả lời ngắn gọn: OK"}'
```

### 4.2. Pollinations.ai và Microsoft Edge TTS

Nếu quy trình tự động của bạn tạo ảnh minh họa phân cảnh bằng Pollinations.ai, cần cập nhật lại đường dẫn gọi API trong mã nguồn trước khi triển khai. Theo tài liệu gói `PollinationAI-SDK` trên PyPI và bản tổng hợp trạng thái API cập nhật ngày 29/11/2026 từ FreeLLMAPIHub, Pollinations.ai đã ngừng hoàn toàn chế độ tạo nội dung ẩn danh không cần API key (các tầng cũ như Anonymous 1 req/15 giây và Seed 1 req/5 giây đã bị gỡ bỏ khỏi tài liệu hiện hành). Toàn bộ yêu cầu tạo ảnh, văn bản, âm thanh, video và 3D đã hợp nhất về tên miền `gen.pollinations.ai` với base URL chuẩn OpenAI là `https://gen.pollinations.ai/v1`. Bạn bắt buộc phải tạo Secret Key (`sk_...`) tại `enter.pollinations.ai` và gửi trong header `Authorization: Bearer $POLLINATIONS_API_KEY`. Kể từ ngày 01/11/2026, khóa công khai (`pk_...`) chỉ dùng để định danh ứng dụng và mọi yêu cầu sinh nội dung dùng khóa `pk_` đều sẽ trả lỗi HTTP 401; chỉ duy nhất endpoint liệt kê mô hình (`GET https://gen.pollinations.ai/v1/models`) hoạt động không cần khóa.

Đối với thành phần tổng hợp giọng đọc tiếng Việt bằng `edge-tts`, thư viện này khai thác dịch vụ đọc văn bản trực tuyến của Microsoft Edge mà không yêu cầu API key hay cài đặt trình duyệt Edge. Bạn nên nâng cấp lên phiên bản `>= 7.4.1` (mới nhất là `7.4.2` phát hành ngày 30/11/2026) vì từ bản `7.3.0` (13/10/2026) thư viện đã hỗ trợ token `Sec-MS-GEC v2`, còn bản `7.4.1` bổ sung hai tham số tự phục hồi cho `Communicate` là `max_retries` (mặc định 2) và `retry_delay` (mặc định 1.0 giây, nhân đôi sau mỗi lần thử lại) mà không gây lặp đoạn âm thanh đầu ra. Đồng thời, bản `7.4.1` đã gỡ bỏ hai module cũ `edge_tts.util` và `edge_tts.data_classes` (chuyển sang `text`, `protocol`, `network`, `config`, `cli`), bổ sung thuộc tính `close_code` và `received` trong ngoại lệ `NoAudioReceived` để khoanh vùng lỗi nhanh, và từ chối các tham số `--rate`/`--volume`/`--pitch` có ký tự xuống dòng `\n` ở cuối. Dịch vụ cũng không chấp nhận SSML tùy chỉnh vì chỉ hỗ trợ cấu trúc SSML nội bộ của Microsoft Edge.

### 4.3. MoviePy v2.x, Nguồn RSS Việt Nam và Xử lý Font Tiếng Việt

MoviePy v2.0 (ra mắt tháng 11/2024, phiên bản ổn định `2.2.1` ra mắt tháng 05/2025) là bản cập nhật phá vỡ tương thích ngược hoàn toàn với v1.x nhằm tinh gọn bộ phụ thuộc quanh Pillow và loại bỏ ImageMagick, PyGame, OpenCV cùng SciPy. Nếu mã nguồn trong kho viết cho v1 nhưng cài mới `pip install moviepy`, hệ thống sẽ báo `ModuleNotFoundError: No module named 'moviepy.editor'` hoặc `AttributeError`. Bạn có thể chọn cô lập nhánh v1 cũ (`moviepy<2.0`, lưu ý nhánh v1 đã ngừng bảo trì) trong một môi trường ảo riêng, hoặc chuyển đổi nhanh mã nguồn sang MoviePy v2 theo bảng đối chiếu chính thức dưới đây:

| Thành phần trong mã nguồn | Cú pháp MoviePy v1.x (Lỗi trên v2) | Cú pháp MoviePy v2.x (`2.2.1`) |
| :--- | :--- | :--- |
| **Nhập module chính** | `from moviepy.editor import *` | `from moviepy import *` (hoặc `VideoFileClip`, `AudioFileClip`, `vfx`, `afx`) |
| **Cắt đoạn & đổi kích thước** | `clip.subclip(0, 5).resize((1080, 1920))` | `clip.subclipped(0, 5).resized((1080, 1920))` |
| **Cắt khung & xoay** | `clip.crop(...)`, `clip.rotate(...)` | `clip.cropped(...)`, `clip.rotated(...)` |
| **Gán thời lượng / âm thanh / vị trí** | `set_duration()`, `set_audio()`, `set_position()` | `with_duration()`, `with_audio()`, `with_position()` (trả về bản sao mới) |
| **Hiệu ứng lặp & âm lượng âm thanh** | `audio.fx(afx.audio_loop, ...).volumex(0.2)` | `audio.with_effects([afx.AudioLoop(duration=...), afx.MultiplyVolume(0.2)])` |
| **Chèn chữ / Phụ đề** | `TextClip("Tiêu đề", font="Arial", ...)` | `TextClip(font="/usr/share/fonts/.../DejaVuSans.ttf", text="Tiêu đề", ...)` (bắt buộc đường dẫn tệp font khi khởi tạo) |

Về nguồn tin đầu vào cho pipeline tiếng Việt, danh mục kênh RSS chính thức thường dùng gồm:
* **VnExpress:** `https://vnexpress.net/rss` (bản tiếng Anh `https://e.vnexpress.net/rss` — theo danh bạ Feeder.co, riêng chuyên mục Số hóa cập nhật khoảng 14 bài/ngày).
* **Tuổi Trẻ Online:** `https://tuoitre.vn/rss.htm` (cung cấp miễn phí cho cá nhân và tổ chức phi lợi nhuận với yêu cầu ghi rõ thông tin nguồn).
* **CafeF:** `https://cafef.vn/` (mảng kinh tế, tài chính, chứng khoán).
* **Nguồn mở rộng:** VietNamNet (`http://vietnamnet.vn/vn/rss/`), Người Lao Động (`https://nld.com.vn/rss.htm`), Dân Trí (`http://dantri.com.vn/rss.htm`).

Khi chạy trên máy chủ đặt ngoài Việt Nam (chẳng hạn GitHub Actions runner), bạn nên kiểm tra khả năng đọc RSS trực tiếp bằng `curl -I <RSS_URL>` ngay trên máy chủ để loại trừ sự cố DNS hoặc tường lửa theo vùng IP.

### 4.4. Thiết lập Xuất bản TikTok (So sánh API Chính thức v2 và Cookie Uploader)

Tự động xuất bản lên TikTok hiện chia thành hai hướng kiến trúc với sự đánh đổi rất rõ giữa độ tuân thủ chính sách và tốc độ đưa vào vận hành công khai. Bạn cần xác định kho mã nguồn đang cài đặt hướng nào — hoặc lựa chọn phương án phù hợp nhất — dựa trên bảng đối chiếu sau:

| Tiêu chí triển khai | Phương án A1: TikTok API v2 (Direct Post) | Phương án A2: TikTok API v2 (Inbox Draft) | Phương án B: `tiktok-uploader` (Cookie + Trình duyệt) |
| :--- | :--- | :--- | :--- |
| **Endpoint / Công cụ** | `POST /v2/post/publish/video/init/` | `POST /v2/post/publish/inbox/video/init/` | Thư viện `tiktok-uploader` (`1.2.0`) + Playwright/Selenium |
| **Cơ chế xác thực** | OAuth 2.0 scope `video.publish` | OAuth 2.0 scope `video.upload` | Tệp `cookies.txt` xuất từ trình duyệt (`sessionid`) |
| **Trạng thái hiển thị ban đầu** | Khóa cứng `SELF_ONLY` và chỉ đăng được vào tài khoản Private cho đến khi qua TikTok Direct Post Audit | Đẩy bản nháp vào Hộp thư (Inbox) trên ứng dụng TikTok để chủ kênh bấm đăng thủ công | Đăng công khai ngay theo giao diện web, không cần quy trình Audit |
| **Giới hạn dung lượng & tần suất** | Tối đa 4 GB, 10 phút, chunk 5–64 MB (cuối $\le 128$ MB); 6 req/phút/token; ước tính ~15 bài/24h (APIWings) dù tài liệu chính thức không công bố số trần ngày cố định; tối đa 5 user/24h trước Audit | Tối đa 5 bản nháp chờ xử lý trong 24 giờ mỗi tài khoản | Không có hạn mức công bố chính thức; dễ vỡ bộ chọn khi TikTok đổi giao diện hoặc bị hạn chế/khóa tài khoản khi chạy mật độ cao |
| **Rủi ro bảo mật & điều khoản** | Thấp — ủy quyền OAuth chính thức, kiểm soát scope minh bạch | Thấp — tối ưu cho quy trình bán tự động ít bài mỗi ngày | Rất cao — tệp `cookies.txt` là phiên đăng nhập sống vượt qua 2FA; nguy cơ vi phạm ToS nếu đẩy lên máy chủ ngoài |

#### Lưu ý vận hành cho Phương án A (TikTok Content Posting API v2)
Nếu ứng dụng của bạn chưa hoàn tất Direct Post Audit trên TikTok Developer Portal, việc gửi bài lên một tài khoản đang để chế độ Công khai (Public) sẽ trả về lỗi `unaudited_client_can_only_post_to_private_accounts`. Trong giai đoạn kiểm thử trước Audit, bạn bắt buộc phải chuyển tài khoản sandbox/thử nghiệm sang chế độ Riêng tư (Private) ngay trong ứng dụng TikTok và truyền `privacy_level: "SELF_ONLY"`, đồng thời không được gắn nhãn nội dung thương hiệu (Branded Content) vì loại nội dung này bị cấm đăng ở chế độ `SELF_ONLY`. Đừng chẩn đoán nhầm việc video không có lượt xem là "shadowban" trước khi xác minh trạng thái Audit. Sau khi vượt qua Audit, hệ thống bắt buộc phải truy vấn `POST /v2/post/publish/creator_info/query/` trước mỗi lượt đăng để lấy các tùy chọn riêng tư hợp lệ cho tài khoản đó (như `PUBLIC_TO_EVERYONE`, `MUTUAL_FOLLOW_FRIENDS`, `SELF_ONLY` với tài khoản công khai; `FOLLOWER_OF_CREATOR`, `MUTUAL_FOLLOW_FRIENDS`, `SELF_ONLY` với tài khoản riêng tư), vì gửi giá trị ngoài danh sách trả về sẽ phát sinh lỗi `privacy_level_option_mismatch`.

Về vòng đời OAuth2 Token, các nguồn tài liệu hiện tồn tại một sai lệch quan trọng mà mã nguồn cần phòng thủ chủ động: tài liệu OAuth chính thức tại `developers.tiktok.com` và nhiều tài liệu tổng hợp ghi nhận `access_token` có thời hạn `expires_in: 86400` (24 giờ) và `refresh_token` có `refresh_expires_in: 31536000` (365 ngày), trong khi hướng dẫn chuyên sâu của bên thứ ba (APIWings) ghi nhận thời hạn ngắn hơn là 2 giờ cho access token và 180 ngày cho refresh token. Vì vậy, hệ thống tuyệt đối không viết cứng thời gian sống của token: hãy tính mốc hết hạn trực tiếp từ trường `expires_in` và `refresh_expires_in` do `https://open.tiktokapis.com/v2/oauth/token/` trả về, chủ động làm mới token trước khi chạy lịch đăng, và lưu đè `refresh_token` mới vào kho lưu trữ ngay lập tức vì cơ chế Refresh Token Rotation của TikTok vô hiệu hóa token cũ ngay khi token mới được cấp.

#### Lưu ý vận hành cho Phương án B (`tiktok-uploader` dùng Cookie)
Nếu kho mã nguồn dùng thư viện `tiktok-uploader` (phiên bản `1.2.0` phát hành ngày 11/02/2026), quy trình thiết lập gồm ba thao tác: đăng nhập tài khoản TikTok trên trình duyệt cục bộ, xuất tệp `cookies.txt` bằng tiện ích mở rộng **Get cookies.txt LOCALLY**, và đặt tệp này ở thư mục nằm ngoài kho Git (phân quyền `chmod 600` trên Linux/macOS) rồi khai báo đường dẫn vào `.env`. Trong lần chạy thử đầu tiên hoặc khi nghi ngờ TikTok cập nhật giao diện web làm gãy bộ chọn, hãy đặt `headless=False` để theo dõi trực tiếp cửa sổ trình duyệt. Ngay khi dừng công cụ hoặc nghi ngờ lộ tệp cookie, nút ngắt khẩn cấp là đăng xuất khỏi chính phiên trình duyệt gốc đã dùng để xuất cookie nhằm hủy hiệu lực `sessionid` ngay lập tức.

### 4.5. Thiết lập Xuất bản Facebook Page (Graph API `v27.0`)

Theo tài liệu hướng dẫn kỹ thuật cập nhật tháng 11/2026 từ Tesselith, phiên bản Facebook Graph API mới nhất là `v27.0` (phát hành ngày 04/11/2026; một số bài hướng dẫn cũ hơn trong năm 2026 vẫn tham chiếu `v26.0`, do đó bạn nên kiểm tra lại phiên bản mặc định trên bảng điều khiển Meta for Developers). Meta hỗ trợ mỗi phiên bản khoảng hai năm: `v21.0` dự kiến bị gỡ bỏ vào ngày 21/01/2027 và `v22.0` vào ngày 20/05/2027. Nếu mã nguồn trong kho còn gọi `v20.0`, `v21.0` hoặc gọi đường dẫn không ghi phiên bản (vốn tự trỏ theo cấu hình mặc định của app), hãy đồng bộ toàn bộ lên `v27.0` ngay khi triển khai.

Để đăng video tự động mà không phải gia hạn thủ công hằng giờ, bạn không thể dùng User Access Token mà phải tạo **Page Access Token không hết hạn** (chỉ bị hủy khi người tạo đổi mật khẩu Facebook, gỡ ứng dụng hoặc mất quyền quản trị Trang). Quy trình thực hiện trên máy chủ gồm ba bước liên tiếp:
1. Thực hiện Facebook Login để lấy Short-Lived User Token (~1 giờ) với đủ **6 quyền API bắt buộc**: `pages_manage_posts`, `pages_show_list` (phụ thuộc bắt buộc của `/me/accounts`; bỏ sót sẽ làm hỏng luồng cấp quyền cho người dùng không phải admin sau App Review), `pages_read_engagement`, `pages_manage_engagement`, `pages_read_user_engagement` và `publish_video`. Đồng thời đảm bảo tài khoản người cấp quyền nắm đủ ba tác vụ cấp Trang là `CREATE_CONTENT`, `MANAGE` và `MODERATE` (tài khoản chỉ ở vai trò Analyst vẫn cấp quyền được nhưng sẽ thất bại khi gọi API đăng bài).
2. Trao đổi Short-Lived User Token lấy Long-Lived User Token (~60 ngày) thông qua endpoint `oauth/access_token` trên máy chủ.
3. Gọi `GET /me` kèm trường `accounts` bằng Long-Lived User Token để trích xuất `id` và `access_token` không hết hạn cho đúng Trang mục tiêu, đồng thời lưu kèm Meta user ID để phục vụ callback hủy ủy quyền hoặc xóa dữ liệu.

```bash
# Bước 2: Đổi Short-Lived User Token sang Long-Lived User Token (~60 ngày)
curl -sS "https://graph.facebook.com/v27.0/oauth/access_token?grant_type=fb_exchange_token&client_id=$FB_APP_ID&client_secret=$FB_APP_SECRET&fb_exchange_token=$SHORT_USER_TOKEN"

# Bước 3: Lấy Page Access Token không hết hạn từ danh sách Trang quản trị
curl -sS "https://graph.facebook.com/v27.0/me?fields=id,accounts.limit(100){id,name,access_token}&access_token=$LONG_USER_TOKEN"
```

Khi tải video lên Trang, tài liệu Video API chính thức của Meta hướng dẫn sử dụng tên miền `graph.facebook.com` với endpoint `POST https://graph.facebook.com/v27.0/{page-id}/videos`, truyền `file_url` (URL công khai để Meta tải về) và `description`; đối với tệp lớn cần áp dụng luồng Resumable Upload của Video API. Cần lưu ý ba ràng buộc kỹ thuật: mỗi yêu cầu chỉ nhận duy nhất một video, không hỗ trợ trộn ảnh và video trong cùng một bài đăng, và video dọc ngắn Facebook Reels phải đi qua endpoint và quy trình Reels riêng biệt. Để ứng dụng hoạt động ở chế độ Live với người dùng ngoài nhóm quản trị thử nghiệm, tài khoản cần hoàn tất App Review và Business Verification.

### 4.6. Thiết lập Telegram Bot API và Tối ưu Nén Video FFmpeg

Telegram Bot API thường đảm nhận vai trò gửi video thành phẩm vào kênh (Channel) hoặc báo cáo trạng thái chạy về nhóm quản trị. Tuy nhiên, lỗi rất phổ biến khi đưa hệ thống vào chạy thật là `400 Request Entity Too Large` do nhầm lẫn giữa ba ngưỡng giới hạn dung lượng khác nhau của Bot API đám mây:
* **Trần 50 MB:** Chỉ áp dụng khi tải trực tiếp dữ liệu nhị phân qua `multipart/form-data` (theo phân tích kỹ thuật của Charlie Morrison, ngưỡng này tính chính xác đến từng byte nhị phân và bao gồm cả dung lượng HTTP headers).
* **Trần 20 MB:** Áp dụng khi truyền bằng HTTPS URL (chỉ 5 MB đối với ảnh `sendPhoto`) và khi tải tệp người dùng gửi qua `getFile`.
* **Các giới hạn khác:** Chú thích (`caption`) của `sendVideo`/`sendAudio` giới hạn trong 0–1.024 ký tự sau khi phân tích định dạng (so với 1–4.096 ký tự của `sendMessage`), ảnh thu nhỏ (`thumbnail`) phải là định dạng JPEG dưới 200 KB với chiều rộng và cao tối đa 320 px (chỉ áp dụng khi tải lên qua `multipart/form-data`), và giới hạn gửi của Telegram là 30 tin nhắn/giây.

Để video xuất từ MoviePy luôn gửi qua `sendVideo` ổn định mà không cần vận hành thêm Local Bot API Server (dịch vụ Docker yêu cầu API ID và API Hash từ `my.telegram.org`), hướng dẫn kỹ thuật từ FFmpeg-Micro khuyến nghị đặt mục tiêu nén ở **48 MB** (tương đương $384{,}000$ kilobits theo hệ thập phân) nhằm chừa biên độ khoảng 8% cho cấu trúc hộp chứa MP4, `moov atom` và tiêu đề HTTP. Từ thời lượng video $T$ (tính bằng giây) trích xuất qua `ffprobe` và mức âm thanh AAC chuẩn $96\text{ kbps}$, bitrate tối đa dành cho luồng hình ảnh được xác định như sau:

$$R_{\text{video}} = \frac{384{,}000}{T} - R_{\text{audio}}$$

Với một video dài 12 phút ($720$ giây), phép tính cho tổng bitrate $533\text{ kbps}$ và chỉ còn $437\text{ kbps}$ cho hình ảnh — mức không thể duy trì 1080p mà không bị vỡ khối. Do đó, bước nén FFmpeg nên tự động hạ độ phân giải theo ngưỡng bitrate hình ảnh: dưới khoảng $1{,}500\text{ kbps}$ hạ về 720p, dưới khoảng $800\text{ kbps}$ hạ về $854 \times 480$, dưới $400\text{ kbps}$ hạ về $640 \times 360$; còn với các video quá dài (như bản ghi 90 phút chỉ còn $71\text{ kbps}$ tổng) thì nên cắt thành nhiều phân đoạn bằng FFmpeg segment muxer ở chế độ stream copy thay vì cố nén vào một tệp 48 MB.

Khi cấu hình nén FFmpeg hai lượt (`two-pass x264`) trong quy trình tự động cho Telegram, bạn cần tuân thủ ba chi tiết kỹ thuật quan trọng:
1. Luôn thêm `-movflags +faststart` để đưa `moov atom` lên đầu tệp MP4, bởi nếu bỏ qua thì tham số `supports_streaming=true` trên `sendVideo` sẽ không phát huy tác dụng và ứng dụng Telegram buộc phải tải toàn bộ tệp trước khi phát.
2. Đặt tham số `-passlogfile` theo mã định danh tiến trình riêng (ví dụ `tg_pass_$$`) để hai lượt chạy song song không ghi đè lên cùng tệp `ffmpeg2pass-0.log`.
3. Không dựa vào cờ `-fs 48M` như công cụ nén vì `-fs` sẽ cắt cụt tệp ngay khi chạm 48 MB thay vì giảm bitrate.

```bash
# Lệnh nén 2-pass x264 an toàn cho Telegram (VIDEO_KBPS = (384000 / DURATION_SEC) - 96)
PASSLOG="/tmp/tg_pass_$$"
ffmpeg -y -i input.mp4 -c:v libx264 -b:v "${VIDEO_KBPS}k" -pass 1 -passlogfile "$PASSLOG" -an -f mp4 /dev/null
ffmpeg -y -i input.mp4 -c:v libx264 -b:v "${VIDEO_KBPS}k" -pass 2 -passlogfile "$PASSLOG" \
  -c:a aac -b:a 96k -movflags +faststart output_tg.mp4
rm -f "${PASSLOG}"*
```

---

## 5. Triển khai Đóng gói bằng Docker và Docker Compose

Đóng gói bằng Docker là phương án đồng nhất nhất khi chạy trên máy chủ VPS vì nó gom cố định Python, FFmpeg, font tiếng Việt và trình duyệt Playwright Chromium vào một ảnh bất biến. Bạn có hai lựa chọn base image đều dựa trên Debian/Ubuntu (`glibc`): sử dụng ảnh chính thức của Microsoft như `mcr.microsoft.com/playwright/python:v1.64.1-noble` (Ubuntu 24.04 LTS; các tag song song gồm `-resolute` cho Ubuntu 26.04 LTS và `-jammy` cho Ubuntu 22.04 LTS, lưu ý bắt buộc cố định phiên bản khớp với `playwright` trong dự án), hoặc tự xây dựng từ `python:3.11-slim-bookworm` (hoặc `python:3.12-bookworm`). **Không sử dụng Alpine Linux** vì các bản dựng trình duyệt của Playwright phụ thuộc `glibc` và không tương thích với `musl`.

Một lỗi triển khai phổ biến khi viết `Dockerfile` cho Playwright là chạy `playwright install chromium` dưới quyền `root` trước rồi mới chuyển sang người dùng thường (`USER pwuser`). Khi đó trình duyệt sẽ nằm trong `/root/.cache`, khiến tiến trình chạy dưới `pwuser` báo lỗi không tìm thấy Chromium. Mẫu `Dockerfile` chuẩn vận hành dưới đây giải quyết triệt để thứ tự cấp quyền, tích hợp sẵn FFmpeg, font tiếng Việt (`fonts-dejavu-core`, `fonts-noto-core`) và tiến trình `tini` làm PID 1 để thu dọn tiến trình con zombie của Chromium:

```dockerfile
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/home/pwuser/.cache/ms-playwright

# 1. Thư viện hệ thống cho Chromium, FFmpeg, font tiếng Việt và tini
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg tini \
    fonts-dejavu-core fonts-noto-core fonts-liberation \
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libdrm2 libxkbcommon0 libxcomposite1 \
    libxdamage1 libxfixes3 libxrandr2 libgbm1 \
    libasound2 libpango-1.0-0 libcairo2 \
    && rm -rf /var/lib/apt/lists/*

# 2. Tạo người dùng non-root và phân quyền thư mục ứng dụng
RUN useradd -m -u 1000 pwuser
WORKDIR /app
RUN chown -R pwuser:pwuser /app

# 3. Cài đặt gói Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Chuyển sang pwuser TRƯỚC khi cài đặt Chromium
USER pwuser
RUN playwright install chromium

# 5. Sao chép mã nguồn với đúng quyền sở hữu
COPY --chown=pwuser:pwuser . .

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python", "<ENTRY_SCRIPT>.py"]
```

Mặc định Docker giới hạn bộ nhớ dùng chung `/dev/shm` ở mức 64 MB, khiến Chromium dễ sập đột ngột trong lúc tải trang upload video nặng. Trong `docker-compose.yml`, hãy cấp `shm_size: "2gb"` cùng `init: true` (hoặc dùng `--ipc=host --init` khi chạy `docker run`), gắn Volume lưu trữ cho thư mục chứa cơ sở dữ liệu SQLite, và gắn tệp cookie ở chế độ chỉ đọc (`:ro`) từ bên ngoài kho mã nguồn:

```yaml
services:
  automation:
    build: .
    container_name: automation-worker
    init: true
    shm_size: "2gb"
    env_file:
      - .env
    volumes:
      - ./data:/app/data
      # Chỉ mở dòng dưới nếu sử dụng luồng cookie-based uploader:
      - /secure/path/outside-repo/cookies.txt:/app/secrets/cookies.txt:ro
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: "2"
    restart: "no"
```

Nếu bạn chạy bằng `docker run` và cần giữ nguyên cơ chế sandbox của Chromium dưới người dùng `pwuser` khi truy cập các trang web ngoài, tài liệu Playwright khuyến nghị bổ sung `--security-opt seccomp=seccomp_profile.json` cho phép các lời gọi hệ thống tạo user namespace (`clone`, `setns`, `unshare`). Dựng ảnh và kiểm thử chạy thủ công một lượt bằng lệnh:

```bash
docker compose build
docker compose run --rm automation
```

---

## 6. Tự động hóa Lập lịch Vận hành (CI/CD và Máy chủ)

Tùy vào hạ tầng hiện có, bạn chỉ nên bật **một trong bốn** cơ chế lập lịch dưới đây để tránh hai tiến trình chạy chồng chéo trên cùng một tài khoản mạng xã hội.

### 6.1. Triển khai Không cần Máy chủ với GitHub Actions

GitHub Actions phù hợp khi bạn muốn chạy định kỳ hoàn toàn trên đám mây mà không phải thuê VPS, đặc biệt tiện lợi khi lưu trạng thái chống trùng lặp bằng một tệp SQLite nhỏ ngay trong kho mã nguồn. Trước khi kích hoạt workflow, cần hoàn tất bốn cấu hình bắt buộc sau:
1. **Cấp quyền ghi ngược tệp SQLite vào kho mã nguồn:** Trong giao diện GitHub, vào **Settings → Actions → General → Workflow permissions**, chọn **Read and write permissions**, đồng thời khai báo `permissions: contents: write` trong tệp YAML.
2. **Quy đổi lịch Cron sang múi giờ UTC:** GitHub Actions thực thi cron theo giờ UTC trong khi Việt Nam ở múi giờ `UTC+7` (ví dụ 07:00 và 19:00 giờ Việt Nam tương ứng `0 0,12 * * *`).
3. **Khai báo Secrets và xử lý tệp bí mật Base64 an toàn:** Thêm các khóa API tại **Settings → Secrets and variables → Actions → New repository secret**. Nếu cần dùng `cookies.txt`, mã hóa tệp cục bộ thành chuỗi Base64 một dòng (`base64 -w 0 cookies.txt` trên Linux hoặc `base64 -i cookies.txt | tr -d '\n'` trên macOS) và lưu vào secret `TIKTOK_COOKIES_B64`. Lưu ý bảo mật quan trọng: GitHub chỉ tự động che giấu (mask) đúng chuỗi secret gốc trong log, không che chuỗi sau khi đã giải mã hoặc biến đổi — do đó luôn truyền secret qua khối `env:`, tuyệt đối không `echo` nội dung ra log, ghi tệp giải mã vào `$RUNNER_TEMP`, dùng cấu trúc `if ... then ... fi` thay vì `[ ... ] && ...` (vốn trả mã thoát khác 0 làm dừng workflow khi biến trống), và xóa tệp trong bước `if: always()`.
4. **Cài thư viện hệ thống ngay cả khi trúng cache Playwright:** Lưu cache `~/.cache/ms-playwright` giúp bỏ qua thời gian tải tệp nhị phân Chromium, nhưng runner Ubuntu mới khởi tạo vẫn thiếu thư viện động cấp hệ điều hành — do đó vẫn bắt buộc chạy `playwright install-deps chromium` khi `cache-hit == 'true'` để tránh lỗi `Host system is missing dependencies`.

Tạo tệp `.github/workflows/automation.yml`:

```yaml
name: Scheduled Content Automation

on:
  schedule:
    # 00:00 UTC và 12:00 UTC tương ứng 07:00 và 19:00 giờ Việt Nam (UTC+7)
    - cron: "0 0,12 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  run-pipeline:
    runs-on: ubuntu-latest
    timeout-minutes: 25

    steps:
      - name: Checkout repository
        uses: actions/checkout@v6

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Install OS media dependencies and Vietnamese fonts
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends \
            ffmpeg fonts-dejavu-core fonts-noto-core

      - name: Install Python dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Cache Playwright browsers
        id: playwright-cache
        uses: actions/cache@v6
        with:
          path: ~/.cache/ms-playwright
          key: ${{ runner.os }}-playwright-${{ hashFiles('requirements.txt') }}

      - name: Install Playwright Chromium and OS deps
        run: |
          if [ "${{ steps.playwright-cache.outputs.cache-hit }}" != "true" ]; then
            playwright install --with-deps chromium
          else
            playwright install-deps chromium
          fi

      - name: Materialize optional secret cookies to RUNNER_TEMP
        env:
          COOKIES_B64: ${{ secrets.TIKTOK_COOKIES_B64 }}
        run: |
          if [ -n "$COOKIES_B64" ]; then
            printf '%s' "$COOKIES_B64" | base64 --decode > "$RUNNER_TEMP/cookies.txt"
            chmod 600 "$RUNNER_TEMP/cookies.txt"
          fi

      - name: Run automation pipeline
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          POLLINATIONS_API_KEY: ${{ secrets.POLLINATIONS_API_KEY }}
          FB_PAGE_ID: ${{ secrets.FB_PAGE_ID }}
          FB_PAGE_ACCESS_TOKEN: ${{ secrets.FB_PAGE_ACCESS_TOKEN }}
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
          TIKTOK_COOKIES_PATH: ${{ runner.temp }}/cookies.txt
          FONT_PATH: /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
        run: |
          python <ENTRY_SCRIPT>.py

      - name: Clean up temporary secret files
        if: always()
        run: |
          rm -f "$RUNNER_TEMP/cookies.txt"

      - name: Commit updated SQLite database back to repo
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add <STATE_DB>.db
          if ! git diff --cached --quiet; then
            git commit -m "chore: update automation SQLite state [skip ci]"
            git push
          fi
```

### 6.2. Triển khai trên Linux VPS với `systemd` Timer

Trên máy chủ Linux, `systemd` timer tin cậy hơn `cron` truyền thống vì hỗ trợ chạy bù lịch bị lỡ khi máy khởi động lại (`Persistent=true`), gom log tập trung qua `journalctl`, giới hạn thời gian chạy chống treo tiến trình, và cô lập quyền hệ thống chặt chẽ. Không đặt trực tiếp khóa bí mật vào tệp `.service`; hãy lưu tệp môi trường tại `/etc/automation/env` thuộc quyền sở hữu `root:root` với phân quyền `chmod 600` rồi nạp bằng `EnvironmentFile` (`systemd` đọc tệp này trước khi hạ quyền sang `User=<USER>`).

Tạo thư mục và tệp môi trường bảo mật:

```bash
sudo mkdir -p /etc/automation
sudo cp /home/<USER>/Automation/.env /etc/automation/env
sudo chown root:root /etc/automation/env
sudo chmod 600 /etc/automation/env
```

Tạo tệp dịch vụ `/etc/systemd/system/automation-pipeline.service`:

```ini
[Unit]
Description=Automation News-to-Video Publishing Pipeline
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=<USER>
WorkingDirectory=/home/<USER>/Automation
EnvironmentFile=/etc/automation/env
ExecStart=/home/<USER>/Automation/.venv/bin/python /home/<USER>/Automation/<ENTRY_SCRIPT>.py
TimeoutStartSec=900
PrivateTmp=yes
NoNewPrivileges=yes
ProtectSystem=full
```

Tạo tệp hẹn giờ `/etc/systemd/system/automation-pipeline.timer`:

```ini
[Unit]
Description=Schedule Automation Pipeline twice daily

[Timer]
OnCalendar=*-*-* 07:00,19:00:00
Persistent=true
Unit=automation-pipeline.service

[Install]
WantedBy=timers.target
```

Nạp cấu hình, bật hẹn giờ, chạy thử thủ công một lượt và kiểm tra log:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now automation-pipeline.timer
systemctl list-timers automation-pipeline.timer --all

sudo systemctl start automation-pipeline.service
journalctl -u automation-pipeline.service -e --no-pager
```

### 6.3. Triển khai trên macOS với `launchd`

Trên macOS, Apple khuyến nghị sử dụng `launchd` thay thế cho `cron`. Cần đặc biệt chú ý hai quy tắc: `launchd` thực thi trực tiếp tiến trình mà không qua shell nên không tự mở rộng ký tự `~` hay biến `$HOME` (toàn bộ đường dẫn phải là đường dẫn tuyệt đối), và khóa `StartCalendarInterval` sẽ tự chạy bù một lần sau khi máy Mac thức dậy khỏi chế độ ngủ nếu bỏ lỡ khung giờ hẹn. Lưu tệp cấu hình cấp người dùng (không cần `sudo`) tại `~/Library/LaunchAgents/com.automation.pipeline.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.automation.pipeline</string>

  <key>WorkingDirectory</key>
  <string>/Users/<MAC_USER>/Automation</string>

  <key>ProgramArguments</key>
  <array>
    <string>/Users/<MAC_USER>/Automation/.venv/bin/python</string>
    <string>/Users/<MAC_USER>/Automation/<ENTRY_SCRIPT>.py</string>
  </array>

  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
    <key>PYTHONUTF8</key>
    <string>1</string>
  </dict>

  <key>StartCalendarInterval</key>
  <array>
    <dict>
      <key>Hour</key><integer>7</integer>
      <key>Minute</key><integer>0</integer>
    </dict>
    <dict>
      <key>Hour</key><integer>19</integer>
      <key>Minute</key><integer>0</integer>
    </dict>
  </array>

  <key>StandardOutPath</key>
  <string>/Users/<MAC_USER>/Library/Logs/automation-pipeline.log</string>
  <key>StandardErrorPath</key>
  <string>/Users/<MAC_USER>/Library/Logs/automation-pipeline.err.log</string>
</dict>
</plist>
```

Kiểm tra cú pháp tệp `.plist` bằng `plutil` và nạp lịch bằng bộ lệnh hiện đại `bootstrap` / `kickstart` / `bootout` (thay thế lệnh cũ `load`/`unload`):

```bash
plutil -lint ~/Library/LaunchAgents/com.automation.pipeline.plist
launchctl bootstrap gui/$UID ~/Library/LaunchAgents/com.automation.pipeline.plist

# Kích hoạt chạy thử ngay để kiểm tra nhật ký
launchctl kickstart -k gui/$UID/com.automation.pipeline

# Gỡ lịch trước khi chỉnh sửa lại tệp plist
# launchctl bootout gui/$UID/com.automation.pipeline
```

### 6.4. Triển khai trên Windows với Task Scheduler

Khi chạy kịch bản Python xử lý tiếng Việt trên Windows Task Scheduler, cần bọc lệnh gọi `.venv\Scripts\python.exe` trong một tệp `run_automation.bat` có thiết lập trang mã UTF-8 (`chcp 65001`) và chuyển đúng thư mục làm việc (`cd /d`) để tránh lỗi mã hóa console cũng như lỗi không tìm thấy `.env`:

```bat
@echo off
chcp 65001 > nul
set PYTHONUTF8=1
cd /d "C:\Projects\Automation"
"C:\Projects\Automation\.venv\Scripts\python.exe" "C:\Projects\Automation\<ENTRY_SCRIPT>.py" >> "C:\Projects\Automation\logs\run.log" 2>&1
```

Đăng ký tác vụ chạy định kỳ trong Command Prompt (quyền Administrator) bằng `schtasks` với `/RL HIGHEST` và `/RU` để tác vụ vẫn chạy ngay cả khi người dùng khóa màn hình hoặc chưa đăng nhập:

```bat
mkdir "C:\Projects\Automation\logs"
schtasks /Create /TN "AutomationPipeline_Morning" /SC DAILY /ST 07:00 ^
  /TR "C:\Projects\Automation\run_automation.bat" ^
  /RU "%USERDOMAIN%\%USERNAME%" /RP * /RL HIGHEST /F
```

---

## 7. Bảo mật Xác thực, Kiểm thử Trước Vận hành và Xử lý Sự cố

### 7.1. Ma trận Quản trị Vòng đời Thông tin Xác thực và Kiểm toán 10 Phút

Độ ổn định dài hạn của hệ thống tự động hóa phụ thuộc chủ yếu vào kỷ luật quản trị vòng đời khóa và token. Bảng dưới đây tổng hợp thời hạn kỹ thuật, quy tắc lưu trữ và biện pháp thu hồi khẩn cấp cho toàn bộ chứng thực của dự án.

| Chứng thực | Vòng đời kỹ thuật | Quy tắc lưu trữ bắt buộc | Cơ chế thu hồi khẩn cấp (Revocation) |
| :--- | :--- | :--- | :--- |
| **Gemini API Key (`AQ.` / `AIza`)** | Không tự hết hạn; khóa `AIza` không giới hạn ở trạng thái ngủ bị chặn từ 07/05/2026 (theo DataStudios) | Chỉ đặt 1 biến (`GEMINI_API_KEY`); không đổi tên khóa sau khi tạo | Xóa trực tiếp trong Google AI Studio hoặc Google Cloud Credentials |
| **Pollinations Secret Key (`sk_`)** | Giới hạn theo số dư Quest/Pollen; khóa `pk_` lỗi 401 từ 01/11/2026 | Lưu trong `.env` / GitHub Secrets; không để lộ phía client | Xóa và tạo lại khóa tại `enter.pollinations.ai` |
| **TikTok Official OAuth2 Token** | Tài liệu chính thức: 24 giờ (`86400s`) / 365 ngày (`31536000s`) (APIWings ghi 2h / 180 ngày) | Tính hạn động từ JSON phản hồi; ghi đè `refresh_token` mới ngay lập tức sau mỗi lần refresh | Gỡ quyền ứng dụng trong cài đặt tài khoản TikTok hoặc Developer Portal |
| **TikTok `cookies.txt` (`sessionid`)** | Trần trình duyệt Chrome tối đa 400 ngày (Safari 7 ngày cho cookie script), có thể bị máy chủ hủy bất cứ lúc nào | Lưu ngoài thư mục Git, `chmod 600`; không gửi lên máy chủ bên thứ ba | Đăng xuất khỏi phiên trình duyệt gốc đã dùng xuất cookie |
| **Facebook Page Access Token** | Không hết hạn (khi tạo từ Long-Lived User Token ~60 ngày) | Lưu riêng theo từng `page_id` cùng Meta user ID | Đổi mật khẩu tài khoản quản trị, gỡ ứng dụng hoặc thu hồi vai trò trên Trang |
| **Telegram Bot Token** | Không hết hạn cho đến khi thu hồi | Lưu trong `.env` / GitHub Secrets; tuyệt đối không in ra log | Thu hồi và cấp lại token mới trên hệ thống quản lý Bot của Telegram |

Trước khi kích hoạt lịch trình tự động trên tài khoản chính thức, hãy thực hiện **quy trình kiểm toán 10 phút** đối với kho mã nguồn vừa sao chép về:
1. **Rà soát vị trí đọc chứng thực:** Tìm kiếm toàn bộ mã nguồn theo các từ khóa `token`, `cookie`, `sessionid`, `api_key` để xác định chính xác từng tệp và biến môi trường được sử dụng.
2. **Kiểm tra ranh giới `.gitignore`:** Xác nhận không có tệp chứng thực, ảnh chụp màn hình gỡ lỗi hay Playwright trace nào xuất hiện trong `git status` hoặc bị tải lên artifact chia sẻ rộng rãi.
3. **Kiểm tra tên miền kết nối mạng:** Rà soát mã nguồn để chắc chắn không có lời gọi HTTP nào gửi thông tin xác thực sang máy chủ trung gian ngoài các tên miền chính thức của Google, Pollinations, Microsoft, TikTok, Meta và Telegram.
4. **Kiểm tra nhánh xử lý thất bại:** Đảm bảo khi nền tảng từ chối tải lên, kịch bản dừng lại và ghi log rõ ràng thay vì rơi vào vòng lặp thử lại vô hạn (`silent retry loop`) gây kích hoạt bộ lọc chống spam.
5. **Chạy thử với một video nháp dùng một lần (`throwaway video`):** Xác minh trọn vẹn chu trình RSS → AI → TTS → MoviePy → đăng bài, sau đó kiểm tra hiển thị trên một trình duyệt đã đăng xuất để xác nhận đúng chế độ công khai/riêng tư mong đợi.

### 7.2. Bảng Xử lý Sự cố Thường gặp (Troubleshooting Matrix)

| Triệu chứng / Mã lỗi | Nguyên nhân gốc rễ | Giải pháp khắc phục chính xác |
| :--- | :--- | :--- |
| **Gemini `401 UNAUTHENTICATED` / `ACCESS_TOKEN_TYPE_UNSUPPORTED`** | Biến `GOOGLE_API_KEY` cũ ghi đè `GEMINI_API_KEY`; gửi `Authorization: Bearer` vào endpoint gốc; khóa dính dấu ngoặc kép; hoặc đổi tên khóa `AQ.` trong AI Studio. | Xóa `GOOGLE_API_KEY` cũ, dùng header `x-goog-api-key` cho `generativelanguage.googleapis.com`, tạo khóa mới trong AI Studio và giữ nguyên tên mặc định. |
| **Gemini `404 Model Not Found` hoặc lỗi Live API / Caching** | `google-genai` v3.x mặc định gọi `v1`, trong khi các bí danh `*-latest`, một số model `-preview` và tính năng beta chỉ mở trên `v1beta`. | Đặt `GOOGLE_GENAI_API_VERSION=v1beta` trong `.env` hoặc truyền `http_options=types.HttpOptions(api_version='v1beta')`. |
| **Pollinations.ai trả về `HTTP 401` hoặc lỗi URL cũ** | Chế độ không cần khóa đã bị đóng; hoặc đang dùng khóa `pk_` (bị từ chối cho yêu cầu sinh nội dung từ 01/11/2026). | Chuyển endpoint sang `gen.pollinations.ai` và gửi khóa bí mật `sk_` từ `enter.pollinations.ai` qua `Authorization: Bearer`. |
| **`edge_tts.exceptions.NoAudioReceived` hoặc `HTTP 403`** | Phiên bản `edge-tts` cũ thiếu token `Sec-MS-GEC v2`, chọn giọng không khớp ngôn ngữ văn bản, chạm giới hạn tốc độ tạm thời, hoặc truyền SSML tùy chỉnh. | Chạy `pip install --upgrade edge-tts` (lên `>= 7.4.2`), kiểm tra đúng mã giọng `vi-VN` qua `--list-voices`, dùng `max_retries`/`retry_delay` và kiểm tra thuộc tính `close_code`. |
| **`ModuleNotFoundError: No module named 'moviepy.editor'`** | Mã nguồn viết cho MoviePy v1 nhưng môi trường cài MoviePy v2 (`2.2.1`). | Chuyển sang `from moviepy import *` và các phương thức `with_*` / `with_effects([...])` theo Mục 4.3, hoặc cô lập nhánh `moviepy<2.0` trong `.venv` riêng. |
| **Phụ đề tiếng Việt trên Linux/Docker bị ô vuông hoặc mất dấu** | Hệ thống thiếu font phủ khối Latin Extended Additional (`U+1E00–U+1EFF`) hoặc chưa truyền đường dẫn font vào `TextClip`. | Cài `fonts-dejavu-core` và `fonts-noto-core`, sau đó truyền đường dẫn tuyệt đối tới `DejaVuSans.ttf` vào Pillow/MoviePy. |
| **TikTok API báo `unaudited_client_can_only_post_to_private_accounts`** | Ứng dụng chưa qua Direct Post Audit nhưng đang gửi bài vào tài khoản Public. | Chuyển tài khoản thử nghiệm sang Private trong ứng dụng TikTok và truyền `privacy_level: "SELF_ONLY"`, hoặc hoàn tất hồ sơ Direct Post Audit. |
| **TikTok Refresh Token báo lỗi ở lần làm mới tiếp theo** | Đã gọi làm mới token thành công nhưng không lưu đè `refresh_token` mới trả về (cơ chế Rotation vô hiệu hóa token cũ ngay lập tức). | Lưu đồng bộ cả `access_token` và `refresh_token` mới vào kho lưu trữ an toàn ngay sau mỗi lời gọi `/v2/oauth/token/`. |
| **Facebook Graph API báo lỗi quyền đăng Page hoặc lỗi phiên bản** | Thiếu quyền `pages_show_list` hoặc `publish_video`, người ủy quyền chỉ có vai trò Analyst, hoặc mã nguồn còn gọi `v20.0`/`v21.0`. | Nâng cấp đường dẫn lên `v27.0`, cấp đủ 6 quyền API và đảm bảo tài khoản có đủ tác vụ `CREATE_CONTENT`, `MANAGE`, `MODERATE` trên Trang. |
| **Telegram `400 Request Entity Too Large` hoặc video không streaming** | Tệp vượt 50 MB (multipart kèm HTTP headers) hoặc vượt 20 MB (qua URL); hoặc tệp MP4 thiếu `-movflags +faststart`. | Tải trực tiếp bằng `multipart/form-data`, nén 2-pass FFmpeg mục tiêu 48 MB kèm `-movflags +faststart`, hoặc dựng Local Bot API Server (2.000 MB). |
| **Docker Playwright báo `Chromium not found` hoặc sập bất ngờ** | Chạy `playwright install` dưới `root` trước `USER pwuser`; hoặc cạn `/dev/shm` (mặc định 64 MB). | Đặt `USER pwuser` trước `playwright install chromium`, thêm `shm_size: '2gb'` (hoặc `--ipc=host` / `--disable-dev-shm-usage`) và `init: true`. |
| **GitHub Actions báo `Host system is missing dependencies` khi trúng cache** | Cache `~/.cache/ms-playwright` chỉ khôi phục tệp nhị phân trình duyệt, không chứa thư viện hệ thống Ubuntu. | Luôn chạy `playwright install-deps chromium` ngay cả trong nhánh `cache-hit == 'true'`. |
