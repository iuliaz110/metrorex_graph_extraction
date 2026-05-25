import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "..", "data")
INPUT_IMAGE = os.path.join(DATA_DIR, "input", "harta_metro.png")
OUTPUT_DIR = os.path.join(DATA_DIR, "output")

GAUSSIAN_KERNEL = (5, 5)
CANNY_THRESHOLD_1 = 50
CANNY_THRESHOLD_2 = 150
BINARY_THRESHOLD = 180

RESIZE_SCALE = 0.5