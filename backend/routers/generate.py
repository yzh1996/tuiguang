import base64
import os
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from typing import Optional
import anthropic

router = APIRouter()
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

PLATFORM_PROMPTS = {
    "xiaohongshu": "小红书风格：标题吸引眼球，正文分段清晰，多用emoji，结尾加3-5个相关话题标签（#话题）。如果有配图，要在文案中自然地引导用户查看图片（如：图1、见图、看图等）",
    "douyin": "抖音风格：开头一句话抓住注意力，节奏感强，口语化，结尾引导互动（点赞/关注/评论）。如果有配图，要在文案中提到图片内容，引导用户关注视觉效果",
    "moments": "微信朋友圈风格：简洁有温度，100字以内，自然真实，可以带1-2个emoji。如果有配图，文案要与图片呼应，可以用[图片]、📷等方式提示",
}


class GenerateResponse(BaseModel):
    xiaohongshu: str
    douyin: str
    moments: str
    image_url: Optional[str] = None


@router.post("/generate", response_model=GenerateResponse)
async def generate_content(
    prompt: str = Form(...),
    image: UploadFile = File(None),
):
    image_content = []
    image_url = None

    if image:
        # 保存图片到 static/uploads 目录
        uploads_dir = Path(__file__).parent.parent / "static" / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)

        # 生成唯一文件名
        file_ext = Path(image.filename).suffix or ".jpg"
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{file_ext}"
        file_path = uploads_dir / unique_filename

        # 读取并保存图片
        img_bytes = await image.read()
        with open(file_path, "wb") as f:
            f.write(img_bytes)

        # 生成图片URL
        image_url = f"/static/uploads/{unique_filename}"

        # 准备发送给AI的图片内容
        img_b64 = base64.standard_b64encode(img_bytes).decode("utf-8")
        media_type = image.content_type or "image/jpeg"
        image_content = [
            {
                "type": "image",
                "source": {"type": "base64", "media_type": media_type, "data": img_b64},
            }
        ]

    results = {}
    for platform, style_hint in PLATFORM_PROMPTS.items():
        messages_content = image_content + [
            {
                "type": "text",
                "text": (
                    f"请根据以下信息生成一条社交媒体推文。\n"
                    f"用户说明：{prompt}\n"
                    f"平台要求：{style_hint}\n"
                    f"{'图片已附上，请仔细观察图片内容，在推文中自然地描述或引用图片，让读者知道有配图并产生查看兴趣。推文要与图片内容紧密结合。' if image_content else ''}\n"
                    f"只输出推文内容本身，不要加任何解释。"
                ),
            }
        ]
        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": messages_content}],
        )
        results[platform] = response.content[0].text.strip()

    return GenerateResponse(**results, image_url=image_url)
