"""Gọi Gemini qua giao diện web gemini.google.com, ẩn danh (không cookie, không tài khoản).

Giao thức lấy từ github.com/Sophomoresty/gemini-web2api (MIT). Không chính thức: Google đổi web là hỏng,
khi đó LLMClient báo AI chưa phản hồi được. Nếu hỏng hẳn: thử cập nhật GEMINI_WEB_BL theo repo gốc.
"""

import json
import re
import uuid
from urllib.parse import urlencode

import httpx

from .config import settings

# MODE_CATEGORY của web: 1=FAST, 2=THINKING, 6=FLASH_LITE
MODES = {"gemini-3.7-flash": 1, "gemini-3.6-flash": 1, "gemini-flash-lite": 6}
URL = "https://gemini.google.com/_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate"
HEADERS = {
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://gemini.google.com",
    "Referer": "https://gemini.google.com/app",
    "X-Same-Domain": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}
# web không có response_format → nói thật rõ, và phía dưới vẫn bóc JSON khỏi ```json … ```
FORMAT_RULE = """

[Output format - mandatory]: Your entire reply is fed straight into a JSON parser.
- Output exactly ONE JSON object that follows the schema above, starting with { and ending with }.
- No markdown, no ``` fences, no explanations, no text before or after the object.
- Put a comma between every array element and every key-value pair; no trailing commas, no comments.
- Use double quotes; escape any double quote inside a string as \\".
- Before finishing, check that every { [ " is closed. Do not stop early."""


def _payload(prompt: str, mode: int) -> str:
    inner: list = [None] * 102
    inner[0] = [prompt, 0, None, None, None, None, 0]
    inner[1] = ["en"]
    inner[2] = ["", "", "", None, None, None, None, None, None, ""]
    inner[6], inner[7], inner[10], inner[11] = [0], 1, 1, 0
    inner[17] = [[4]]  # think mode mặc định của Flash
    inner[18], inner[27], inner[30] = 0, 1, [4]
    inner[41], inner[45] = [1], 1  # chat tạm: không lưu lịch sử
    inner[53], inner[59], inner[61], inner[68], inner[79] = 0, str(uuid.uuid4()), [], 1, mode
    return urlencode({"f.req": json.dumps([None, json.dumps(inner)])})


def _text(raw: str) -> str:
    if m := re.search(r"BardErrorInfo\s*\[(\d+)\]", raw):
        raise RuntimeError(f"Gemini web từ chối: {m.group(1)}")
    best = ""
    for line in raw.split("\n"):
        if '"wrb.fr"' not in line:
            continue
        try:
            inner = json.loads(json.loads(line)[0][2] or "null")
            for part in inner[4] or []:
                for t in part[1] if isinstance(part, list) and len(part) > 1 and isinstance(part[1], list) else []:
                    if isinstance(t, str) and len(t) > len(best):
                        best = t  # stream gửi dần, đoạn dài nhất là bản đầy đủ
        except (json.JSONDecodeError, IndexError, TypeError):
            continue
    return best


def parse_json(text: str) -> dict:
    """Bỏ ```json``` / lời dẫn quanh object. Ném JSONDecodeError nếu vẫn hỏng."""
    start, end = text.find("{"), text.rfind("}")
    s = text[start : end + 1] if 0 <= start < end else text
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # quên phẩy giữa 2 object trong mảng, hoặc phẩy thừa trước ] }
    s = re.sub(r",(\s*[\]}])", r"\1", re.sub(r"\}(\s*)\{", r"},\1{", s))
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        # web cắt output ở ~20k ký tự → {"items": [... item cuối đủ} thiếu "]}": giữ các item đã trọn
        return json.loads(s + "]}")


def generate(system: str, user: str, model: str, timeout: float) -> str:
    q = urlencode({"bl": settings.gemini_web_bl, "hl": "en", "rt": "c", "_reqid": uuid.uuid4().int % 10**6})
    r = httpx.post(
        f"{URL}?{q}",
        content=_payload(f"[System instruction]: {system}\n\n{user}{FORMAT_RULE}", MODES.get(model, 1)),
        headers=HEADERS,
        timeout=timeout,
    )
    r.raise_for_status()
    if not (t := _text(r.text)):
        raise RuntimeError("Gemini web trả về rỗng")
    return t
