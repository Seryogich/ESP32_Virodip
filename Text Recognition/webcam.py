import cv2
import urllib.request
import numpy as np
import pytesseract
import requests

# Set the path to your Tesseract executable
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# IP address
url = 'http://192.168.1.5/cam-hi.jpg'
server_url = "https://virodip.click/parkings/7/entering"

# Window size
cv2.namedWindow("ESP32-CAM Live Stream", cv2.WINDOW_NORMAL)
cv2.resizeWindow("ESP32-CAM Live Stream", 800, 600)

last_recognized_plate = ""

while True:
    img_resp = urllib.request.urlopen(url)
    imgnp = np.array(bytearray(img_resp.read()), dtype=np.uint8)
    frame = cv2.imdecode(imgnp, -1)

    # Preprocessing
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    equalized = cv2.equalizeHist(gray)
    blurred = cv2.GaussianBlur(equalized, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    plate = None
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        aspect_ratio = w / float(h)
        if 2 < aspect_ratio < 6 and w > 80 and h > 15:
            plate = gray[y:y+h, x:x+w]
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            break

    text = ""
    if plate is not None:
        _, plate = cv2.threshold(plate, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        config = '--psm 8 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -c tessedit_do_invert=1'
        text = pytesseract.image_to_string(plate, config=config).strip()

        if text and len(text) >= 6 and text != last_recognized_plate:
            last_recognized_plate = text
            print("Збережений номер:", last_recognized_plate)

            # JSON payload
            payload = {
                "license_plate": last_recognized_plate
            }

            # POST only here!
            try:
                response = requests.post(server_url, json=payload, timeout=3)
                print("POST статус:", response.status_code)
                print("Відповідь сервера:", response.text)
            except requests.exceptions.RequestException as e:
                print("Помилка POST:", e)

    # Display
    cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("ESP32-CAM Live Stream", frame)

    if plate is not None:
        cv2.imshow("Plate", plate)
        cv2.waitKey(1)

    print("Extracted Text:", text)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

cv2.destroyAllWindows()
