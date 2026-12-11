import cv2, numpy as np, mediapipe as mp, os, sys
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
k, n = [int(x) for x in sys.argv[1].split("/")]
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpt.BaseOptions(model_asset_path="/home/claude/models/selfie_multiclass.tflite"), output_confidence_masks=True))
os.makedirs("W60/seg", exist_ok=True)
for i in range(k, 2454, n):
    im = cv2.imread(f"W60/frames/f{i:04d}.jpg")
    small = cv2.resize(im, (540, 960), interpolation=cv2.INTER_AREA)
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(small, cv2.COLOR_BGR2RGB)))
    cm = r.confidence_masks
    sk = cm[2].numpy_view(); cl = cm[4].numpy_view()
    cv2.imwrite(f"W60/seg/f{i:04d}.png", np.dstack([np.clip(sk * 255, 0, 255), np.clip(cl * 255, 0, 255), np.zeros_like(sk)]).astype(np.uint8))
print("done", k)
