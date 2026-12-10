from sqlalchemy import Column, Integer, String
from src.models import Base, session


class Categories(Base):
    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(String(255), nullable=True)
    active = Column(Integer, default=1)  # 1 for active, 0 for inactive

    def __init__(self, name, description=None):
        self.name = name
        self.description = description
    
    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}', description='{self.description}', active={self.active})>"

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'active': self.active
        }

    @staticmethod
    def get_all():
        return session.query(Categories).all()

    @staticmethod
    def get_by_id(category_id):
        return session.query(Categories).filter_by(id=category_id).first()

    @staticmethod
    def get_by_name(name):
        return session.query(Categories).filter_by(name=name).first()

    def save(self):
        session.add(self)
        session.commit()
