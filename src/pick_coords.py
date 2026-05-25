import cv2
import os

MAP_PATH = os.path.join("data", "input", "harta_metro.png")

DISPLAY_SCALE = 0.45

points = []

def click_event(event, x, y, flags, param):
    global display_image, original_image, points

    if event == cv2.EVENT_LBUTTONDOWN:
        real_x = int(x / DISPLAY_SCALE)
        real_y = int(y / DISPLAY_SCALE)

        points.append((real_x, real_y))
        print(f"Coordonate reale: ({real_x}, {real_y})")

        cv2.circle(display_image, (x, y), 5, (0, 0, 255), -1)
        cv2.putText(
            display_image,
            f"{real_x},{real_y}",
            (x + 8, y - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 0, 0),
            1,
            cv2.LINE_AA
        )
        cv2.imshow("Harta Metro", display_image)


original_image = cv2.imread(MAP_PATH)

if original_image is None:
    raise FileNotFoundError(f"Nu pot încărca imaginea: {MAP_PATH}")

display_image = cv2.resize(
    original_image,
    None,
    fx=DISPLAY_SCALE,
    fy=DISPLAY_SCALE,
    interpolation=cv2.INTER_AREA
)

cv2.namedWindow("Harta Metro", cv2.WINDOW_NORMAL)
cv2.imshow("Harta Metro", display_image)
cv2.setMouseCallback("Harta Metro", click_event)

print("Click pe stații. Apasă ESC când ai terminat.")

while True:
    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break

cv2.destroyAllWindows()

print("\nLista finală de puncte:")
for p in points:
    print(p)