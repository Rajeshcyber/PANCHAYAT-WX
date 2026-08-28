export interface LocationSelection {
  state: string;
  district: string;
  mandal: string;
  panchayat: string;
}

export interface Coordinates {
  latitude: number;
  longitude: number;
}

export interface WeatherResult {
  panchayat: string;
  latitude: number;
  longitude: number;
  temperature: number;
  rainfall: number;
  humidity: number;
  wind_speed: number;
  method: string;
  source: string;
}
