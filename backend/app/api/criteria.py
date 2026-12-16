"""기준표: 조회, 변경 미리보기, 적용."""
from fastapi import APIRouter, Body, Depends, HTTPException

from app.api.deps import user
from app.domain import criteria
from app.domain.accounts import Account
from app.domain.status import stats

router = APIRouter(prefix="/api/criteria", dependencies=[Depends(user)])


def _merge(change):
    try:
        return criteria.merge(change)
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))


@router.get("")
def current():
    return stats()


@router.post("/preview")
def preview(b: dict = Body(...)):
    """기준값을 저장하지 않고 바꿨을 때의 인원만 계산한다."""
    return {"before": stats(), "after": stats(_merge(b))}


@router.put("")
def save(b: dict = Body(...), u: Account = Depends(user)):
    criteria.save(_merge(b), u.id)
    return stats()
