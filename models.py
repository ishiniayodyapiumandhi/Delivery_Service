from sqlalchemy import Column, Integer, String
from database import Base


class Driver(Base):
    __tablename__ = "driver"

    driver_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    contact = Column(String(20), nullable=False)

class Delivery(Base):
    __tablename__ = "delivery"

    delivery_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    driver_id = Column(Integer, nullable=False)
    package_id = Column(Integer, nullable=False)
    delivery_status = Column(String(20), nullable=False)

class Delivery_Route (Base):
    __tablename__ = "delivery_route"

    route_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    delivery_id = Column(Integer, nullable=False)
    route_details = Column(String(255), nullable=False)
    estimated_time = Column(String(20), nullable=False)
