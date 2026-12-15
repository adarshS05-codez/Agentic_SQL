from datetime import datetime
from sqlalchemy import Integer, String, DateTime
from sqlalchemy.orm import mapped_column, Mapped, relationship
from src.database.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    import_batches = relationship("ImportBatch", back_populates="user")
    orders = relationship("Order", back_populates="user")
    anomalies = relationship("Anomaly", back_populates="user")
    investigations = relationship("Investigation", back_populates="user")
    alerts = relationship("Alert", back_populates="user")

