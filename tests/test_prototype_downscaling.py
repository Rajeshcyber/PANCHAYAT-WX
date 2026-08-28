from backend.prototype.weather_loader import load_krishna_observations
from backend.downscaling.downscaler import downscale_weather
from typing import Any, cast


def main() -> None:
    observations = load_krishna_observations()

    panchayat = {
        "name": "Challapalli",
        "latitude": 16.15,
        "longitude": 80.95,
    }

    result = downscale_weather(
        panchayat=panchayat,
        observations=cast(Any, observations),
    )

    if hasattr(result, "model_dump"):
        output = result.model_dump()
    elif hasattr(result, "dict"):
        output = result.dict()
    else:
        output = vars(result)

    print("\nPanchayat Weather")
    print("-----------------")

    for key, value in output.items():
        print(f"{key:12}: {value}")


if __name__ == "__main__":
    main()