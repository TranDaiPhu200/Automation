import json
import time
from typing import List, Type
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from config import (
    AI_API_KEY,
    AI_MODEL_NAME,
    MAX_RETRIES,
    USER_PREFERENCES,
    logger
)

if not AI_API_KEY:
    raise ValueError("Chưa tìm thấy AI_API_KEY trong file .env! Vui lòng kiểm tra lại.")

client = genai.Client(api_key=AI_API_KEY)

# --- Định nghĩa cấu trúc dữ liệu (Structured Outputs) ---
class SelectedArticle(BaseModel):
    title: str
    link: str
    summary: str
    reason: str = Field(description="Lý do chọn tin này dựa trên sở thích người dùng")

class CuratedList(BaseModel):
    top_5_articles: List[SelectedArticle]

class NewsSlide(BaseModel):
    headline: str = Field(description="Tiêu đề ngắn gọn dưới 12 từ cho màn hình Video")
    bullet_points: List[str] = Field(description="2-3 ý chính ngắn gọn hiển thị trên màn hình")
    narration: str = Field(description="Lời đọc tương ứng của MC cho phần tin này (khoảng 35-50 từ)")

class StudioProductionPackage(BaseModel):
    podcast_title: str
    intro_narration: str = Field(description="Lời chào mở đầu bản tin hấp dẫn")
    slides: List[NewsSlide] = Field(description="Danh sách đúng 5 bản tin")
    outro_narration: str = Field(description="Lời kết và kêu gọi theo dõi kênh")
    social_caption: str = Field(description="Nội dung bài đăng mạng xã hội kèm Hashtag")

class CriticReview(BaseModel):
    is_approved: bool = Field(description="True nếu kịch bản đã xuất sắc, False nếu cần viết lại")
    feedback: str = Field(description="Nhận xét chi tiết các điểm cần sửa nếu chưa đạt")


class EditorialCrew:
    def __init__(self):
        self.client = client
        self.model_pool = self._build_model_pool()
        self.current_model_idx = 0
        logger.info(f"Danh sách Model sẵn sàng hoạt động: {self.model_pool}")

    def _build_model_pool(self) -> List[str]:
        """Tạo danh sách các model thế hệ mới và tự động quét thêm các model khả dụng từ API Key"""
        preferred = [
            AI_MODEL_NAME,
            "gemini-3.8-flash",
            "gemini-3.1-pro-preview",
            "gemini-3.5-flash",
        ]
        pool = []
        for m in preferred:
            clean_name = m.replace("models/", "").strip() if m else ""
            if clean_name and clean_name not in pool:
                pool.append(clean_name)

        # Tự động truy vấn Google API để lấy thêm các model Flash/Pro đang mở cho tài khoản này
        try:
            for model_info in self.client.models.list():
                name = getattr(model_info, "name", "").replace("models/", "")
                supported = getattr(model_info, "supported_actions", []) or []
                if (
                    "gemini-3" in name
                    and ("generateContent" in supported or not supported)
                    and "tts" not in name
                    and "image" not in name
                    and name not in pool
                ):
                    pool.append(name)
        except Exception as e:
            logger.debug(f"Không thể quét danh sách model tự động: {e}")

        return pool

    @property
    def active_model(self) -> str:
        return self.model_pool[self.current_model_idx]

    def _switch_to_next_model(self, remove_current: bool = False):
        old_model = self.active_model
        if remove_current and len(self.model_pool) > 1:
            self.model_pool.pop(self.current_model_idx)
            self.current_model_idx = self.current_model_idx % len(self.model_pool)
            logger.info(f"🗑️ Đã loại bỏ model không tồn tại '{old_model}'. Chuyển sang '{self.active_model}'.")
        elif len(self.model_pool) > 1:
            self.current_model_idx = (self.current_model_idx + 1) % len(self.model_pool)
            logger.info(f"🔄 Đã chuyển đổi model từ '{old_model}' sang '{self.active_model}' để tránh nghẽn mạng.")

    def _call_gemini_with_retry(self, prompt: str, schema: Type[BaseModel], temperature: float = 0.3):
        """Gọi Gemini API với cơ chế tự động loại bỏ model 404 và xoay vòng khi gặp 503/429"""
        total_attempts = max(MAX_RETRIES, len(self.model_pool) + 2)

        for attempt in range(1, total_attempts + 1):
            try:
                logger.info(f"Đang gọi model '{self.active_model}' (Lần thử {attempt}/{total_attempts})...")
                response = self.client.models.generate_content(
                    model=self.active_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=temperature,
                    ),
                )
                return schema.model_validate_json(response.text)

            except Exception as e:
                error_msg = str(e)
                logger.warning(f"Lỗi khi gọi '{self.active_model}' (Lần {attempt}/{total_attempts}): {error_msg}")

                # Nếu lỗi 404 (Model bị ngừng hỗ trợ): Xóa khỏi danh sách và gọi ngay model mới (không cần sleep)
                if "404" in error_msg or "not found" in error_msg.lower():
                    self._switch_to_next_model(remove_current=True)
                    continue

                # Nếu lỗi 503 (Quá tải) hoặc 429 (Giới hạn tốc độ): Xoay vòng sang model tiếp theo
                if any(code in error_msg.lower() for code in ["503", "unavailable", "429", "resource_exhausted"]):
                    self._switch_to_next_model(remove_current=False)

                if attempt == total_attempts:
                    logger.error("Đã thử tất cả các model dự phòng nhưng đều không phản hồi.")
                    raise e

                sleep_time = min(3 * attempt, 12)
                logger.info(f"Đợi {sleep_time} giây trước khi thử lại với model '{self.active_model}'...")
                time.sleep(sleep_time)

    def curate_top_5(self, raw_articles: List[dict]) -> List[SelectedArticle]:
        """Agent 1: Chọn lọc 5 tin tức xuất sắc nhất"""
        logger.info("[Agent 1 - Curator] Đang phân tích và chấm điểm danh sách tin tức...")
        prompt = f"""
        Bạn là Biên tập viên Trưởng. Dưới đây là danh sách các tin tức mới thu thập:
        {json.dumps(raw_articles, ensure_ascii=False, indent=2)}

        Sở thích của người dùng:
        {USER_PREFERENCES}

        Nhiệm vụ: Chọn ra ĐÚNG 5 tin tức hấp dẫn, giá trị và phù hợp nhất. Không chọn 2 tin trùng nội dung.
        """
        result: CuratedList = self._call_gemini_with_retry(prompt, CuratedList, temperature=0.2)
        return result.top_5_articles[:5]

    def write_production_script(self, selected_articles: List[SelectedArticle], critic_feedback: str = "") -> StudioProductionPackage:
        """Agent 2: Biên tập kịch bản Podcast, Video và Caption MXH"""
        logger.info("[Agent 2 - Scriptwriter] Đang biên tập kịch bản Podcast & Video...")
        articles_data = [a.model_dump() for a in selected_articles]
        feedback_section = f"\nLƯU Ý SỬA ĐỔI TỪ KIỂM DUYỆT VIÊN: {critic_feedback}" if critic_feedback else ""

        prompt = f"""
        Bạn là Nhà sản xuất Nội dung Đa phương tiện chuyên nghiệp.
        Dựa trên 5 tin tức đã chọn dưới đây, hãy biên tập một gói sản xuất hoàn chỉnh bằng Tiếng Việt tự nhiên, cuốn hút:
        {json.dumps(articles_data, ensure_ascii=False, indent=2)}
        {feedback_section}

        Yêu cầu:
        1. Giọng văn hiện đại, súc tích, truyền tải thông tin nhanh gọn.
        2. Mỗi phần 'narration' viết mượt mà để đọc thành tiếng (không chứa ký tự đặc biệt hay URL).
        3. Phần 'social_caption' tóm tắt 5 tin kèm emoji và 5 hashtag xu hướng.
        """
        return self._call_gemini_with_retry(prompt, StudioProductionPackage, temperature=0.6)

    def review_script(self, package: StudioProductionPackage) -> CriticReview:
        """Agent 3: Kiểm duyệt kịch bản (Self-Reflection)"""
        logger.info("[Agent 3 - Critic] Đang kiểm duyệt chất lượng kịch bản...")
        prompt = f"""
        Bạn là Giám đốc Kiểm duyệt Nội dung. Hãy đánh giá kịch bản dưới đây:
        {package.model_dump_json(indent=2)}

        Tiêu chí kiểm duyệt:
        - Có đủ 5 bản tin trong danh sách slides không?
        - Lời đọc (narration) có tự nhiên, dễ nghe, không chứa ký hiệu lạ không?
        - Tiêu đề (headline) có ngắn gọn, thu hút không?
        Nếu đạt tất cả tiêu chí, trả về is_approved = True.
        """
        return self._call_gemini_with_retry(prompt, CriticReview, temperature=0.1)

    def run_agentic_workflow(self, raw_articles: List[dict]):
        """Điều phối luồng Agentic AI hoàn chỉnh có vòng lặp phản biện"""
        top_5 = self.curate_top_5(raw_articles)
        feedback = ""
        package = None

        for attempt in range(2):
            package = self.write_production_script(top_5, critic_feedback=feedback)
            review = self.review_script(package)
            if review.is_approved:
                logger.info(f"[Agentic Workflow] Kịch bản đạt chuẩn ở lần duyệt thứ {attempt + 1}!")
                break
            else:
                logger.warning(f"[Agentic Workflow] Cần chỉnh sửa lại: {review.feedback}")
                feedback = review.feedback

        return top_5, package