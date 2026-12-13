from app import llm
from app.matching import MatchResult


def judge_results(
    results: list[MatchResult],
    api_key: str,
    model: str,
    fallback_model: str | None = None,
) -> list[MatchResult]:
    judged = []
    for result in results:
        if result.status != "partial" or not result.evidence:
            judged.append(result)
            continue
        candidates = [model]
        if fallback_model and fallback_model != model:
            candidates.append(fallback_model)
        verdict = None
        for candidate in candidates:
            try:
                verdict = llm.judge_partial(
                    result.text, result.evidence, api_key, candidate
                )
                break
            except llm.LLMError:
                continue
        if verdict is None:
            judged.append(result)
            continue
        if verdict["verdict"] == "covered":
            judged.append(
                MatchResult(
                    text=result.text,
                    status="covered",
                    evidence=verdict["evidence_quote"] or result.evidence,
                )
            )
        elif verdict["verdict"] == "gap":
            judged.append(
                MatchResult(text=result.text, status="gap", missing=result.missing)
            )
        else:
            judged.append(result)
    return judged
