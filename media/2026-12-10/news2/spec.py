import json
m = json.load(open("meta.json")); C = m["C"]; hi = m["hi"]; lo = m["lo"]
O = "#111"
theme = {
 "name": "комикс-поп (10.12 news2)",
 "stage": "#fff3c4",
 "pattern": "background-image:radial-gradient(rgba(255,140,0,.30) 3.2px,transparent 3.8px);background-size:24px 24px",
 "blobs": [], "font": "'Fira Sans'", "bar": O, "outline": O, "cstroke": 3, "pill_r": 10, "nohand": True,
 "up": "#2bd46a", "down": "#ff3b30",
 "col": {"ink": "#111111", "red": "#ff3b30", "mint": "#2bd46a", "yellow": "#ffd60a", "blue": "#1fa2ff",
         "pink": "#ff4fa3", "violet": "#7c4dff", "orange": "#ff8c1a"},
 "final_bg": "radial-gradient(rgba(255,255,255,.55) 4px,transparent 4.6px) 0 0/30px 30px,rgba(110,215,255,.92)",
 "css": (".gglass{background:#fff !important;backdrop-filter:none !important;-webkit-backdrop-filter:none !important;border:7px solid #111 !important;"
         "border-radius:22px !important;box-shadow:16px 16px 0 #111 !important}.ghi{display:none}"
         ".w{-webkit-text-stroke:5px #111;paint-order:stroke fill;text-shadow:9px 9px 0 #111}"
         ".photo{border:6px solid #111;border-radius:4px;box-shadow:12px 12px 0 #111}"
         ".photo .cap{font-family:'Comic Relief' !important;font-weight:700;font-size:36px}"
         ".bubble{border-color:#111;box-shadow:10px 10px 0 #111}.bubble::after{border-top-color:#111}"
         "#rays{display:none}.cbg{background-image:radial-gradient(rgba(255,70,0,.28) 4px,transparent 4.6px) !important;"
         "background-size:28px 28px !important;background-color:#ffd84d !important}"
         ".ctag{background:#ff3b30 !important;border:5px solid #111;box-shadow:6px 6px 0 #111}"
         ".tape{background:#ff3b30;color:#fff;border:5px solid #111;box-shadow:6px 6px 0 #111;font:900 42px 'Fira Sans';text-align:center;padding:6px 0}"),
}
spec = {"voice_offset": 0.25, "tail": 0.6, "subs": False, "hide": ["э-э", "э"], "theme": theme,
"cover": {"tag": "НОВОСТИ ЗА 30 СЕКУНД",
  "lines": [{"x": "ПОВЕСТКА", "y": 230, "size": 190, "box": "red", "rot": -3},
            {"x": "ХАКЕРАМ", "y": 470, "size": 180, "c": "ink", "stroke": "12px #fff"},
            {"x": "ЧЕРЕЗ БИТОК?!", "y": 690, "size": 140, "c": "ink", "stroke": "10px #fff"}],
  "photos": [{"img": "img/gavel.png", "x": 70, "y": 960, "w": 470, "rot": -7, "t": -5, "cap": "суд 🔨"},
             {"img": "img/hacker.png", "x": 540, "y": 1040, "w": 470, "rot": 6, "t": -5, "cap": "хакерам 📨"}],
  "bursts": [{"text": "?!", "x": 400, "y": 1480, "size": 300, "color": "red", "c": "#fff", "t": -5, "fs": 130}],
  "bg0": "#ffd84d", "bg1": "#ffd84d", "bg2": "#ffd84d"},
"deco": [
  {"html": "НОВОСТИ ДНЯ", "x": -88, "y": 1520, "rot": -90, "amp": 1, "bob": 0, "cls": "tape", "css": "width:340px"},
  {"e": "🪙", "x": 948, "y": 1250, "size": 110},
  {"e": "📉", "x": 950, "y": 1700, "size": 100}],
"final": {"last": 4.0, "t": 0,
  "lines": [{"y": 300, "size": 140, "words": [{"x": "ХАКЕРЫ", "c": "#fff"}, {"x": "ВЕРНУТ", "c": "#fff"}]},
            {"y": 500, "size": 210, "words": [{"x": "ДЕНЬГИ?", "c": "yellow"}]}],
  "bubbles": [{"text": "Пишите в комментариях 👇", "x": 70, "y": 820, "w": 940, "size": 60, "t": "хакеры", "tail": "br"}],
  "bursts": [{"text": "🤔", "x": 330, "y": 1170, "size": 420, "color": "yellow", "t": "думаете", "fs": 190}]},
"beats": [
 {"type": "chart", "at": "Биток", "tr": "zoom", "box": [80, 330, 1000, 1010], "candles": C, "hide_line": True,
  "reveal": {"t": "Биток", "dur": 2.6},
  "levels": [{"y": C[hi][1], "t": "сто", "text": "51 100", "color": "mint", "lx": 640},
             {"y": C[lo][2], "t": "пятисот", "text": "47 505", "color": "red", "lx": 300, "below": True}],
  "tags": [{"i": hi, "text": "ВЧЕРА", "t": "вчера", "color": "yellow", "dy": -150, "size": 44},
           {"i": lo, "text": "СЕГОДНЯ", "t": "сегодня", "color": "yellow", "dy": 140, "size": 44, "dx": -170}],
  "pointers": [{"i": hi, "t": "затащили", "color": "mint", "dir": "down", "gap": 70, "until": "слили"},
               {"i": lo, "t": "слили", "color": "red", "dir": "up", "gap": 120}],
  "bubbles": [{"text": "БИТОК · 30 мин", "x": 50, "y": 70, "size": 50, "t": "Биток", "tail": "box", "bg": "yellow"}],
  "photos": [{"img": "img/fall.png", "x": 650, "y": 60, "w": 330, "rot": 7, "t": "слили", "cap": "слили 💥"}],
  "bursts": [{"text": "БАХ!", "x": 790, "y": 880, "size": 260, "color": "red", "c": "#fff", "t": "сорока"}],
  "cam": [{"t": "Биток", "zoom": 1.0, "cx": 540, "cy": 640, "dur": 0.4}, {"t": "слили", "zoom": 1.12, "cx": 700, "cy": 800, "dur": 1.0}]},
 {"type": "kinetic", "at": "Шортистов", "tr": "up", "lines": [],
  "bubbles": [{"text": "ШОРТИСТОВ<br>ВЫСАДИЛИ!", "x": 50, "y": 120, "w": 640, "size": 84, "t": "Шортистов", "tail": "", "rot": -2},
              {"text": "ТОЛПУ<br>ВЫНЕСЛИ!", "x": 420, "y": 470, "w": 590, "size": 84, "t": "Толпу", "tail": "br", "bg": "yellow", "rot": 2}],
  "emoji": [{"e": "🐻", "x": 780, "y": 110, "size": 200, "t": "высадили"}, {"e": "🧹", "x": 90, "y": 520, "size": 200, "t": "вынесли"}],
  "bursts": [{"text": "КАК<br>ВСЕГДА", "x": 280, "y": 660, "size": 500, "color": "red", "c": "#fff", "t": "Как", "fs": 78, "n": 16}]},
 {"type": "gala", "at": "время", "tr": "slide", "top": 330, "h": 720, "w": 900, "slides": [
   {"t": "время", "source": "Binance", "date": "05.12", "title": "Защита от квантовых<br>компьютеров", "big": "$10 млн",
    "bsize": 200, "tsize": 64, "bc0": "red", "bc1": "orange", "text": "на исследования и инструменты для всей отрасли",
    "img": "img/quantum.png", "isize": 330, "itop": -260, "iright": -20, "irot": 7, "icap": "квантовый 💻"}]},
 {"type": "gala", "at": "ещё", "tr": "spin", "top": 330, "h": 720, "w": 900, "slides": [
   {"t": "ещё", "source": "Decrypt", "date": "01.12", "title": "Суд Абу-Даби:<br>повестки через биток", "big": "23 444",
    "bsize": 200, "tsize": 64, "bc0": "blue", "bc1": "violet", "text": "кошелька получили крошки биткоина с приказом суда",
    }],
  "photos": [{"img": "img/gavel.png", "x": 660, "y": 50, "w": 330, "rot": 7, "t": "суда", "cap": "суд 🔨", "until": "хакерам"},
             {"img": "img/hacker.png", "x": 650, "y": 40, "w": 340, "rot": -6, "t": "хакерам", "from": "top", "cap": "это вам 📨"}]},
 {"type": "kinetic", "at": "Но", "tr": "slide",
  "lines": [{"y": 70, "size": 250, "words": [{"x": "94%", "t": "девяносто", "c": "red"}]},
            {"y": 350, "size": 130, "words": [{"x": "ПУСТЫЕ", "t": "пустые", "c": "#fff"}]}],
  "photos": [{"img": "img/wallet.png", "x": 60, "y": 560, "w": 420, "rot": -6, "t": "процента", "cap": "пусто 🕳️"}],
  "bubbles": [{"text": "19 адресов —<br>больше $1 млрд", "x": 520, "y": 570, "w": 520, "size": 58, "t": "девятнадцати", "tail": "", "bg": "yellow"}],
  "bursts": [{"text": "$1<br>МЛРД+", "x": 650, "y": 840, "size": 340, "color": "mint", "c": "#111", "t": "миллиарда", "fs": 66}]}
]}
json.dump(spec, open("spec.json", "w"), ensure_ascii=False, indent=1)
