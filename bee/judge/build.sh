#!/bin/sh
# Build of a variant (A = the tip, B = the candidate) of sortnetBee, INSIDE the common judge's container without network.
# Run by the common judge (tools/judge/judge.py of Bee-ruche/hive): build.sh <sources> <base_tooling> <output>
#   <sources>         the variant's one code file, networks/n<N>.txt (the plug-in's SOURCES; read-only)
#   <base_tooling>    copy of the BASE's bee/judge/
#   <output>          writable folder: obj/ (the code's object) and execution (the harness)
# The code's bytes are embedded unread (.incbin of code.S): no compiler, preprocessor or shell reads them as source.
set -eu
umask 000
sources="$1"
tooling="$2"
output="$3"
most=16384   # sortnet.py's MAX_BYTES: a larger file is refused before it is embedded
set -- "$sources"/networks/n*.txt
[ "$#" -eq 1 ] && [ -f "$1" ] && [ ! -L "$1" ] || { echo "build: exactly one network file expected under networks/" >&2; exit 1; }
size=$(wc -c < "$1")
[ "$size" -le "$most" ] || { echo "build: the code file holds $size bytes, more than $most" >&2; exit 1; }
mkdir -p "$output/obj"
cp "$1" "$output/code.txt"
(cd "$output" && cc -c -Wa,-I,"$output" "$tooling/bee/judge/code.S" -o obj/sn_code.o)
cc -O2 -std=gnu99 -Wall -Wextra "$tooling/bee/judge/execution.c" "$output/obj/sn_code.o" -o "$output/execution"
rm -f "$output/code.txt"
echo "build done"
