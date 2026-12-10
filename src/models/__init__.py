import os
from sqlalchemy import create_engine
import pymysql
from sqlalchemy.orm import sessionmaker, declarative_base


# Create a SQLAlchemy engine
# La URL se puede cambiar con la variable de entorno DATABASE_URL.
# Por defecto usa MySQL de XAMPP: usuario root, sin clave, base facturapp_25T4.
DATABASE_URL = os.getenv('DATABASE_URL', 'mysql+pymysql://root@localhost:3306/facturapp_25T4?charset=utf8mb4')
engine = create_engine(DATABASE_URL, echo=True)
connection = engine.connect()

Session = sessionmaker(bind=engine)

session = Session()

Base = declarative_base()

Base.metadata.bind = engine

