import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter

import pandas as pd
from catboost import CatBoostRegressor
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, ConfigDict, Field, model_validator

from services.ml_service.feature_utils import generate_features


EXAMPLE = {
    "user_id": 1,
    "floor": 5,
    "is_apartment": 0,
    "kitchen_area": 10.0,
    "living_area": 32.0,
    "rooms": 2,
    "total_area": 54.0,
    "build_year": 2005,
    "building_type_int": 4,
    "latitude": 55.75,
    "longitude": 37.61,
    "ceiling_height": 2.7,
    "flats_count": 120,
    "floors_total": 12,
    "has_elevator": 1,
}

PREDICTIONS = Counter("apartment_predictions", "Успешные прогнозы стоимости")
INFERENCE_TIME = Histogram(
    "apartment_inference_seconds", "Время обработки моделью в секундах",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2),
)
PRICE = Histogram(
    "apartment_predicted_price_rubles", "Оценка стоимости в рублях",
    buckets=(5e6, 10e6, 15e6, 25e6, 50e6, 100e6, 200e6),
)


class ApartmentRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False,
        json_schema_extra={"examples": [EXAMPLE]},
    )

    user_id: int = Field(ge=1)
    floor: int = Field(ge=1)
    is_apartment: int = Field(ge=0, le=1)
    kitchen_area: float | None = Field(ge=0)
    living_area: float | None = Field(ge=0)
    rooms: int = Field(ge=0)
    total_area: float = Field(gt=0)
    build_year: int = Field(ge=1)
    building_type_int: int = Field(ge=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    ceiling_height: float = Field(gt=0)
    flats_count: int = Field(ge=1)
    floors_total: int = Field(ge=1)
    has_elevator: int = Field(ge=0, le=1)

    @model_validator(mode="after")
    def check_apartment(self):
        if self.floor > self.floors_total:
            raise ValueError("Этаж квартиры выше этажности дома")
        for area in (self.kitchen_area, self.living_area):
            if area is not None and area > self.total_area:
                raise ValueError("Площадь кухни или жилой части больше общей площади")
        return self


class Prediction(BaseModel):
    user_id: int
    prediction: float


class PredictionHandler:
    def __init__(self, path):
        self.model = CatBoostRegressor()
        self.model.load_model(str(path))

    def predict(self, apartment: ApartmentRequest):
        values = apartment.model_dump(exclude={"user_id"})
        values["building_type_int"] = str(values["building_type_int"])
        for column in ("kitchen_area", "living_area"):
            if values[column] is None:
                values[column] = float("nan")
        features = generate_features(pd.DataFrame([values]))
        features = features[self.model.feature_names_]
        price = float(self.model.predict(features, thread_count=2)[0])
        return Prediction(user_id=apartment.user_id, prediction=round(price, 2))


@asynccontextmanager
async def lifespan(app: FastAPI):
    default_path = Path(__file__).resolve().parents[1] / "models/apartment_price.cbm"
    app.state.handler = PredictionHandler(os.getenv("MODEL_PATH", str(default_path)))
    yield


app = FastAPI(title="Оценка стоимости квартиры", lifespan=lifespan)
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    # Возвращаем сообщение и имя поля, даже если исходное число нельзя записать в JSON.
    details = []
    for item in error.errors():
        details.append({"loc": item["loc"], "msg": item["msg"], "type": item["type"]})
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=Prediction)
def predict(apartment: ApartmentRequest, request: Request):
    started = perf_counter()
    result = request.app.state.handler.predict(apartment)
    INFERENCE_TIME.observe(perf_counter() - started)
    PRICE.observe(result.prediction)
    PREDICTIONS.inc()
    return result
