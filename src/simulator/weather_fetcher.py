"""Weather and holiday data fetcher with mock mode."""

import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd
import requests

from ..utils.config import get_config
from ..utils.logger import get_logger
from ..utils.storage import S3StorageClient

logger = get_logger(__name__)


class WeatherFetcher:
    """Fetches weather and holiday data with mock fallback."""

    def __init__(self):
        """Initialize weather fetcher."""
        self.config = get_config()
        self.s3_client = S3StorageClient()

        self.use_mock = not bool(self.config.openweather_api_key)
        if self.use_mock:
            logger.info("No API keys provided, using mock weather data")
        else:
            logger.info("Using real API for weather data")

    def _generate_mock_weather(self, date: datetime, location: str) -> Dict:
        """
        Generate deterministic mock weather data.

        Args:
            date: Date for weather data
            location: Location name

        Returns:
            Weather data dictionary
        """
        # Use date and location for deterministic randomness
        random.seed(f"{date.isoformat()}-{location}")

        # Seasonal temperature patterns
        month = date.month
        if month in [12, 1, 2]:  # Winter
            base_temp = random.uniform(-5, 10)
        elif month in [3, 4, 5]:  # Spring
            base_temp = random.uniform(10, 20)
        elif month in [6, 7, 8]:  # Summer
            base_temp = random.uniform(20, 35)
        else:  # Fall
            base_temp = random.uniform(5, 20)

        return {
            "date": date.isoformat(),
            "location": location,
            "temperature": round(base_temp, 1),
            "feels_like": round(base_temp + random.uniform(-2, 2), 1),
            "humidity": random.randint(30, 90),
            "precipitation": round(random.uniform(0, 20) if random.random() < 0.3 else 0, 1),
            "condition": random.choice(
                ["Clear", "Cloudy", "Rain", "Snow"] if month in [12, 1, 2]
                else ["Clear", "Cloudy", "Rain", "Partly Cloudy"]
            ),
            "wind_speed": round(random.uniform(0, 30), 1)
        }

    def _fetch_real_weather(self, date: datetime, location: str) -> Dict:
        """
        Fetch real weather data from API.

        Args:
            date: Date for weather data
            location: Location name

        Returns:
            Weather data dictionary
        """
        try:
            # OpenWeather API call (example)
            api_key = self.config.openweather_api_key
            url = f"https://api.openweathermap.org/data/2.5/weather"
            params = {
                "q": location,
                "appid": api_key,
                "units": "metric"
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            return {
                "date": date.isoformat(),
                "location": location,
                "temperature": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "precipitation": data.get("rain", {}).get("1h", 0),
                "condition": data["weather"][0]["main"],
                "wind_speed": data["wind"]["speed"]
            }
        except Exception as e:
            logger.warning(f"Failed to fetch real weather for {location}: {e}")
            return self._generate_mock_weather(date, location)

    def fetch_weather(
        self,
        start_date: datetime,
        end_date: datetime,
        locations: List[str]
    ) -> pd.DataFrame:
        """
        Fetch weather data for date range and locations.

        Args:
            start_date: Start date
            end_date: End date
            locations: List of location names

        Returns:
            DataFrame with weather data
        """
        logger.info(
            f"Fetching weather data from {start_date.date()} to {end_date.date()} "
            f"for {len(locations)} locations"
        )

        weather_data = []
        current_date = start_date

        while current_date <= end_date:
            for location in locations:
                if self.use_mock:
                    weather = self._generate_mock_weather(current_date, location)
                else:
                    weather = self._fetch_real_weather(current_date, location)

                weather_data.append(weather)

            current_date += timedelta(days=1)

        df = pd.DataFrame(weather_data)
        logger.info(f"Fetched {len(df)} weather records")

        # Save to S3
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        key = f"raw/weather/{date_str}.parquet"
        self.s3_client.upload_parquet(df, key)

        return df

    def _generate_mock_holidays(self, year: int) -> List[Dict]:
        """
        Generate deterministic mock holiday data.

        Args:
            year: Year for holidays

        Returns:
            List of holiday dictionaries
        """
        # Common US holidays
        holidays = [
            {"date": f"{year}-01-01", "name": "New Year's Day", "type": "public"},
            {"date": f"{year}-07-04", "name": "Independence Day", "type": "public"},
            {"date": f"{year}-12-25", "name": "Christmas Day", "type": "public"},
            {"date": f"{year}-11-23", "name": "Thanksgiving", "type": "public"},  # Approximate
            {"date": f"{year}-02-14", "name": "Valentine's Day", "type": "observance"},
            {"date": f"{year}-10-31", "name": "Halloween", "type": "observance"},
            {"date": f"{year}-11-24", "name": "Black Friday", "type": "shopping"},
            {"date": f"{year}-12-26", "name": "Boxing Day", "type": "shopping"},
        ]

        return holidays

    def fetch_holidays(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """
        Fetch holiday data for date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with holiday data
        """
        logger.info(f"Fetching holidays from {start_date.date()} to {end_date.date()}")

        years = range(start_date.year, end_date.year + 1)
        all_holidays = []

        for year in years:
            holidays = self._generate_mock_holidays(year)
            all_holidays.extend(holidays)

        df = pd.DataFrame(all_holidays)
        df["date"] = pd.to_datetime(df["date"])

        # Filter to date range
        df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]

        logger.info(f"Fetched {len(df)} holidays")

        # Save to S3
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        key = f"raw/holidays/{date_str}.parquet"
        self.s3_client.upload_parquet(df, key)

        return df

    def run_scheduled_fetch(self) -> None:
        """Run scheduled weather and holiday data fetch."""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=90)

        # Fetch weather for all configured locations
        from ..utils.config import load_yaml_config
        yaml_config = load_yaml_config()
        stores = yaml_config.get("stores", [])
        locations = list(set([store.get("location", "New York") for store in stores]))

        weather_df = self.fetch_weather(start_date, end_date, locations)
        logger.info(f"Stored {len(weather_df)} weather records")

        holidays_df = self.fetch_holidays(start_date, end_date)
        logger.info(f"Stored {len(holidays_df)} holiday records")


def main():
    """CLI entry point for weather fetcher."""
    import argparse

    parser = argparse.ArgumentParser(description="Weather & Holiday Data Fetcher")
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help="Number of days of historical data to fetch"
    )

    args = parser.parse_args()

    fetcher = WeatherFetcher()
    fetcher.run_scheduled_fetch()


if __name__ == "__main__":
    main()
