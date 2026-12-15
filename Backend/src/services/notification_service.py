import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
from src.config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def send_anomaly_alert_email(
    to_email: str,
    subject: str,
    metric_name: str,
    observed: float,
    expected: float,
    severity: str,
    description: str,
) -> bool:
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.info(f"[Notification Simulated] To: {to_email} | Severity: {severity} | {subject}")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[{severity.upper()} ALERT] {subject}"
        msg["From"] = settings.FROM_EMAIL or settings.SMTP_USER
        msg["To"] = to_email

        body = f"""
Anomaly Alert Notification

Metric: {metric_name}
Severity: {severity}
Observed Value: {observed}
Expected Value: {expected}

Details:
{description}

Please check your Cereon dashboard to investigate further.
        """
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)

        logger.info(f"Anomaly alert email successfully sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email alert: {str(e)}")
        return False

