# Исходники 3D-визуализации

Сцена three.js 0.160.0: корпус v2 (STL из OpenSCAD), плата с текстурами из слоёв KiCad, упрощённые модели модулей.

1. `openscad -D 'which="base"' -o models/base.stl asm_parts.scad` (и `lid`, `dome`): детали корпуса в собранном положении.
2. `python3 stl2bin.py models/*.stl`, затем `base64 -w0 x.bin.stl > x.stl.b64.txt`: сцена читает STL как base64-текст.
3. Слои KiCad в SVG (`kicad-cli pcb export svg -l F.Cu,Edge.Cuts --black-and-white --page-size-mode 2 ...`, так же B.Cu, F/B.Mask, F/B.Silkscreen, Edge.Cuts), затем `tex.py`: текстуры платы. `boardjson.py плата.kicad_pcb models/board.json` выгружает положения деталей и отверстий для сцены.
4. `page.html` + `scene.js` открыть через локальный HTTP-сервер; `shoot.mjs` снимает виды (`?shot&view=iso&mode=open`), `sheet.py` собирает листы.
5. Веб-интерфейс: `webui/index.html` — страница из `esphome/components/web_server/server_index_v3.h` (распакованный gzip). `python3 webui/mock.py 8080` отдаёт её и поток `/events` с примерными значениями (`--alarm` — перегрев), `node webui/webshot.mjs http://127.0.0.1:8080/ out.png 1280 900 light` снимает страницу; значки берутся из npm-пакета `@iconify-json/mdi`.
