"""Tool (function calling) mà LLM được phép gọi.

Logic tool viết thuần Python (``search_knowledge``) để test offline; phần adapter
cho Pipecat (``knowledge_tool_schema`` + ``make_knowledge_handler``) chỉ là lớp mỏng.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from loguru import logger

from .config import AgentConfig
from .knowledge import KnowledgeBase

SEARCH_KNOWLEDGE = "search_knowledge"
GET_CURRENT_TIME = "get_current_time"


def search_knowledge(kb: KnowledgeBase, cfg: AgentConfig, query: str) -> dict[str, Any]:
    """Kết quả trả cho LLM. Luôn có ``found``; khi found=false không có dữ liệu để bịa."""
    query = (query or "").strip()
    if not query:
        return {"found": False, "reason": "empty_query", "results": []}
    hits = kb.search(query, top_k=cfg.kb_top_k, min_score=cfg.kb_min_score)
    return {
        "found": bool(hits),
        "query": query,
        "results": [h.as_dict() for h in hits],
    }


def knowledge_tool_schema():
    from pipecat.adapters.llm.schemas.function_schema import FunctionSchema

    return FunctionSchema(
        name=SEARCH_KNOWLEDGE,
        description=(
            "Tìm câu trả lời trong tài liệu nội bộ. Gọi tool này cho mọi câu hỏi kiến thức "
            "trước khi trả lời."
        ),
        properties={
            "query": {
                "type": "string",
                "description": (
                    "Câu hỏi của người dùng, viết lại ngắn gọn, đủ từ khoá. Câu hỏi đến từ "
                    "nhận dạng giọng nói nên có thể nghe nhầm: sửa lỗi nghe nhầm rõ ràng theo "
                    "chủ đề lab (ví dụ 'lột bài' thành 'nộp bài', 'lido' thành 'repo'). "
                    "Không thêm cụm 'lab Day 26' vào query vì mọi tài liệu đều về lab này."
                ),
            }
        },
        required=["query"],
    )


VIETNAM_TZ = timezone(timedelta(hours=7), name="GMT+7")
WEEKDAYS_VI = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")


def get_current_time(now: datetime | None = None) -> dict[str, Any]:
    """Ngày giờ hiện tại theo giờ Việt Nam và thời gian còn lại đến 23:59 hôm nay.

    Dữ liệu thay đổi theo thời gian nên không thể nằm trong knowledge base. ``now`` dùng để test.
    """
    now = (now or datetime.now(UTC)).astimezone(VIETNAM_TZ)
    end_of_day = now.replace(hour=23, minute=59, second=0, microsecond=0)
    remaining = max(0, int((end_of_day - now).total_seconds()) // 60)
    return {
        "timezone": "GMT+7",
        "weekday": WEEKDAYS_VI[now.weekday()],
        "date": now.strftime("%d/%m/%Y"),
        "time": now.strftime("%H:%M"),
        "minutes_until_2359_today": remaining,
        "spoken": (
            f"Bây giờ là {now.hour} giờ {now.minute} phút, {WEEKDAYS_VI[now.weekday()]} "
            f"ngày {now.day} tháng {now.month} năm {now.year}. Còn {remaining // 60} giờ "
            f"{remaining % 60} phút nữa là đến 23 giờ 59 hôm nay."
        ),
    }


def current_time_tool_schema():
    from pipecat.adapters.llm.schemas.function_schema import FunctionSchema

    return FunctionSchema(
        name=GET_CURRENT_TIME,
        description=(
            "Lấy ngày giờ hiện tại theo giờ Việt Nam và số phút còn lại đến 23 giờ 59 hôm nay. "
            "Dùng khi người dùng hỏi bây giờ là mấy giờ, hôm nay ngày gì, hoặc còn bao lâu nữa "
            "đến deadline nếu hôm nay là ngày làm lab."
        ),
        properties={},
        required=[],
    )


def make_time_handler():
    async def handler(params) -> None:
        result = get_current_time()
        logger.info("tool={} time={} {}", GET_CURRENT_TIME, result["date"], result["time"])
        await params.result_callback(result)

    return handler


def make_knowledge_handler(kb: KnowledgeBase, cfg: AgentConfig):
    async def handler(params) -> None:
        query = str(params.arguments.get("query", ""))
        result = search_knowledge(kb, cfg, query)
        logger.info(
            "tool={} query={!r} found={} top_score={}",
            SEARCH_KNOWLEDGE,
            query,
            result["found"],
            result["results"][0]["score"] if result["results"] else None,
        )
        await params.result_callback(result)

    return handler
