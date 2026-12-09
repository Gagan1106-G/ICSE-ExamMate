from openai import AsyncOpenAI

from app.database.connection import settings
from app.services.tutor_prompt import build_tutor_instructions


class TutorInputBlocked(Exception):
    """Raised when the request falls into a high-risk category for a minor audience."""


def _sensitive_categories_flagged(moderation_result) -> bool:
    categories = getattr(moderation_result, "categories", None)
    if categories is None:
        return False

    # The API's public JSON keys contain slashes and hyphens (for example,
    # "sexual/minors"), while generated SDKs may expose Python-safe aliases.
    # Support both representations rather than relying on one SDK spelling.
    sensitive_fields = (
        ("sexual/minors", "sexual_minors"),
        ("sexual", "sexual"),
        ("self-harm", "self_harm"),
        ("self-harm/intent", "self_harm_intent"),
        ("self-harm/instructions", "self_harm_instructions"),
        ("violence/graphic", "violence_graphic"),
        ("harassment/threatening", "harassment_threatening"),
        ("hate/threatening", "hate_threatening"),
        ("illicit", "illicit"),
        ("illicit/violent", "illicit_violent"),
    )
    for aliases in sensitive_fields:
        for field in aliases:
            if isinstance(categories, dict):
                value = categories.get(field, False)
            else:
                value = getattr(categories, field, False)
            if bool(value):
                return True
    return False


SAFE_FILTERED_REPLY = (
    "I’m here to help with school learning. I can’t provide that kind of content. "
    "For anything that affects your safety or wellbeing, please speak with a trusted adult."
)



async def generate_tutor_answer(
    *,
    history: list[dict[str, str]],
    message: str,
    subject: str | None,
    sources: list[dict],
    teaching_mode: str = "explain",
) -> tuple[str, str, bool]:
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("AI_PROVIDER_NOT_CONFIGURED")

    instructions = build_tutor_instructions(
        teaching_mode=teaching_mode,
        subject=subject,
        sources=sources,
    )

    client = AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        timeout=45.0,
        max_retries=1,
    )
    try:
        response_input = [
            {"role": item["role"], "content": item["content"]}
            for item in history[-10:]
        ]
        response_input.append({"role": "user", "content": message})
        # OpenAI's moderation classifier is applied before and after generation.
        # The application is intended for school-age users, so high-risk categories
        # are blocked rather than passed through to the tutor response.
        input_moderation = await client.moderations.create(
            model="omni-moderation-latest",
            input=message,
        )
        if input_moderation.results and _sensitive_categories_flagged(input_moderation.results[0]):
            raise TutorInputBlocked()

        response = await client.responses.create(
            model=settings.OPENAI_MODEL,
            instructions=instructions,
            input=response_input,
            max_output_tokens=settings.OPENAI_MAX_OUTPUT_TOKENS,
            store=False,
        )
        answer = (response.output_text or "").strip()
        if not answer:
            raise RuntimeError("The AI provider returned an empty response.")

        output_moderation = await client.moderations.create(
            model="omni-moderation-latest",
            input=answer,
        )
        if output_moderation.results and _sensitive_categories_flagged(output_moderation.results[0]):
            return SAFE_FILTERED_REPLY, settings.OPENAI_MODEL, True
        return answer, settings.OPENAI_MODEL, False
    finally:
        await client.close()
