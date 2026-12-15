from datetime import datetime
from sqlalchemy import Integer, String, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship
from src.database.base import Base


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    anomaly_id: Mapped[int] = mapped_column(Integer, ForeignKey("anomalies.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    collected_evidence: Mapped[dict] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=True)
    recommendations: Mapped[list] = mapped_column(JSON, nullable=True)
    investigation_status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    anomaly = relationship("Anomaly", back_populates="investigations")
    user = relationship("User", back_populates="investigations")

