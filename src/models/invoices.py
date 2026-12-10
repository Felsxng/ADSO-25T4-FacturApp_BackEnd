from datetime import datetime
from sqlalchemy import Column, Integer, Float, Boolean, DateTime, ForeignKey, func
from src.models import Base, session


class Invoices(Base):
    """Encabezado de la factura."""
    __tablename__ = 'invoices'

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey('clients.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)  # vendedor (SELLER)
    date = Column(DateTime, nullable=False)
    total = Column(Float, default=0)
    completed = Column(Boolean, default=False)  # True = completada, ya no admite cambios
    active = Column(Integer, default=1)         # 1 activa, 0 cancelada

    def __init__(self, client_id, user_id):
        # los demás campos los asigna el servidor
        self.client_id = client_id
        self.user_id = user_id
        self.date = datetime.now().replace(microsecond=0)
        self.total = 0.0
        self.completed = False
        self.active = 1

    def __repr__(self):
        return f"<Invoice(id={self.id}, client_id={self.client_id}, user_id={self.user_id}, total={self.total}, completed={self.completed}, active={self.active})>"

    def to_dict(self):
        return {
            'id': self.id,
            'client_id': self.client_id,
            'user_id': self.user_id,
            'date': self.date.isoformat(),
            'total': self.total,
            'completed': self.completed,
            'active': self.active
        }

    @staticmethod
    def get_paginated(page, per_page):
        total_invoices = session.query(func.count(Invoices.id)).scalar()
        invoices = session.query(Invoices).order_by(Invoices.id).offset((page - 1) * per_page).limit(per_page).all()
        return invoices, total_invoices

    @staticmethod
    def get_by_id(invoice_id):
        return session.query(Invoices).filter_by(id=invoice_id).first()

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()
