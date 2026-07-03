"""评估服务：加载评估集、调用检索与 RAG、计算指标。"""

import json
import os
from datetime import datetime
from pathlib import Path

from app.config import get_settings
from app.models import EvalCase, EvalRunDetail, EvalSet
from app.services import rag, store


def _eval_sets_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data" / "eval" / "sets"


def _eval_runs_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data" / "eval" / "runs"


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
        case_error: str | None = None

        # 检索
        retrieval_hit = False
        retrieval_rank: int | None = None
        try:
            try:
                pairs = store.similarity_search_with_scores(coll, case.question, k=k)
            except AttributeError:
                docs = store.similarity_search(coll, case.question, k=k)
                pairs = [(d, None) for d in docs]

            for rank, (doc, _) in enumerate(pairs, start=1):
                basename = _source_basename(doc.metadata.get("source", ""))
                if basename in case.expected_sources:
                    retrieval_hit = True
                    if retrieval_rank is None:
                        retrieval_rank = rank
                    break
        except Exception as e:
            case_error = f"检索失败: {e!s}"

        if retrieval_hit:
            hit_count += 1
        if retrieval_rank is not None:
            mrr_sum += 1.0 / retrieval_rank

        # RAG 答案
        answer = ""
        hit_points: list[str] = []
        answer_pass = False
        if case_error is None:
            try:
                answer, _ = rag.ask(case.question, collection_name=coll, top_k=k)
            except Exception as e:
                case_error = f"RAG 调用失败: {e!s}"
        if not case_error:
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
                error=case_error,
            )
        )

    n = len(ev.cases) or 1
    summary = {
        "hit_at_k_rate": round(hit_count / n, 4),
        "mrr": round(mrr_sum / n, 4),
        "point_pass_rate": round(answer_pass_count / n, 4),
    }

    # 持久化运行结果
    run_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    run_id = f"{set_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_record = {
        "run_id": run_id,
        "set_name": set_name,
        "collection_name": collection_name_override or "default",
        "top_k": k,
        "run_at": run_at,
        "total_cases": len(ev.cases),
        "summary": summary,
        "details": [d.model_dump() for d in details],
    }
    runs_dir = _eval_runs_dir()
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_file = runs_dir / f"{run_id}.json"
    run_file.write_text(json.dumps(run_record, ensure_ascii=False, indent=2), encoding="utf-8")

    return summary, details


def list_eval_runs(set_name: str | None = None) -> list[dict]:
    """列出历史评估运行（按时间倒序），可选按 set_name 过滤。"""
    d = _eval_runs_dir()
    if not d.is_dir():
        return []
    result = []
    for f in sorted(d.glob("*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if set_name and data.get("set_name") != set_name:
                continue
            result.append({
                "run_id": data.get("run_id", f.stem),
                "set_name": data.get("set_name", ""),
                "collection_name": data.get("collection_name", ""),
                "top_k": data.get("top_k"),
                "run_at": data.get("run_at", ""),
                "total_cases": data.get("total_cases", 0),
                "summary": data.get("summary", {}),
            })
        except Exception:
            continue
    return result


def get_eval_run(run_id: str) -> dict:
    """获取某次运行的完整结果。"""
    run_file = _eval_runs_dir() / f"{run_id}.json"
    if not run_file.is_file():
        raise FileNotFoundError(f"评估运行不存在: {run_id}")
    return json.loads(run_file.read_text(encoding="utf-8"))
