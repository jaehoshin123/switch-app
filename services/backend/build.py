"""Vercel이 배포할 때 실행한다. DB 구조를 맞추고 콘텐츠를 넣는다."""

import os
import subprocess
import sys

from app.deploy import find_database

# 미리 보기 배포가 진짜 DB를 바꾸지 않게 한다.
if os.environ.get("VERCEL_ENV", "production") != "production":
    print("미리 보기 배포라서 DB를 건드리지 않습니다.")
elif not (url := find_database("DATABASE_URL_UNPOOLED") or find_database()):
    print("아직 DB가 없습니다. Vercel의 Storage에서 Neon을 연결한 뒤 다시 배포하세요.")
else:
    # 구조를 바꿀 때는 연결을 나눠 쓰지 않는 주소를 먼저 쓴다.
    for command in (["alembic", "upgrade", "head"], ["app.seed"]):
        subprocess.run(
            [sys.executable, "-m", *command], env={**os.environ, "DATABASE_URL": url}, check=True
        )
