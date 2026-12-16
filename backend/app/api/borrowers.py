"""차주 검색·목록·조회."""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app import config
from app.api.deps import found, user
from app.domain import audit, borrower, evidence, graph, history
from app.domain.accounts import Account
from app.report.pdf import make_pdf

router = APIRouter(prefix="/api", dependencies=[Depends(user)])


@router.get("/search")
def search(q: str = ""):
    return borrower.search(q)


@router.get("/borrowers")
def targets(status: str = "all", metric: str = "", sort: str = "status", page: int = 1, size: int = 10):
    return borrower.targets(status, metric, sort, page, size)


@router.get("/borrowers/{join_sn}")
def detail(join_sn: str, u: Account = Depends(user)):
    d = found(borrower.detail(join_sn))
    audit.record("web", "차주 조회", join_sn, u.id)
    return d


@router.get("/borrowers/{join_sn}/graph")
def links(join_sn: str, depth: int = config.MAX_DEPTH):
    return found(graph.graph(join_sn, depth))


@router.get("/borrowers/{join_sn}/evidence/{key}")
def metric_evidence(join_sn: str, key: str):
    return found(evidence.evidence(join_sn, key))


@router.get("/borrowers/{join_sn}/history")
def accident_history(join_sn: str, years: int = Query(config.HISTORY_YEARS, ge=0, le=30)):
    """years=0 이면 자료 전체 기간."""
    return found(history.recent(join_sn, years))


@router.get("/borrowers/{join_sn}/report.pdf")
def report(join_sn: str, u: Account = Depends(user)):
    path, fname = found(make_pdf(join_sn, viewer=u.login_id))
    audit.record("web", "PDF 리포트", join_sn, u.id)
    return FileResponse(path, media_type="application/pdf", filename=fname)
