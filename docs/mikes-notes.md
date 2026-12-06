- Wake on lan node - takes an mac address (or an IP?) and sends a magic packet
- Object/face detection node (backlog, 2026-12-06) - snapshot -> detect -> list of boxes, using cnadler86's
  mp_esp_dl_models (MicroPython binding for Espressif's ESP-DL: face detect/recognise, pedestrian, cat, COCO,
  ImageNet; MIT). Not on the ESP32-CAM: ESP-DL's framework builds for classic ESP32, but its pre-trained models
  ship only for the S3 and P4 (esp-dl @ 1fedcc4a, models/*/models/{s3,p4}), and mp_esp_dl_models' CI builds only
  ESP32-S3 images (@ 4d88448f, incl. Freenove ESP32-S3 CAM and XIAO ESP32S3). Needs an S3 camera board, a
  ThingStudio board definition for it, and a combined camera + espdl + jpeg firmware built from source.
