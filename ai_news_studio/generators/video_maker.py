import textwrap
from pathlib import Path
from typing import List
from PIL import Image, ImageDraw, ImageFont

# Tự động tương thích cả MoviePy 2.x và 1.x
try:
    from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
except ImportError:
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

from config import OUTPUT_DIR, logger
from agents.editorial_agents import StudioProductionPackage

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920

def _load_font(size: int) -> ImageFont.FreeTypeFont:
    font_candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for f in font_candidates:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()

def _create_slide_image(tag: str, headline: str, bullets: List[str], out_path: Path):
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    font_tag = _load_font(42)
    font_title = _load_font(64)
    font_bullet = _load_font(44)

    draw.rounded_rectangle([(60, 220), (1020, 1700)], radius=30, outline=(56, 189, 248), width=4)
    draw.rounded_rectangle([(100, 280), (520, 360)], radius=15, fill=(2, 132, 199))
    draw.text((130, 295), tag.upper(), font=font_tag, fill=(255, 255, 255))

    y_text = 430
    for line in textwrap.wrap(headline, width=22):
        draw.text((100, y_text), line, font=font_title, fill=(248, 250, 252))
        y_text += 85

    y_text += 40
    draw.line([(100, y_text), (980, y_text)], fill=(71, 85, 105), width=3)
    y_text += 60

    for b in bullets:
        for line in textwrap.wrap(f"• {b}", width=32):
            draw.text((100, y_text), line, font=font_bullet, fill=(203, 213, 225))
            y_text += 65
        y_text += 30

    draw.text((100, 1600), "AI NEWS STUDIO • BẢN TIN TỰ ĐỘNG HÀNG NGÀY", font=_load_font(32), fill=(148, 163, 184))
    img.save(out_path)

def _attach_audio_and_duration(img_path: Path, audio_clip: AudioFileClip):
    """Hỗ trợ cú pháp của cả MoviePy 2.x (with_*) và MoviePy 1.x (set_*)"""
    clip = ImageClip(str(img_path))
    if hasattr(clip, "with_duration"):
        return clip.with_duration(audio_clip.duration).with_audio(audio_clip)
    return clip.set_duration(audio_clip.duration).set_audio(audio_clip)

def generate_news_video(package: StudioProductionPackage, segment_audio_paths: List[Path], run_id: str) -> Path:
    logger.info("[Video Maker] Đang thiết kế hình ảnh và kết xuất Video MP4...")
    video_clips = []
    audio_clips = []
    temp_images = []

    intro_img = OUTPUT_DIR / f"{run_id}_img_0.png"
    _create_slide_image("BẢN TIN HÔM NAY", package.podcast_title, ["Tổng hợp 5 tin tức nổi bật nhất", "Cập nhật nhanh trong 2 phút"], intro_img)
    temp_images.append(intro_img)

    for idx, slide in enumerate(package.slides, start=1):
        slide_img = OUTPUT_DIR / f"{run_id}_img_{idx}.png"
        _create_slide_image(f"TIN SỐ #{idx}", slide.headline, slide.bullet_points, slide_img)
        temp_images.append(slide_img)

    outro_img = OUTPUT_DIR / f"{run_id}_img_6.png"
    _create_slide_image("CẢM ƠN ĐÃ LẮNG NGHE", "Hẹn gặp lại vào bản tin ngày mai!", ["Đừng quên Like & Share", "Theo dõi kênh để cập nhật tin mới"], outro_img)
    temp_images.append(outro_img)

    for img_path, audio_path in zip(temp_images, segment_audio_paths):
        audio_clip = AudioFileClip(str(audio_path))
        audio_clips.append(audio_clip)
        img_clip = _attach_audio_and_duration(img_path, audio_clip)
        video_clips.append(img_clip)

    final_video_path = OUTPUT_DIR / f"video_{run_id}.mp4"
    final_video = concatenate_videoclips(video_clips, method="compose")
    final_video.write_videofile(
        str(final_video_path),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        logger=None
    )

    final_video.close()
    for clip in video_clips + audio_clips:
        clip.close()
    for p in temp_images + segment_audio_paths:
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass

    logger.info(f"[Video Maker] Đã xuất bản Video tại: {final_video_path}")
    return final_video_path