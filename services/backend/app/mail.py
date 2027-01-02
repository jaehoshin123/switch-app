"""이메일 보내기"""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import settings

log = logging.getLogger("uvicorn.error")


def send(to: str, subject: str, body: str) -> None:
    """응답을 보낸 뒤 뒤에서 실행한다. 실패해도 화면에는 알리지 않고 로그에만 남긴다."""
    message = EmailMessage()
    message["From"] = settings.mail_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_user:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        # 받는 사람 주소가 로그에 남지 않게 오류 종류만 적는다.
        log.error("메일을 보내지 못했습니다: %s", type(error).__name__)
