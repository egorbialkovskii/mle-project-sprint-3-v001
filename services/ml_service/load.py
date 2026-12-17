import argparse
import json
import random
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=180)
    args = parser.parse_args()
    random.seed(42)
    results = {}

    for index in range(args.requests):
        rooms = random.randint(1, 4)
        apartment = {
            "user_id": index + 1,
            "floor": random.randint(1, 12),
            "is_apartment": 0,
            "kitchen_area": 9.0,
            "living_area": rooms * 13.0,
            "rooms": rooms,
            "total_area": rooms * 19.0 + 15.0,
            "build_year": random.randint(1965, 2022),
            "building_type_int": random.randint(0, 6),
            "latitude": random.uniform(55.60, 55.90),
            "longitude": random.uniform(37.40, 37.85),
            "ceiling_height": 2.7,
            "flats_count": 120,
            "floors_total": 12,
            "has_elevator": 1,
        }
        # Ошибочные запросы тоже должны быть видны на дашборде.
        if index % 20 == 0:
            apartment["floor"] = 20
        request = Request(
            args.url.rstrip("/") + "/predict",
            data=json.dumps(apartment).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=5) as response:
                status = response.status
        except HTTPError as error:
            status = error.code
        results[status] = results.get(status, 0) + 1
        time.sleep(random.uniform(0.1, 0.4) if index % 60 < 40 else 0.6)

    print("Ответы по HTTP-статусам:", results)


if __name__ == "__main__":
    main()
