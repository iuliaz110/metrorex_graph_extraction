import cv2
import numpy as np

from config import (
    GAUSSIAN_KERNEL,
    CANNY_THRESHOLD_1,
    CANNY_THRESHOLD_2,
    BINARY_THRESHOLD,
)


# ===================== BASIC PREPROCESS =====================

def to_grayscale(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def blur_image(gray_image):
    return cv2.GaussianBlur(gray_image, GAUSSIAN_KERNEL, 0)


def threshold_image(gray_image):
    _, binary = cv2.threshold(
        gray_image,
        BINARY_THRESHOLD,
        255,
        cv2.THRESH_BINARY_INV
    )
    return binary


def detect_edges(gray_image):
    return cv2.Canny(gray_image, CANNY_THRESHOLD_1, CANNY_THRESHOLD_2)


def preprocess_image(image):
    gray = to_grayscale(image)
    blurred = blur_image(gray)
    binary = threshold_image(blurred)
    edges = detect_edges(blurred)

    return {
        "gray": gray,
        "blurred": blurred,
        "binary": binary,
        "edges": edges,
    }


# ===================== COLOR EXTRACTION =====================

def extract_blue_line(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lower_blue = np.array([95, 80, 80])
    upper_blue = np.array([140, 255, 255])
    return cv2.inRange(hsv, lower_blue, upper_blue)


def extract_red_line(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    lower_red1 = np.array([0, 80, 80])
    upper_red1 = np.array([10, 255, 255])

    lower_red2 = np.array([170, 80, 80])
    upper_red2 = np.array([180, 255, 255])

    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)

    return cv2.bitwise_or(mask1, mask2)


def extract_yellow_line(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lower_yellow = np.array([18, 80, 80])
    upper_yellow = np.array([38, 255, 255])
    return cv2.inRange(hsv, lower_yellow, upper_yellow)


def extract_green_line(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lower_green = np.array([35, 50, 50])
    upper_green = np.array([95, 255, 255])
    return cv2.inRange(hsv, lower_green, upper_green)


def extract_magenta_line(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lower_magenta = np.array([135, 40, 40])
    upper_magenta = np.array([175, 255, 255])
    return cv2.inRange(hsv, lower_magenta, upper_magenta)


# ===================== MASK CLEANING =====================

def remove_small_components(mask, min_area=40):
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask,
        connectivity=8
    )

    cleaned = np.zeros_like(mask)

    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        if area >= min_area:
            cleaned[labels == i] = 255

    return cleaned


def clean_mask(mask, min_area=40):
    kernel = np.ones((3, 3), np.uint8)

    dilated = cv2.dilate(mask, kernel, iterations=1)

    closed = cv2.morphologyEx(
        dilated,
        cv2.MORPH_CLOSE,
        np.ones((5, 5), np.uint8)
    )

    cleaned = remove_small_components(closed, min_area=min_area)
    return cleaned


def combine_line_masks(*masks):
    combined = np.zeros_like(masks[0])

    for mask in masks:
        combined = cv2.bitwise_or(combined, mask)

    return combined


# ===================== SKELETON =====================

def skeletonize(mask):
    skeleton = np.zeros(mask.shape, np.uint8)
    element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))

    temp = mask.copy()

    while True:
        eroded = cv2.erode(temp, element)
        opened = cv2.dilate(eroded, element)
        temp2 = cv2.subtract(temp, opened)
        skeleton = cv2.bitwise_or(skeleton, temp2)
        temp = eroded.copy()

        if cv2.countNonZero(temp) == 0:
            break

    return skeleton


# ===================== STATION DETECTION =====================

def detect_stations_hough(gray):
    gray_blur = cv2.GaussianBlur(gray, (9, 9), 2)

    circles = cv2.HoughCircles(
        gray_blur,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=30,
        param1=100,
        param2=20,
        minRadius=6,
        maxRadius=11
    )

    stations = []

    if circles is not None:
        circles = np.round(circles[0, :]).astype("int")
        for (x, y, r) in circles:
            stations.append((x, y, r))

    return stations


# ===================== NETWORK PROXIMITY FILTER =====================

def build_distance_transform_from_skeleton(skeleton):
    binary = (skeleton > 0).astype(np.uint8)
    inv = 1 - binary
    dist = cv2.distanceTransform(inv, cv2.DIST_L2, 3)
    return dist


def filter_stations_by_network_proximity(stations, skeleton, max_dist=8):
    dist_map = build_distance_transform_from_skeleton(skeleton)
    h, w = dist_map.shape

    filtered = []

    for x, y, r in stations:
        if 0 <= x < w and 0 <= y < h:
            if dist_map[y, x] <= max_dist:
                filtered.append((x, y, r))

    return filtered


# ===================== SNAP TO NETWORK =====================

def snap_stations_to_skeleton(stations, skeleton, max_snap_dist=12):
    binary = (skeleton > 0).astype(np.uint8)
    h, w = binary.shape

    snapped = []

    for x, y, r in stations:
        x0 = max(0, x - max_snap_dist)
        x1 = min(w, x + max_snap_dist + 1)
        y0 = max(0, y - max_snap_dist)
        y1 = min(h, y + max_snap_dist + 1)

        region = binary[y0:y1, x0:x1]
        ry, rx = np.where(region > 0)

        if len(rx) == 0:
            continue

        best_dist = float("inf")
        best_point = None

        for lx, ly in zip(rx, ry):
            sx = x0 + lx
            sy = y0 + ly
            d = ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5

            if d < best_dist:
                best_dist = d
                best_point = (sx, sy)

        if best_point is not None and best_dist <= max_snap_dist:
            snapped.append((best_point[0], best_point[1], r))

    return snapped


# ===================== DUPLICATE FILTERS =====================

def filter_station_duplicates(stations, min_dist=12):
    filtered = []

    for station in stations:
        x, y, r = station
        too_close = False

        for fx, fy, fr in filtered:
            dist = ((x - fx) ** 2 + (y - fy) ** 2) ** 0.5
            if dist < min_dist:
                too_close = True
                break

        if not too_close:
            filtered.append(station)

    return filtered


def filter_snapped_duplicates(stations, min_dist=12):
    filtered = []

    for station in stations:
        x, y, r = station
        too_close = False

        for fx, fy, fr in filtered:
            dist = ((x - fx) ** 2 + (y - fy) ** 2) ** 0.5
            if dist < min_dist:
                too_close = True
                break

        if not too_close:
            filtered.append(station)

    return filtered