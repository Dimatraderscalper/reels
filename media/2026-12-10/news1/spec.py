import json
m=json.load(open("meta.json")); C=m["C"]; hi=m["hi"]; lo=m["lo"]
spec={"voice_offset":0.25,"tail":0.4,"subs":False,
"hide":["э"],
"cover":{"tag":"3 НОВОСТИ ЗА 30 СЕКУНД","lines":[{"x":"БИТОК ВНИЗ","y":280,"size":170,"box":"pink"},{"x":"А ХАКЕРАМ","y":520,"size":170,"c":"ink","stroke":True},{"x":"ПОВЕСТКИ?","y":740,"size":170,"c":"ink","stroke":True}],
 "emoji":[{"e":"📨","x":380,"y":980,"size":260}],"bg0":"#ffe3c8","bg1":"#d8f5ff","bg2":"#f2d9ff"},
"final":{"last":4.7,"t":0,"lines":[{"y":380,"size":130,"words":[{"x":"ХАКЕРЫ"},{"x":"ВЕРНУТ","grad":1}]},{"y":560,"size":150,"words":[{"x":"ДЕНЬГИ?","grad":1}]}],
 "card":{"text":"Пишите в комментариях 👇","y":860},"emoji":[{"e":"🤔","x":400,"y":1000,"size":200}]},
"beats":[
 {"type":"chart","at":"Биток","tr":"zoom","box":[70,340,1010,1010],"candles":C,"hide_line":True,
  "reveal":{"t":"Биток","dur":4.6},
  "levels":[{"y":C[hi][1],"t":"сто","text":"51 100","color":"mint","lx":600},{"y":C[lo][2],"t":"пятисот","text":"47 505","color":"red","lx":600,"below":True}],
  "pointers":[{"i":hi,"t":"пятьдесят","color":"mint","dir":"down","gap":80,"until":"сегодня"},{"i":lo,"t":"слили","color":"red","dir":"up","gap":110}],
  "icons":[{"i":hi,"e":"🚀","t":"затащили","size":110,"dy":-120,"until":"сегодня"},{"i":lo,"e":"💥","t":"сорока","size":120,"dy":130}],
  "cam":[{"t":"Биток","zoom":1.0,"cx":540,"cy":640,"dur":0.4},{"t":"слили","zoom":1.22,"i":lo,"dur":1.0}]},
 {"type":"kinetic","at":"Шортистов","tr":"up",
  "lines":[{"y":300,"size":150,"words":[{"x":"ШОРТИСТОВ","t":"Шортистов","mk":"yellow"}]},{"y":470,"size":150,"words":[{"x":"ВЫСАДИЛИ!","t":"высадили","grad":True}]},{"y":700,"size":120,"words":[{"x":"ТОЛПУ","t":"Толпу"},{"x":"ВЫНЕСЛИ","t":"вынесли","mk":"pink"}]}],
  "emoji":[{"e":"🐻","x":120,"y":900,"size":220,"t":"высадили"},{"e":"💸","x":640,"y":880,"size":220,"t":"вынесли"}],
  "stamp":{"text":"КАК ВСЕГДА","t":"Как","y":940,"size":110,"color":"red"}},
 {"type":"gala","at":"время","tr":"slide","top":230,"h":700,"w":920,"slides":[
   {"t":"время","source":"Binance","date":"05.12","title":"Программа защиты от квантовых компьютеров","big":"$10\u00a0млн","bsize":190,"tsize":66,"bc0":"mint","bc1":"blue","text":"на исследования и инструменты для всей отрасли","emo":"🛡️"},
   {"t":"квантовых","source":"Binance","date":"05.12","title":"Кому достанутся деньги","tsize":74,"text":"разработчикам Bitcoin Core, Ethereum и других сетей","emo":"👨‍💻","esize":170}]},
 {"type":"gala","at":"ещё","tr":"zoom","top":230,"h":700,"w":920,"slides":[
   {"t":"ещё","source":"Decrypt","date":"01.12","title":"Суд Абу-Даби: повестки через биток","big":"23\u00a0444","bsize":190,"tsize":62,"bc0":"red","bc1":"pink","text":"кошелька получили крошки биткоина с ссылкой на приказ. Всё стоило около $5\u00a0800","emo":"⚖️"},
   {"t":"девяносто","source":"CoinDesk","date":"01.12","title":"Кошельков уже пустые","big":"94%","bsize":210,"tsize":66,"bc0":"orange","bc1":"red","text":"деньги остались лишь на 19 адресах — около $1,1\u00a0млрд","emo":"🕳️"}]}
]}
json.dump(spec,open("spec.json","w"),ensure_ascii=False)
