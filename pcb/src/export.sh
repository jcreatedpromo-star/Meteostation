#!/bin/bash
# Выгрузка производственных файлов: export.sh routed.kicad_pcb outdir
set -e
S=/tmp/claude-0/-home-claude/4c703747-a9b0-5d18-9e63-c9c3185763b4/scratchpad
B=$1; O=$2
rm -rf $O; mkdir -p $O/gerber $O/img
cp $B $O/meteo-board.kicad_pcb
cd $O
kicad-cli pcb export gerbers -o gerber/ --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts --no-x2 --no-netlist --subtract-soldermask --use-drill-file-origin meteo-board.kicad_pcb 2>&1 | tail -1
kicad-cli pcb export drill -o gerber/ --format excellon --drill-origin absolute --excellon-separate-th meteo-board.kicad_pcb 2>&1 | tail -1
kicad-cli pcb export pos -o meteo-board-pos.csv --format csv --units mm --side both meteo-board.kicad_pcb 2>&1 | tail -1
(cd gerber && zip -q ../meteo-board-gerber.zip *)
python3 $S/eth/bom.py meteo-board.kicad_pcb meteo-board-bom.csv
kicad-cli pcb export svg -o img/front.svg --layers F.Cu,F.SilkS,Edge.Cuts --exclude-drawing-sheet --page-size-mode 2 meteo-board.kicad_pcb >/dev/null
kicad-cli pcb export svg -o img/back.svg --layers B.Cu,B.SilkS,Edge.Cuts --mirror --exclude-drawing-sheet --page-size-mode 2 meteo-board.kicad_pcb >/dev/null
$S/ev/bin/python -c "
import cairosvg
for n in ['front','back']:
    cairosvg.svg2png(url='img/%s.svg'%n, write_to='img/%s.png'%n, output_width=1000, background_color='white')
"
ls -la . gerber img
