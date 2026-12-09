import sys, subprocess
import numpy as np
import cv2

src, dst = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 25

dec = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
    stdout=subprocess.PIPE)
enc = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
     "-r", str(FPS), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?",
     "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p",
     "-c:a", "copy", "-shortest", dst + ".tmp.mp4"],
    stdin=subprocess.PIPE)

fsz = W * H * 3
n = 0
# soft ellipse over the head (half-res coordinates), the head barely moves
HEAD = np.zeros((H // 2, W // 2), np.float32)
cv2.ellipse(HEAD, (315, 395), (115, 150), 0, 0, 360, 1.0, -1)
HEAD = cv2.GaussianBlur(HEAD, (0, 0), 14)
while True:
    buf = dec.stdout.read(fsz)
    if len(buf) < fsz:
        break
    bgr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    # work at half resolution for the mask
    small = cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    ycc = cv2.cvtColor(small, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    b, g, r = [small[..., i].astype(np.float32) for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1)
    skin = ((Cb > 104) & (Cb < 126) & (Cr > 132) & (Cr < 170) & (r > g) & (g > b) & (Y > 60)).astype(np.float32)
    skin *= np.clip((sat - 0.15) / 0.08, 0, 1)
    pale = np.clip((148.0 - Cr) / 8.0, 0, 1)  # face Cr ~148 -> 0, pale hands Cr ~141 -> ~0.9
    w = skin * pale
    w *= 1.0 - HEAD  # leave the face alone
    w = cv2.GaussianBlur(w, (0, 0), 3)
    w = cv2.resize(w, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    # full-res correction
    ycc_f = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    ycc_f[..., 1] += w[..., 0] * 7.5      # warmer / redder chroma
    ycc_f[..., 2] -= w[..., 0] * 2.5      # a touch less blue
    ycc_f[..., 0] *= 1.0 - 0.07 * w[..., 0]  # slightly darker, hands were brighter than face
    out = cv2.cvtColor(np.clip(ycc_f, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR)
    enc.stdin.write(out.tobytes())
    n += 1

enc.stdin.close()
enc.wait()
dec.wait()
import os
os.replace(dst + ".tmp.mp4", dst)
print("frames", n)
