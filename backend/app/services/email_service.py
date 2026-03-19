from __future__ import annotations

from email.message import EmailMessage
import smtplib

from fastapi import HTTPException, status

from app.core.config import Settings
from app.core.enums import OtpPurpose


class EmailService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send_otp_email(
        self,
        *,
        recipient: str,
        code: str,
        purpose: OtpPurpose,
        expires_in_seconds: int,
    ) -> None:
        print(f"🔥 EMAIL DEBUG: send_otp_email called for {recipient} with code {code}")
        print(f"🔥 EMAIL DEBUG: otp_email_enabled = {self.settings.otp_email_enabled}")
        print(f"🔥 EMAIL DEBUG: expose_test_otps = {self.settings.expose_test_otps}")
        print(f"🔥 EMAIL DEBUG: _is_email_configured = {self._is_email_configured()}")
        
        # In development mode with EXPOSE_TEST_OTPS=true, we can skip actual email sending
        if self.settings.expose_test_otps and not self._is_email_configured():
            print(f"📧 [DEV MODE] OTP Email for {recipient}: {code}")
            print(f"   Purpose: {purpose.value}")
            print(f"   Expires in: {expires_in_seconds // 60} minutes")
            return

        if not self.settings.otp_email_enabled:
            print(f"🔥 EMAIL DEBUG: Email disabled, returning early")
            return

        if not self._is_email_configured():
            print(f"🔥 EMAIL DEBUG: Email not configured, raising exception")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="OTP email delivery is not configured",
            )

        print(f"🔥 EMAIL DEBUG: Attempting to send actual email")
        message = EmailMessage()
        message["Subject"] = f"{self.settings.app_name} verification code"
        message["From"] = self._from_header()
        message["To"] = recipient
        message.set_content(self._build_plain_text_body(code, purpose, expires_in_seconds))

        try:
            if self.settings.smtp_use_ssl:
                with smtplib.SMTP_SSL(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as server:
                    self._login_if_needed(server)
                    server.send_message(message)
            else:
                with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as server:
                    server.ehlo()
                    if self.settings.smtp_use_tls:
                        server.starttls()
                        server.ehlo()
                    self._login_if_needed(server)
                    server.send_message(message)
            print(f"✅ OTP email sent successfully to {recipient}")
        except smtplib.SMTPException as exc:
            print(f"❌ SMTP Error: {exc}")
            if self.settings.expose_test_otps:
                print(f"📧 [FALLBACK] OTP for {recipient}: {code}")
                return
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to send OTP email: {exc}",
            ) from exc
        except OSError as exc:
            print(f"❌ Connection Error: {exc}")
            if self.settings.expose_test_otps:
                print(f"📧 [FALLBACK] OTP for {recipient}: {code}")
                return
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"SMTP connection failed: {exc}",
            ) from exc

    def _login_if_needed(self, server: smtplib.SMTP) -> None:
        if self.settings.smtp_username and self.settings.smtp_password:
            server.login(self.settings.smtp_username, self.settings.smtp_password)

    def _is_email_configured(self) -> bool:
        return bool(self.settings.smtp_host and self.settings.email_from_address)

    def _from_header(self) -> str:
        if self.settings.email_from_address is None:
            return self.settings.email_from_name
        return f"{self.settings.email_from_name} <{self.settings.email_from_address}>"

    def send_booking_confirmation_email(
        self,
        *,
        recipient: str,
        booking_id: str,
        movie_title: str,
        show_time: str,
        seats: list[str],
        total_amount: float,
    ) -> None:
        """Send booking confirmation email."""
        if not self.settings.otp_email_enabled:
            return

        if not self._is_email_configured():
            if self.settings.expose_test_otps:
                print(f"📧 [DEV MODE] Booking confirmation for {recipient}")
                print(f"   Booking ID: {booking_id}")
                print(f"   Movie: {movie_title}")
                print(f"   Seats: {', '.join(seats)}")
                return
            return

        message = EmailMessage()
        message["Subject"] = f"Booking Confirmed - {movie_title}"
        message["From"] = self._from_header()
        message["To"] = recipient
        message.set_content(self._build_booking_confirmation_body(
            booking_id, movie_title, show_time, seats, total_amount
        ))

        try:
            if self.settings.smtp_use_ssl:
                with smtplib.SMTP_SSL(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as server:
                    self._login_if_needed(server)
                    server.send_message(message)
            else:
                with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=10) as server:
                    server.ehlo()
                    if self.settings.smtp_use_tls:
                        server.starttls()
                        server.ehlo()
                    self._login_if_needed(server)
                    server.send_message(message)
            print(f"✅ Booking confirmation email sent to {recipient}")
        except (smtplib.SMTPException, OSError) as exc:
            print(f"❌ Failed to send booking confirmation email: {exc}")
            # Don't raise exception for booking confirmations, just log the error

    def _build_booking_confirmation_body(
        self,
        booking_id: str,
        movie_title: str,
        show_time: str,
        seats: list[str],
        total_amount: float,
    ) -> str:
        return (
            f"🎬 Your booking has been confirmed!\n\n"
            f"Booking ID: {booking_id}\n"
            f"Movie: {movie_title}\n"
            f"Show Time: {show_time}\n"
            f"Seats: {', '.join(seats)}\n"
            f"Total Amount: ₹{total_amount:.2f}\n\n"
            f"Please arrive 15 minutes before the show time.\n"
            f"Show this email at the theater for entry.\n\n"
            f"Thank you for choosing BookDistrict!\n"
        )

    def _build_plain_text_body(
        self,
        code: str,
        purpose: OtpPurpose,
        expires_in_seconds: int,
    ) -> str:
        purpose_text = "login" if purpose is OtpPurpose.LOGIN else "registration"
        minutes = max(1, expires_in_seconds // 60)
        return (
            f"Your BOOKDISTRICT OTP for {purpose_text} is {code}.\n\n"
            f"It expires in {minutes} minute(s).\n"
            "If you did not request this code, you can ignore this email.\n"
        )
