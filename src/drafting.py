"""Shared outbound writing and quality checks for live runs and paired evaluations."""

import re


def copy_issue(draft, source):
    """Screen the complete draft before spending a critic call."""
    if len(draft.split()) > 75:
        return "Over 75 words"
    sentences = [
        " ".join(part.casefold().split()).strip(".!?")
        for part in re.split(r"(?<=[.!?])\s+", draft.strip())
    ]
    if len(sentences) != len(set(sentences)):
        return "Repeated sentence"
    if draft.count("?") != 1:
        return "Expected one question"
    if re.search(
        r"\b(implement\w*|introduc\w*|adopt\w*|install\w*|build\w*)\b[^.!?]{0,65}\bportal\b",
        draft,
        re.IGNORECASE,
    ) and re.search(
        r"\b(mychart|portal|online|electronic\w*)\b", source, re.IGNORECASE
    ):
        return "Check existing digital option before recommending a portal"
    if re.search(
        r"\b(current workflow|requires? (?:all )?(?:patients|students)|must (?:print|mail|fax))\b",
        draft,
        re.IGNORECASE,
    ):
        return "Verify whether this path is mandatory"
    return ""


def write_review(c, rid, p, a, quote, context, role):
    from . import models

    w = models.ask(
        c,
        rid,
        models.Copy,
        "Write one sentence per field, 55 words total or fewer. Open with a specific option on the organization's page. Never claim it is required or infer a problem. Ask exactly one neutral question about routing or follow-up. Offer a concrete example without recommending a system. No invented results.",
        {
            "organization": a["company"],
            "evidence": quote,
            "context": context,
            "role": role,
        },
    )
    draft = f"{w.opening} {w.question} {w.offer}"
    issue = copy_issue(draft, p.text)
    if issue or not w.question.endswith("?"):
        return draft, issue or "Weak copy", False
    q = models.ask(
        c,
        rid,
        models.QA,
        "Reject invented facts, unsupported pain, sales buzzwords, role mismatch or a vague next step. Treat the quote as one possible route. Reject implied requirements, assumptions about internal handling, and unsolicited software recommendations. Only the quote and context are evidence.",
        {"evidence": quote, "context": context, "role": role, "draft": draft},
    )
    return draft, q.reason, q.supported
