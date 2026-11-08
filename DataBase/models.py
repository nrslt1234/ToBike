"""Модели базы данных ToBike.

Стиль SQLAlchemy 2.0: DeclarativeBase + Mapped + mapped_column.

Связи (relationship) здесь намеренно не описаны: они ссылаются на модели,
которых пока нет (Bike, Order, OrderItem). Как только появятся —
добавим их в этих же классах.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Numeric, String, Text, func, text, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Client(Base):
    """Клиент мастерской или магазина.

    Админ — тот же клиент, но с is_admin=True: отдельная таблица под
    администраторов здесь не нужна.
    """

    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)

    surname: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(80))
    middle_name: Mapped[Optional[str]] = mapped_column(String(80))

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)

    # Только хеш (bcrypt/argon2). Никогда не храним пароль в открытом виде.
    password_hash: Mapped[str] = mapped_column(String(255))

    is_admin: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())



class ListService(Base):
    """Прайс-лист работ: одна строка — одна услуга с ценой и сроком."""

    __tablename__ = "list_services"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_list_services_price_non_negative"),
        CheckConstraint("duration_min > 0", name="ck_list_services_duration_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    title: Mapped[str] = mapped_column(String(120))
    category: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    duration_min: Mapped[int] = mapped_column(default=60)

    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<ListService {self.id} {self.title} {self.price}>"


class Part(Base):
    """Запчасть на складе."""

    __tablename__ = "parts"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_parts_price_non_negative"),
        CheckConstraint("stock_qty >= 0", name="ck_parts_stock_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    sku: Mapped[Optional[str]] = mapped_column(String(60), unique=True, index=True)

    title: Mapped[str] = mapped_column(String(120))
    brand: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    category: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    stock_qty: Mapped[int] = mapped_column(default=0)

    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    @property
    def in_stock(self) -> bool:
        return self.stock_qty > 0

    def __repr__(self) -> str:
        return f"<Part {self.id} {self.title} {self.price}>"





class Passwordcode(Base):
    __tablename__ = "password_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    code: Mapped[str] = mapped_column(String(6))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())