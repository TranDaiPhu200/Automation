import asyncio
import re
from pathlib import Path
from typing import List
import edge_tts

# Tích hợp Google TTS làm phương án dự phòng tự động nếu máy chủ Microsoft bị nghẽn
try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

# Tự động tương thích cả MoviePy 2.x và 1.x
try:
    from moviepy import AudioFileClip, concatenate_audioclips
except ImportError:
    from moviepy.editor import AudioFileClip, concatenate_audioclips

from config import VOICE_HOST_1, VOICE_HOST_2, OUTPUT_DIR, logger
from agents.editorial_agents import StudioProductionPackage


def _clean_text_for_tts(text: str) -> str:
    """Làm sạch các ký tự Markdown và ký hiệu lạ để tránh lỗi NoAudioReceived"""
    if not text:
        return "Bản tin cập nhật hôm nay."
    # Loại bỏ các ký tự điều khiển markdown (*, #, _, `, ~, <, >)
    cleaned = re.sub(r"[*#_`~<>]", " ", text)
    # Loại bỏ đường dẫn URL nếu có
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    # Gộp nhiều khoảng trắng hoặc dấu xuống dòng thành 1 khoảng trắng
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else "Bản tin cập nhật hôm nay."


async def _synthesize_segment(text: str, voice: str, out_path: Path):
    clean_text = _clean_text_for_tts(text)

    # Danh sách các giọng đọc Edge-TTS để thử lần lượt
    voices_to_try = []
    for v in [voice, "vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"]:
        if v and v not in voices_to_try:
            voices_to_try.append(v)

    # 1. Ưu tiên dùng giọng đọc AI Neural của Microsoft Edge
    for v in voices_to_try:
        try:
            communicate = edge_tts.Communicate(text=clean_text, voice=v)
            await communicate.save(str(out_path))
            if out_path.exists() and out_path.stat().st_size > 0:
                return
        except Exception as e:
            logger.warning(f"[Edge-TTS] Giọng '{v}' không phản hồi ({e}). Đang thử phương án tiếp theo...")
            await asyncio.sleep(1)

    # 2. Dự phòng tự động bằng Google Text-to-Speech (gTTS) nếu máy chủ Microsoft chặn/lỗi
    if HAS_GTTS:
        logger.info("[Podcast Maker] Đang sử dụng Google TTS (gTTS) dự phòng cho phân đoạn này...")
        tts = gTTS(text=clean_text, lang="vi", slow=False)
        tts.save(str(out_path))
        if out_path.exists() and out_path.stat().st_size > 0:
            return

    raise RuntimeError(f"Không thể tổng hợp giọng nói cho đoạn văn bản: {clean_text[:50]}...")


def generate_podcast_audio(package: StudioProductionPackage, run_id: str) -> tuple[Path, List[Path]]:
    """
    Tạo các file audio thành phần cho từng phân cảnh và ghép thành 1 file Podcast MP3 hoàn chỉnh.
    """
    logger.info("[Podcast Maker] Đang tổng hợp giọng nói AI...")
    segment_paths = []

    tasks_data = [
        (package.intro_narration, VOICE_HOST_1, OUTPUT_DIR / f"{run_id}_0_intro.mp3")
    ]
    for idx, slide in enumerate(package.slides, start=1):
        voice = VOICE_HOST_2 if idx % 2 == 1 else VOICE_HOST_1
        tasks_data.append((slide.narration, voice, OUTPUT_DIR / f"{run_id}_{idx}_slide.mp3"))

    tasks_data.append((package.outro_narration, VOICE_HOST_1, OUTPUT_DIR / f"{run_id}_6_outro.mp3"))

    async def _run_all():
        for text, voice, path in tasks_data:
            await _synthesize_segment(text, voice, path)
            segment_paths.append(path)

    asyncio.run(_run_all())

    full_podcast_path = OUTPUT_DIR / f"podcast_{run_id}.mp3"
    audio_clips = [AudioFileClip(str(p)) for p in segment_paths]
    final_audio = concatenate_audioclips(audio_clips)
    final_audio.write_audiofile(str(full_podcast_path), fps=44100, logger=None)

    final_audio.close()
    for clip in audio_clips:
        clip.close()

    logger.info(f"[Podcast Maker] Đã xuất bản Podcast tại: {full_podcast_path}")
    return full_podcast_path, segment_paths