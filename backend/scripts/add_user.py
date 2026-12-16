"""계정을 넣거나 비밀번호를 바꾼다. 계정을 만드는 화면이 없으므로 허용할 사람은 이 명령으로만 넣는다.

실행: uv run python -m scripts.add_user <아이디>      (비밀번호는 물어본다)
배포한 서버의 계정은 DATABASE_URL 을 그 서버의 DB 주소로 두고 실행한다.
"""
import getpass
import sys

from app import config
from app.domain import accounts


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        raise SystemExit(__doc__)
    login_id = sys.argv[1].strip()
    pw = getpass.getpass("비밀번호: ")
    if len(pw) < 8:
        raise SystemExit("비밀번호는 8자 이상")
    if pw != getpass.getpass("비밀번호 확인: "):
        raise SystemExit("두 비밀번호가 다름")
    where = config.SERVICE_DB.split("@")[-1] if "@" in config.SERVICE_DB else config.SERVICE_DB   # 접속 비밀번호는 보이지 않게
    accounts.set_password(login_id, pw)
    print(f"{login_id} 저장함 ({where})")


if __name__ == "__main__":
    main()
