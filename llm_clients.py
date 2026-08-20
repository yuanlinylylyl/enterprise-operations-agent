import os

from openai import OpenAI


def get_judge_client() -> OpenAI:
    if os.getenv("ZHIPU_API_KEY"):
        return OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url=os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4"),
        )
    return OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY") or "mock",
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )


def get_judge_model() -> str:
    if os.getenv("ZHIPU_API_KEY"):
        return os.getenv("JUDGE_MODEL", "glm-4-flash")
    return os.getenv("CHAT_MODEL", "deepseek-chat")
