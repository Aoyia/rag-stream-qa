"""评估服务：加载评估集、调用检索与 RAG、计算指标。"""

import json
import os
from pathlib import Path

from app.config import get_settings
from app.models import EvalCase, EvalRunDetail, EvalSet
from app.services import rag, store


def _eval_sets_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data" / "eval" / "sets"


def _source_basename(source: str) -> str:
    if not source:
        return ""
    return os.path.basename(source.replace("\\", "/"))


def list_eval_sets() -> list[dict]:
    """列出 data/eval/sets 下的评估集（name + version）。"""
    d = _eval_sets_dir()
    if not d.is_dir():
        return []
    result = []
    for f in d.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            result.append({
                "name": data.get("name", f.stem),
                "version": data.get("version", ""),
                "file": f.name,
            })
        except Exception:
            continue
    return result


def load_eval_set(set_name: str) -> EvalSet:
    """加载评估集 JSON。set_name 为文件名（不含 .json）或完整文件名。"""
    name = set_name if set_name.endswith(".json") else f"{set_name}.json"
    path = _eval_sets_dir() / name
    if not path.is_file():
        raise FileNotFoundError(f"评估集不存在: {name}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return EvalSet(
        name=data.get("name", path.stem),
        version=data.get("version", "1"),
        description=data.get("description"),
        cases=[EvalCase(**c) for c in data.get("cases", [])],
    )


def run_evaluation(
    set_name: str,
    top_k: int | None = None,
    collection_name_override: str | None = None,
) -> tuple[dict, list[EvalRunDetail]]:
    """
    执行评估：对每条用例跑检索 + RAG，汇总指标。
    返回 (summary, details)。
    """
    ev = load_eval_set(set_name)
    k = top_k or get_settings().RETRIEVAL_TOP_K
    details: list[EvalRunDetail] = []
    hit_count = 0
    mrr_sum = 0.0
    answer_pass_count = 0

    for case in ev.cases:
        coll = collection_name_override or case.collection_name or "default"

        # 检索
        try:
            pairs = store.similarity_search_with_scores(coll, case.question, k=k)
        except AttributeError:
            docs = store.similarity_search(coll, case.question, k=k)
            pairs = [(d, None) for d in docs]

        retrieval_hit = False
        retrieval_rank: int | None = None
        for rank, (doc, _) in enumerate(pairs, start=1):
            basename = _source_basename(doc.metadata.get("source", ""))
            if basename in case.expected_sources:
                retrieval_hit = True
                if retrieval_rank is None:
                    retrieval_rank = rank
                break
        if retrieval_hit:
            hit_count += 1
        if retrieval_rank is not None:
            mrr_sum += 1.0 / retrieval_rank

        # RAG 答案
        try:
            answer, _ = rag.ask(case.question, collection_name=coll, top_k=k)
        except Exception:
            answer = ""
        hit_points = [p for p in case.expected_points if p in answer]
        answer_pass = len(hit_points) > 0
        if answer_pass:
            answer_pass_count += 1

        details.append(
            EvalRunDetail(
                case_id=case.id,
                question=case.question,
                retrieval_hit=retrieval_hit,
                retrieval_rank=retrieval_rank,
                answer_pass=answer_pass,
                hit_points=hit_points,
            )
        )

    n = len(ev.cases) or 1
    summary = {
        "hit_at_k_rate": round(hit_count / n, 4),
        "mrr": round(mrr_sum / n, 4),
        "point_pass_rate": round(answer_pass_count / n, 4),
    }
    return summary, details
