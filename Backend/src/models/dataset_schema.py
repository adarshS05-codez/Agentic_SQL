from datetime import datetime
from sqlalchemy import Integer, String, Float, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship
from src.database.base import Base


class DatasetSchema(Base):
    __tablename__ = "dataset_schemas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[int] = mapped_column(Integer, ForeignKey("import_batches.id"), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(100), default="General")
    domain_confidence: Mapped[float] = mapped_column(Float, default=0.5)
    physical_profile: Mapped[dict] = mapped_column(JSON, nullable=False)
    inferred_columns: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    confirmed_columns: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    clarification_needed: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="inferred")  # inferred | needs_clarification | confirmed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    import_batch = relationship("ImportBatch", back_populates="dataset_schema")
