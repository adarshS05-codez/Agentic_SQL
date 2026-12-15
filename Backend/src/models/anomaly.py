from datetime import datetime
from decimal import Decimal
from sqlalchemy import Integer, String, DateTime, Numeric, Text, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship
from src.database.base import Base


class Anomaly(Base):
    __tablename__ = "anomalies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    import_batch_id: Mapped[int] = mapped_column(Integer, ForeignKey("import_batches.id"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False)
    observed_value: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    expected_value: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    deviation_percentage: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)  # Low / Medium / High
    description: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="anomalies")
    import_batch = relationship("ImportBatch", back_populates="anomalies")
    investigations = relationship("Investigation", back_populates="anomaly")
    alerts = relationship("Alert", back_populates="anomaly")

