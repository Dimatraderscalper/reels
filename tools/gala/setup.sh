#!/bin/sh
# Окружение для «Гала».
# mediapipe 0.10.21 под Python 3.12: в этой версии модели (рука, поза, силуэт человека) лежат внутри пакета.
# Новые версии качают модели с storage.googleapis.com, а этот домен из рабочей среды закрыт.
set -e
VENV=${GALA_VENV:-/home/claude/mp312}
if [ ! -x "$VENV/bin/python" ]; then
  pip install --break-system-packages -q uv
  uv venv -q -p 3.12 "$VENV"
fi
VIRTUAL_ENV="$VENV" uv pip install -q "mediapipe==0.10.21" opencv-python-headless numpy pillow scipy
"$VENV/bin/python" -c "import mediapipe as mp; mp.solutions.hands.Hands().close(); print('gala env ok', mp.__version__)"
# карточки рисует Chrome через Playwright (системный python3)
python3 -c "import playwright" 2>/dev/null || pip install --break-system-packages -q playwright
