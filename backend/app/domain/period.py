"""기준월과 지표 기간. 월은 'YYYYMM' 문자열로 다룬다."""
from app import config
from app.data import db


def ym_fmt(s):
    return f"{s[:4]}-{s[4:]}" if s and len(s) == 6 else (s or "")


def ym_add(ym, months):
    n = int(ym[:4]) * 12 + int(ym[4:]) - 1 + months
    return f"{n // 12}{n % 12 + 1:02d}"


def base_ym():
    """기준월 = 자료에 들어 있는 마지막 사고월."""
    return db.data_range()[1]


def window():
    """지표 기간 (시작월, 끝월)."""
    return ym_add(base_ym(), -12 * config.WINDOW_YEARS + 1), base_ym()


def window_dict():
    return dict(zip(("start", "end"), window()))
