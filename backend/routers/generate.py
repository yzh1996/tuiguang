import base64
import os
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import anthropic
from openai import OpenAI

router = APIRouter()

PLATFORM_PROMPTS = {
    "xiaohongshu": "小红书风格：标题吸引眼球，正文分段清晰，多用emoji，结尾加3-5个相关话题标签（#话题）。如果有配图，要在文案中自然地引导用户查看图片（如：图1、见图、看图等）",
    "douyin": "抖音风格：开头一句话抓住注意力，节奏感强，口语化，结尾引导互动（点赞/关注/评论）。如果有配图，要在文案中提到图片内容，引导用户关注视觉效果",
    "moments": "微信朋友圈风格：简洁有温度，100字以内，自然真实，可以带1-2个emoji。如果有配图，文案要与图片呼应，可以用[图片]、📷等方式提示",
}

# OpenAI 兼容接口配置
OPENAI_PROVIDERS = {
    "qianwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key_env": "QIANWEN_API_KEY",
        "model_text": "qwen-plus",
        "model_vision": "qwen-vl-max",
    },
    "yuanbao": {
        "base_url": "https://api.hunyuan.cloud.tencent.com/v1",
        "api_key_env": "YUANBAO_API_KEY",
        "model_text": "hunyuan-pro",
        "model_vision": "hunyuan-vision",
    },
    "doubao": {
        "base_url": "https://ark.volces.com/api/v3",
        "api_key_env": "DOUBAO_API_KEY",
        "model_text": None,   # 从环境变量读取
        "model_vision": None,
    },
}


class GenerateResponse(BaseModel):
    xiaohongshu: str
    douyin: str
    moments: str
    image_url: Optional[str] = None


def _call_claude(prompt_text: str, image_content: list) -> str:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    content = image_content + [{"type": "text", "text": prompt_text}]
    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": content}],
    )
    return response.content[0].text.strip()


def _call_openai_compatible(provider: str, prompt_text: str, img_b64: str, media_type: str) -> str:
    cfg = OPENAI_PROVIDERS[provider]
    api_key = os.getenv(cfg["api_key_env"])
    has_image = bool(img_b64)

    if provider == "doubao":
        model = os.getenv("DOUBAO_MODEL_ID", "doubao-vision-pro-32k")
    else:
        model = cfg["model_vision"] if has_image else cfg["model_text"]

    client = OpenAI(api_key=api_key, base_url=cfg["base_url"])

    content = []
    if has_image:
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{media_type};base64,{img_b64}"},
        })
    content.append({"type": "text", "text": prompt_text})

    response = client.chat.completions.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": content}],
    )
    return response.choices[0].message.content.strip()


@router.post("/generate", response_model=GenerateResponse)
async def generate_content(
    prompt: str = Form(...),
    image: UploadFile = File(None),
    model: str = Form("claude"),
):
    image_content = []  # claude 格式
    img_b64 = ""
    media_type = "image/jpeg"
    image_url = None

    if image:
        uploads_dir = Path(__file__).parent.parent / "static" / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        file_ext = Path(image.filename).suffix or ".jpg"
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{file_ext}"
        file_path = uploads_dir / unique_filename
        img_bytes = await image.read()
        with open(file_path, "wb") as f:
            f.write(img_bytes)
        image_url = f"/static/uploads/{unique_filename}"
        img_b64 = base64.standard_b64encode(img_bytes).decode("utf-8")
        media_type = image.content_type or "image/jpeg"
        image_content = [
            {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": img_b64}}
        ]

    results = {}
    for platform, style_hint in PLATFORM_PROMPTS.items():
        prompt_text = (
            f"请根据以下信息生成一条社交媒体推文。\n"
            f"用户说明：{prompt}\n"
            f"平台要求：{style_hint}\n"
            f"{'图片已附上，请仔细观察图片内容，在推文中自然地描述或引用图片，让读者知道有配图并产生查看兴趣。推文要与图片内容紧密结合。' if image else ''}\n"
            f"只输出推文内容本身，不要加任何解释。"
        )
        if model == "claude":
            results[platform] = _call_claude(prompt_text, image_content)
        elif model in OPENAI_PROVIDERS:
            results[platform] = _call_openai_compatible(model, prompt_text, img_b64, media_type)
        else:
            results[platform] = _call_claude(prompt_text, image_content)

    return GenerateResponse(**results, image_url=image_url)
