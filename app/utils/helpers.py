import re
from datetime import datetime


def safe_int(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^\d]", "", value)
    return int(cleaned) if cleaned else None


def now_file_suffix() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")