import json
import math
import urllib.parse
import urllib.request

def calculate_distance_meters(lat1, lon1, lat2, lon2):
    """
    Calculates distance between two GPS points using Haversine formula.
    Returns distance in meters.
    """

    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None

    lat1 = float(lat1)
    lon1 = float(lon1)
    lat2 = float(lat2)
    lon2 = float(lon2)

    earth_radius = 6371000  # meters

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)

    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius * c


def is_inside_geofence(original_lat, original_lon, current_lat, current_lon, max_distance=25):
    """
    Checks if worker is within allowed distance from original complaint location.
    Default allowed distance = 25 meters.
    """

    distance = calculate_distance_meters(
        original_lat,
        original_lon,
        current_lat,
        current_lon
    )

    if distance is None:
        return False, None

    return distance <= max_distance, round(distance, 2)


def geocode_area_to_coords(area_name):
    """
    Try to resolve an area or ward name to GPS coordinates.
    Returns (latitude, longitude) or (None, None).
    """

    area_name = (area_name or "").strip()
    if not area_name:
        return None, None

    query = f"{area_name}, Bengaluru, Karnataka, India"
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
        "q": query,
        "format": "jsonv2",
        "limit": 1
    })

    request_obj = urllib.request.Request(
        url,
        headers={"User-Agent": "Smart-Environment/1.0 (geocoding)"}
    )

    with urllib.request.urlopen(request_obj, timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))

    if not payload:
        return None, None

    first = payload[0]
    try:
        return float(first.get("lat")), float(first.get("lon"))
    except (TypeError, ValueError):
        return None, None