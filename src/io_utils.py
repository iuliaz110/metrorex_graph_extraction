import os
import cv2


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def load_image(image_path: str):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Imaginea nu exista: {image_path}")

    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Imaginea nu a putut fi incarcata: {image_path}")

    return image


def save_image(output_path: str, image) -> None:
    folder = os.path.dirname(output_path)
    if folder:
        ensure_dir(folder)

    success = cv2.imwrite(output_path, image)
    if not success:
        raise ValueError(f"Nu am putut salva imaginea la: {output_path}")