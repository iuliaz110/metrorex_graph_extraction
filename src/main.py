import os
import cv2
import matplotlib.pyplot as plt

from config import INPUT_IMAGE, OUTPUT_DIR, RESIZE_SCALE
from io_utils import load_image, save_image, ensure_dir
from preprocess import (
    preprocess_image,
    extract_blue_line,
    extract_red_line,
    extract_yellow_line,
    extract_green_line,
    extract_magenta_line,
    clean_mask,
    combine_line_masks,
    skeletonize,
    detect_stations_hough,
    filter_station_duplicates,
    filter_stations_by_network_proximity,
    snap_stations_to_skeleton,
    filter_snapped_duplicates,
)


def draw_stations(image, stations, circle_color=(0, 255, 0), center_color=(0, 0, 255)):
    img = image.copy()

    for (x, y, r) in stations:
        cv2.circle(img, (x, y), r, circle_color, 2)
        cv2.circle(img, (x, y), 2, center_color, -1)

    return img


def draw_snapped_points(image, stations):
    img = image.copy()

    for (x, y, r) in stations:
        cv2.circle(img, (x, y), 4, (255, 0, 0), -1)

    return img


def draw_station_connections(image, original_stations, snapped_stations):
    img = image.copy()
    count = min(len(original_stations), len(snapped_stations))

    for i in range(count):
        ox, oy, _ = original_stations[i]
        sx, sy, _ = snapped_stations[i]

        cv2.line(img, (ox, oy), (sx, sy), (255, 0, 255), 1)
        cv2.circle(img, (ox, oy), 3, (0, 255, 0), -1)
        cv2.circle(img, (sx, sy), 3, (255, 0, 0), -1)

    return img


def show_full_map_results(full_image, combined_mask, skeleton, stations_img, snapped_img, connections_img):
    full_rgb = cv2.cvtColor(full_image, cv2.COLOR_BGR2RGB)

    plt.figure(figsize=(16, 10))

    plt.subplot(2, 3, 1)
    plt.imshow(full_rgb)
    plt.title("Original Full Map")
    plt.axis("off")

    plt.subplot(2, 3, 2)
    plt.imshow(combined_mask, cmap="gray")
    plt.title("Combined Line Mask")
    plt.axis("off")

    plt.subplot(2, 3, 3)
    plt.imshow(skeleton, cmap="gray")
    plt.title("Full Skeleton")
    plt.axis("off")

    plt.subplot(2, 3, 4)
    plt.imshow(cv2.cvtColor(stations_img, cv2.COLOR_BGR2RGB))
    plt.title("Detected Stations")
    plt.axis("off")

    plt.subplot(2, 3, 5)
    plt.imshow(cv2.cvtColor(snapped_img, cv2.COLOR_BGR2RGB))
    plt.title("Snapped Stations")
    plt.axis("off")

    plt.subplot(2, 3, 6)
    plt.imshow(cv2.cvtColor(connections_img, cv2.COLOR_BGR2RGB))
    plt.title("Detection -> Snap")
    plt.axis("off")

    plt.tight_layout()
    plt.show()


def main():
    print("Pornire proiect...")
    print(f"Imagine de intrare: {INPUT_IMAGE}")

    ensure_dir(OUTPUT_DIR)

    full_image = load_image(INPUT_IMAGE)
    print("Imaginea completa a fost incarcata cu succes.")

    full_image = cv2.resize(
        full_image,
        None,
        fx=RESIZE_SCALE,
        fy=RESIZE_SCALE,
        interpolation=cv2.INTER_AREA
    )

    print("Dimensiune imagine completa:", full_image.shape)

    # 1. Preprocesare clasica
    results = preprocess_image(full_image)
    full_gray = results["gray"]

    save_image(os.path.join(OUTPUT_DIR, "01_gray_full.png"), results["gray"])
    save_image(os.path.join(OUTPUT_DIR, "02_blurred_full.png"), results["blurred"])
    save_image(os.path.join(OUTPUT_DIR, "03_binary_full.png"), results["binary"])
    save_image(os.path.join(OUTPUT_DIR, "04_edges_full.png"), results["edges"])

    # 2. Extragere linii colorate
    blue_mask = clean_mask(extract_blue_line(full_image), min_area=80)
    red_mask = clean_mask(extract_red_line(full_image), min_area=80)
    yellow_mask = clean_mask(extract_yellow_line(full_image), min_area=80)
    green_mask = clean_mask(extract_green_line(full_image), min_area=80)
    magenta_mask = clean_mask(extract_magenta_line(full_image), min_area=80)

    save_image(os.path.join(OUTPUT_DIR, "05_blue_mask_full.png"), blue_mask)
    save_image(os.path.join(OUTPUT_DIR, "06_red_mask_full.png"), red_mask)
    save_image(os.path.join(OUTPUT_DIR, "07_yellow_mask_full.png"), yellow_mask)
    save_image(os.path.join(OUTPUT_DIR, "08_green_mask_full.png"), green_mask)
    save_image(os.path.join(OUTPUT_DIR, "09_magenta_mask_full.png"), magenta_mask)

    # 3. Combinare linii
    combined_mask = combine_line_masks(
        blue_mask,
        red_mask,
        yellow_mask,
        green_mask,
        magenta_mask
    )
    save_image(os.path.join(OUTPUT_DIR, "10_combined_mask_full.png"), combined_mask)

    # 4. Skeleton
    full_skeleton = skeletonize(combined_mask)
    save_image(os.path.join(OUTPUT_DIR, "11_full_skeleton.png"), full_skeleton)

    # 5. Detectare statii cu Hough
    stations = detect_stations_hough(full_gray)

    # 6. Filtrare duplicate
    stations = filter_station_duplicates(stations, min_dist=12)

    # 7. Păstrează doar stațiile aproape de rețea
    stations = filter_stations_by_network_proximity(
        stations,
        full_skeleton,
        max_dist=8
    )

    print("Stations detected on full map:", len(stations))

    stations_img = draw_stations(full_image, stations)
    save_image(os.path.join(OUTPUT_DIR, "12_detected_stations_full.png"), stations_img)

    # 8. Snap pe rețea
    snapped_stations = snap_stations_to_skeleton(
        stations,
        full_skeleton,
        max_snap_dist=12
    )

    # 9. Eliminare duplicate după snap
    snapped_stations = filter_snapped_duplicates(snapped_stations, min_dist=12)

    print("Stations snapped to network:", len(snapped_stations))

    snapped_img = draw_snapped_points(full_image, snapped_stations)
    save_image(os.path.join(OUTPUT_DIR, "13_snapped_stations_full.png"), snapped_img)

    # 10. Desen conexiuni detecție -> snap
    connections_img = draw_station_connections(
        full_image,
        stations,
        snapped_stations
    )
    save_image(os.path.join(OUTPUT_DIR, "14_station_snap_connections_full.png"), connections_img)

    print(f"Toate rezultatele au fost salvate in: {OUTPUT_DIR}")

    show_full_map_results(
        full_image,
        combined_mask,
        full_skeleton,
        stations_img,
        snapped_img,
        connections_img
    )

    print("Gata.")


if __name__ == "__main__":
    main()