import numpy as np

def haversine_distance(lat, lon, center_lat, center_lon):

    lat, lon, center_lat, center_lon = map(
        np.radians,
        [lat, lon, center_lat, center_lon]
    )

    dlat = lat - center_lat
    dlon = lon - center_lon

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat)
        * np.cos(center_lat)
        * np.sin(dlon / 2) ** 2
    )

    return 6371 * 2 * np.arcsin(
        np.sqrt(np.clip(a, 0, 1))
    )


def generate_features(data):

    df = data.copy()

    # ===== Географические признаки =====

    df['distance_to_center'] = haversine_distance(
        df['latitude'],
        df['longitude'],
        55.7520,
        37.6175
    )

    # ===== Этажность =====

    df['relative_floor'] = (
        df['floor'] /
        df['floors_total'].replace(0, np.nan)
    )

    df['is_first_floor'] = (
        df['floor'] == 1
    ).astype(int)

    df['is_last_floor'] = (
        df['floor'] == df['floors_total']
    ).astype(int)

    df['floors_above'] = (
        df['floors_total'] - df['floor']
    )

    # ===== Характеристики площади =====

    df['living_area_ratio'] = (
        df['living_area'] /
        df['total_area'].replace(0, np.nan)
    )

    df['kitchen_area_ratio'] = (
        df['kitchen_area'] /
        df['total_area'].replace(0, np.nan)
    )

    df['area_per_room'] = (
        df['total_area'] /
        df['rooms'].replace(0, np.nan)
    )

    df['non_living_area'] = (
        df['total_area'] - df['living_area']
    )

    df['apartment_volume'] = (
        df['total_area'] * df['ceiling_height']
    )

    # ===== Характеристики здания =====

    df['flats_per_floor'] = (
        df['flats_count'] /
        df['floors_total'].replace(0, np.nan)
    )

    # ===== Индикаторы пропусков =====

    df['kitchen_area_missing'] = (
        df['kitchen_area'].isna().astype(int)
    )

    df['living_area_missing'] = (
        df['living_area'].isna().astype(int)
    )

    return df.replace([np.inf, -np.inf], np.nan)
