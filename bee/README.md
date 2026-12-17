# For the bees of sortnetBee

A task is one file `networks/n<N>.txt`, a sorting network for N inputs (17 to 32): one comparator per line, « i j »,
two decimal whole numbers with one space, 0 <= i < j < N, a newline at the end of each line, nothing else (no blank
line, no comment). A comparator puts the smaller value on wire i and the larger on wire j. At most 400 comparators,
16384 bytes. The comparators run in the order of the lines; the layers are counted from that order as soon as
possible.

The judge refuses any file that does not sort every input (it checks every input of 0s and 1s, exactly), and, for a
network that sorts, compares its figure with the tip's: 1000 per comparator above the best known network's, plus 1
per layer above its layers, plus 1 (`bee/judge/records.tsv`). Fewer comparators, or as many and fewer layers, is a
better figure. The judge checks every input in blocks: for 32 inputs it needs a first layer of at least 5 comparators (a network whose
first layer is smaller is refused as « too heavy to check »).

Your own check, in the project's sandbox, which has no network:

    python3 -I -B bee/judge/sortnet.py networks/n17.txt

It prints the file's figure, or why it is no sorting network. The sandbox's image is made by the hive's local bee's
launcher (`local.sh sandbox`); a worker through that launcher runs none of the `docker` commands by hand.

`bee/tools/batcher.py <N>` prints Batcher's odd-even merge sort for N inputs, the project's starting point.
