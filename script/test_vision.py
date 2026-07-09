import time
import base64
import json
import re
from PIL import Image
import io
from openai import OpenAI
from pathlib import Path

# ---------- 配置 ----------
local_image_path = "../data/invoice2.jpg"  
client = OpenAI(
    base_url="http://localhost:8080/v1",
    api_key="dummy"
)
# -------------------------

# 【新增核心功能】：在转 Base64 前，压缩图片分辨率以极大地加快 CPU 推理速度
def encode_and_resize_image(image_path: str, max_size: int = 768) -> str:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"图片不存在: {image_path}")
    
    with Image.open(path) as img:
        # thumbnail 会保持原图比例，将最长边缩放到 max_size
        img.thumbnail((max_size, max_size))
        
        # 将压缩后的图片存入内存缓存
        buffer = io.BytesIO()
        # 发票通常不需要透明度，统一转 RGB 并存为 JPEG
        img = img.convert("RGB")
        img.save(buffer, format="JPEG", quality=85)
        
        base64_encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        
    return f"data:image/jpeg;base64,{base64_encoded}"

# 构造消息
print("正在压缩并加载图片...")
image_url = encode_and_resize_image(local_image_path, max_size=1024)

# 【优化 Prompt】：提供明确的 JSON 骨架，防止模型自由发挥
ocr_prompt = """你是一个严谨的发票OCR提取助手。
请提取图片中的关键信息，并按照 JSON 格式返回结果"""

messages = [
    {
        "role": "system", 
        "content": "你只能输出合法的 JSON，不要包含任何前言后语和 Markdown 标记。"
    },
    {
        "role": "user",
        "content": [
            {"type": "image_url", "image_url": {"url": image_url}},
            {"type": "text", "text": ocr_prompt}
        ]
    }
]

# 计时开始
print("开始发送推理请求 (请观察 llama.cpp 日志)...")
start_time = time.time()
chat_response = client.chat.completions.create(
    model="Qwen2.5-VL-3B", # 模型名称随便填，llama.cpp 认得就行
    messages=messages,
    max_tokens=512,        # 提取几个字段，512 足够了，加快结束速度
    temperature=0.0,       # OCR 任务温度降到极低
    top_p=0.1,
    presence_penalty=0.0,  # 【修正】严禁在这里开启惩罚，否则数字会错乱！
    response_format={ "type": "json_object" }, # 【新增】开启强制 JSON 模式
    extra_body={
        "chat_template_kwargs": {"enable_thinking": False},
    }, 
)
end_time = time.time()

# ---------- 清洗并解析 JSON ----------
raw_content = chat_response.choices[0].message.content
print("\n🤖 模型原始返回:")
print(raw_content)
print("-" * 50)

# 尝试解析 JSON
try:
    # 因为开了 response_format，而且加了 System prompt，通常返回的就是纯 JSON
    data = json.loads(raw_content)
    print("✅ JSON 解析成功！")
    print(json.dumps(data, indent=2, ensure_ascii=False))
except json.JSONDecodeError:
    # 作为一个保险垫底（Fallback）
    cleaned_content = re.sub(r'```json\s*', '', raw_content)
    cleaned_content = re.sub(r'```\s*$', '', cleaned_content)
    match = re.search(r'\{.*\}', cleaned_content, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            print("✅ (经正则修复) JSON 解析成功！")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        except Exception as e:
            print(f"❌ 依然解析失败: {e}")
    else:
        print("❌ 未检测到有效的 JSON 对象")

# 打印耗时
elapsed_time = end_time - start_time
print("\n" + "="*50)
print(f"⏱️ 客户端总耗时: {elapsed_time:.2f} 秒")