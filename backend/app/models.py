"""Model SQLAlchemy (tabel database)."""

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    notification_date = Column(Date, nullable=False)
    message_type = Column(String(50), nullable=False)  # 'morning_briefing', 'evening_evaluation', 'payday'
    status = Column(String(20), nullable=False, default="sent")  # 'sent', 'failed'
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("notification_date", "message_type", name="uq_date_message_type"),
    )


class ScheduleTask(Base):
    __tablename__ = "schedules_tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    item_type = Column(String(20), nullable=False, default="task")  # 'event', 'task'
    scheduled_date = Column(Date, nullable=False)
    scheduled_time = Column(Time, nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # 'pending', 'done', 'skipped', 'rescheduled'
    reschedule_count = Column(Integer, default=0)
    original_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    category_type = Column(String(20), nullable=False)  # 'income', 'expense', 'savings'

    transactions = relationship("Transaction", back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    transaction_date = Column(Date, nullable=False)
    expense_type = Column(String(30), nullable=False, default="one_time")  # 'one_time', 'fixed_recurring', 'installment'
    tenor_total = Column(Integer, nullable=True)
    tenor_current = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    category = relationship("Category", back_populates="transactions")


class Wishlist(Base):
    __tablename__ = "wishlist"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    estimated_price = Column(Numeric(12, 2), nullable=False)
    priority = Column(String(50), nullable=False, default="Prioritas Menengah")
    status = Column(String(20), nullable=False, default="pending")  # 'pending', 'purchased', 'cancelled'
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class VaultAccount(Base):
    __tablename__ = "vault_accounts"

    id = Column(Integer, primary_key=True, index=True)
    account_category = Column(String(100), nullable=False)  # 'Google', 'Social Media', etc.
    account_name = Column(String(255), nullable=False)
    identifier = Column(String(255), nullable=False)  # identifier utama (email/username/no HP)
    encrypted_password = Column(Text, nullable=False)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    identifiers = relationship(
        "VaultIdentifier",
        back_populates="account",
        cascade="all, delete-orphan",
        order_by="VaultIdentifier.id",
    )


class VaultIdentifier(Base):
    """Identifier tambahan untuk akun: satu akun bisa login pakai no HP ATAU email, satu password."""

    __tablename__ = "vault_identifiers"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("vault_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    value = Column(String(255), nullable=False)

    account = relationship("VaultAccount", back_populates="identifiers")


class AppUser(Base):
    __tablename__ = "app_users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
