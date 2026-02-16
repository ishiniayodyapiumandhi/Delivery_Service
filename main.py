from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException
from typing import Annotated
from enum import Enum

import models
from database import SessionLocal, engine

app = FastAPI(title="Delivery Service - Driver Module")


def _ensure_driver_schema() -> None:
    try:
        models.Base.metadata.create_all(bind=engine)
    except Exception:
        pass


_ensure_driver_schema()


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "Request error"
    return JSONResponse(status_code=exc.status_code, content={"message": message})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"message": "Bad request"})


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    return JSONResponse(status_code=400, content={"message": "Duplicate driver"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"message": "Internal server error"})


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


class DeliveryStatus(str, Enum):
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In_Progress"
    DELIVERED = "Delivered"
    FAILED = "Failed"


class DriverCreate(BaseModel):
    name: str
    contact: str


class DriverOut(BaseModel):
    driver_id: int
    name: str
    contact: str


class DeliveryCreate(BaseModel):
    driver_id: int
    package_id: int
    delivery_status: DeliveryStatus


class DeliveryUpdate(BaseModel):
    delivery_status: DeliveryStatus


class DeliveryOut(BaseModel):
    delivery_id: int
    driver_id: int
    package_id: int
    delivery_status: str


class DeliveryRouteCreate(BaseModel):
    delivery_id: int
    route_details: str
    estimated_time: str


class DeliveryRouteOut(BaseModel):
    route_id: int
    delivery_id: int
    route_details: str
    estimated_time: str


@app.post("/drivers", status_code=status.HTTP_201_CREATED)
async def create_driver(driver: DriverCreate, db: db_dependency):
    db_driver = models.Driver(name=driver.name, contact=driver.contact)
    db.add(db_driver)
    try:
        db.commit()
        db.refresh(db_driver)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Driver created successfully", "driver_id": db_driver.driver_id}


@app.get("/drivers", response_model=list[DriverOut], status_code=status.HTTP_200_OK)
async def get_all_drivers(db: db_dependency):
    return db.query(models.Driver).all()


@app.get("/drivers/{driver_id}", response_model=DriverOut, status_code=status.HTTP_200_OK)
async def get_driver_by_id(driver_id: int, db: db_dependency):
    driver = db.query(models.Driver).filter(models.Driver.driver_id == driver_id).first()
    if driver is None:
        raise HTTPException(status_code=404, detail="Driver not found")
    return driver


@app.delete("/drivers/{driver_id}", status_code=status.HTTP_200_OK)
async def delete_driver(driver_id: int, db: db_dependency):
    driver = db.query(models.Driver).filter(models.Driver.driver_id == driver_id).first()
    if driver is None:
        raise HTTPException(status_code=404, detail="Driver not found")
    db.delete(driver)
    db.commit()
    return {"message": "Driver deleted successfully"}

@app.put("/drivers/{driver_id}", status_code=status.HTTP_200_OK)
async def update_driver(driver_id: int, driver_update: DriverCreate, db: db_dependency):
    driver = db.query(models.Driver).filter(models.Driver.driver_id == driver_id).first()
    if driver is None:
        raise HTTPException(status_code=404, detail="Driver not found")
    driver.name = driver_update.name
    driver.contact = driver_update.contact
    try:
        db.commit()
        db.refresh(driver)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Driver updated successfully", "driver_id": driver.driver_id}


@app.post("/deliveries", status_code=status.HTTP_201_CREATED)
async def create_delivery(delivery: DeliveryCreate, db: db_dependency):
    db_delivery = models.Delivery(
        driver_id=delivery.driver_id,
        package_id=delivery.package_id,
        delivery_status=delivery.delivery_status,
    )
    db.add(db_delivery)
    try:
        db.commit()
        db.refresh(db_delivery)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Delivery created successfully", "delivery_id": db_delivery.delivery_id}


@app.get("/deliveries", response_model=list[DeliveryOut], status_code=status.HTTP_200_OK)
async def get_all_deliveries(db: db_dependency):
    return db.query(models.Delivery).all()


@app.get("/deliveries/{delivery_id}", response_model=DeliveryOut, status_code=status.HTTP_200_OK)
async def get_delivery_by_id(delivery_id: int, db: db_dependency):
    delivery = (
        db.query(models.Delivery)
        .filter(models.Delivery.delivery_id == delivery_id)
        .first()
    )
    if delivery is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return delivery


@app.put("/deliveries/{delivery_id}", status_code=status.HTTP_200_OK)
async def update_delivery(
    delivery_id: int, delivery_update: DeliveryCreate, db: db_dependency
):
    delivery = (
        db.query(models.Delivery)
        .filter(models.Delivery.delivery_id == delivery_id)
        .first()
    )
    if delivery is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    delivery.driver_id = delivery_update.driver_id
    delivery.package_id = delivery_update.package_id
    delivery.delivery_status = delivery_update.delivery_status
    try:
        db.commit()
        db.refresh(delivery)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Delivery updated successfully", "delivery_id": delivery.delivery_id}


@app.delete("/deliveries/{delivery_id}", status_code=status.HTTP_200_OK)
async def delete_delivery(delivery_id: int, db: db_dependency):
    delivery = (
        db.query(models.Delivery)
        .filter(models.Delivery.delivery_id == delivery_id)
        .first()
    )
    if delivery is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    db.delete(delivery)
    db.commit()
    return {"message": "Delivery deleted successfully"}


@app.post("/delivery-routes", status_code=status.HTTP_201_CREATED)
async def create_delivery_route(route: DeliveryRouteCreate, db: db_dependency):
    db_route = models.Delivery_Route(
        delivery_id=route.delivery_id,
        route_details=route.route_details,
        estimated_time=route.estimated_time,
    )
    db.add(db_route)
    try:
        db.commit()
        db.refresh(db_route)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Delivery route created successfully", "route_id": db_route.route_id}


@app.get("/delivery-routes", response_model=list[DeliveryRouteOut], status_code=status.HTTP_200_OK)
async def get_all_delivery_routes(db: db_dependency):
    return db.query(models.Delivery_Route).all()


@app.get("/delivery-routes/{route_id}", response_model=DeliveryRouteOut, status_code=status.HTTP_200_OK)
async def get_delivery_route_by_id(route_id: int, db: db_dependency):
    route = (
        db.query(models.Delivery_Route)
        .filter(models.Delivery_Route.route_id == route_id)
        .first()
    )
    if route is None:
        raise HTTPException(status_code=404, detail="Delivery route not found")
    return route


@app.put("/delivery-routes/{route_id}", status_code=status.HTTP_200_OK)
async def update_delivery_route(
    route_id: int, route_update: DeliveryRouteCreate, db: db_dependency
):
    route = (
        db.query(models.Delivery_Route)
        .filter(models.Delivery_Route.route_id == route_id)
        .first()
    )
    if route is None:
        raise HTTPException(status_code=404, detail="Delivery route not found")
    route.delivery_id = route_update.delivery_id
    route.route_details = route_update.route_details
    route.estimated_time = route_update.estimated_time
    try:
        db.commit()
        db.refresh(route)
    except IntegrityError:
        db.rollback()
        raise
    return {"message": "Delivery route updated successfully", "route_id": route.route_id}


@app.delete("/delivery-routes/{route_id}", status_code=status.HTTP_200_OK)
async def delete_delivery_route(route_id: int, db: db_dependency):
    route = (
        db.query(models.Delivery_Route)
        .filter(models.Delivery_Route.route_id == route_id)
        .first()
    )
    if route is None:
        raise HTTPException(status_code=404, detail="Delivery route not found")
    db.delete(route)
    db.commit()
    return {"message": "Delivery route deleted successfully"}
