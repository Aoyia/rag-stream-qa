"""评估 API：列出评估集、执行评估运行、历史查询。"""

from fastapi import APIRouter, HTTPException, Query

from app.models import EvalRunRequest, EvalRunResponse
from app.services import eval_service

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.get("/sets")
def list_sets():
    """列出 data/eval/sets 下的评估集。"""
    try:
        items = eval_service.list_eval_sets()
        return {"sets": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/run", response_model=EvalRunResponse)
def run_eval(body: EvalRunRequest):
    """执行评估：对指定评估集跑检索 + RAG，返回汇总指标与每条明细。"""
    try:
        summary, details = eval_service.run_evaluation(
            set_name=body.set_name,
            top_k=body.top_k,
            collection_name_override=body.collection_name,
        )
        return EvalRunResponse(
            set_name=body.set_name,
            total_cases=len(details),
            summary=summary,
            details=details,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/runs")
def list_runs(set_name: str | None = Query(default=None, description="按评估集名称过滤")):
    """列出历史评估运行（按时间倒序）。"""
    try:
        items = eval_service.list_eval_runs(set_name=set_name)
        return {"runs": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    """获取某次评估运行的完整结果。"""
    try:
        return eval_service.get_eval_run(run_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
