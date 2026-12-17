"""sortnetBee's plug-in for the hive's common judge (docs/common-judge.md of Bee-ruche/hive).

A candidate is one file of data, networks/n<N>.txt: a sorting network for N inputs (N from 17 to 32), one comparator
« i j » per line. Nothing of it runs. The common judge copies that file (SOURCES, set from the task's option
« network ») into its build container, where the base's build script (bee/judge/build.sh) embeds its bytes, unread,
into the base's harness (bee/judge/code.S, an .incbin; bee/judge/execution.c): the harness writes those bytes back as
its output, in every mode. This plug-in, read from the base and run by the judge on the host, reads them from the
frozen outputs and figures the network with bee/judge/sortnet.py: whole-number arithmetic, an exact check that the
network sorts every 0-1 input, then its comparators and its layers.

The figure, excess (lower is better): 1000 * (comparators - the record's) + (layers - the record's) + 1, the record
being the one bee/judge/records.tsv holds for the case. 0 or less: the network beats the record (fewer comparators,
or as many and fewer layers). The figure is exact (EXACT, docs/common-judge.md, "Exact figures"): the same whole
number at every repetition, or the judge stops; the hive keeps the candidate's value (value_excess) and the tip's
(base_excess). Any network that sorts and is strictly better than the tip's is a step: a task's goal names the
excess to reach, with sure_excess (the candidate's excess below the tip's).

What the judge refuses: a file that is not a sorting network of its case (sortnet.Bad: a line out of the format, a
wire out of range, too many comparators, an input left unsorted, too heavy to check), with the reason in the
verifier's own words. What is a failure to judge (the tip's side): the tip's own file for the task is not one.
"""

import hashlib
import importlib.util
import os

from inputs import Input, perturb
from reading import JudgeError, Refusal

HERE = os.path.dirname(os.path.abspath(__file__))


def _sortnet():
    """sortnet.py, beside this file in the base (the judge reads the plug-in from the base, never from a candidate)."""
    spec = importlib.util.spec_from_file_location("sortnet_bee_verifier", os.path.join(HERE, "sortnet.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sortnet = _sortnet()
OUTPUT = "c"   # the harness's folder: c/<input>, the file's bytes, for every input, in every mode


class Project:
    NAME = "sortnet"
    PACKAGES = []
    TOOLING = ["bee/judge"]
    BASE_HEADERS = []
    BUILD = "bee/judge/build.sh"
    PREFIXES = ("sn_",)
    ALLOWED = ()
    SIDES = ("f",)
    SCENARIOS = {"echo": "f"}
    INSTRUCTIONS = ()
    METRICS = [("excess", "lower", "1000 per comparator above the record, 1 per layer above it, plus 1 (0 or less beats it)")]
    EXACT = ("excess",)   # a whole number computed from the file's bytes alone: the same at every run
    METHOD = {"excess": ("bee/judge/sortnet.py on the file's bytes as the harness gives them back: the network must sort "
                         "every 0-1 input (checked exactly); then 1000 * (comparators - the record's) + (layers - the "
                         "record's) + 1, the record being the one of bee/judge/records.tsv")}

    def __init__(self, options):
        network = options.pop("network", None)
        if options:
            raise JudgeError("unknown options: " + ", ".join(sorted(options)))
        self.figures, self.verified = {}, {}
        # The plug-in always loads: the hive also loads it to make the judge's image (with the options of one task, or
        # none), and a task whose network is wrong, or has no record, must not stop the image for every task. What makes
        # a task unusable is said when it is judged (need_network, from corpus(): a failure to judge, code 2, never an
        # acceptance), never here.
        self.n = self.path = self.record = None
        self.SOURCES, self.REQUIRED_SOURCES, self.VERIFICATION = [], [], {}
        self.unusable = "the task names no network (its option network, n<N>)"
        if network is None:
            return
        try:
            self.n, self.path = sortnet.network_path(network)
        except sortnet.Bad as why:
            self.unusable = f"the task's option network: {why}"
            return
        self.SOURCES, self.REQUIRED_SOURCES = [self.path], [self.path]
        try:
            table = sortnet.records(os.path.join(HERE, "records.tsv"))
        except (OSError, ValueError) as why:
            self.unusable = f"bee/judge/records.tsv: {why}"
            return
        if self.n not in table:
            self.unusable = f"bee/judge/records.tsv holds no record for {self.n} inputs"
            return
        self.record, self.unusable = table[self.n], None
        self.VERIFICATION = {"network": f"n{self.n}", "record_size": self.record[0], "record_depth": self.record[1]}
        # self.figures: sha256 of a file's bytes -> its excess (or the Bad it raised);
        # self.verified: "A", "B" -> sha256 of the bytes each gave in verification.

    def need_network(self):
        if self.unusable is not None:
            raise JudgeError(self.unusable)

    # -------------------------------------------------------------- inputs (the harness ignores what they hold)

    def corpus(self, tooling):
        self.need_network()
        return [("k000", b"sortnet")]

    def verification(self, rng, corpus):
        return [Input("f", name, data, len(data)) for name, data in corpus + [("k001", rng.randbytes(8))]]

    def repetition(self, rng, corpus):
        return [Input("f", name, data, len(data)) for name, data in perturb(rng, corpus)]

    def instructions(self, rng, corpus, prefix):
        return []

    # -------------------------------------------------------------- the figure

    def excess(self, data):
        """The excess of a file's bytes, computed once per distinct bytes; sortnet.Bad if they are no sorting network."""
        key = hashlib.sha256(data).hexdigest()
        if key not in self.figures:
            try:
                self.figures[key] = sortnet.excess(sortnet.figure(data, self.n), self.record)
            except sortnet.Bad as why:
                self.figures[key] = why
        value = self.figures[key]
        if isinstance(value, sortnet.Bad):
            raise value
        return value

    def file_of(self, outputs, root, inputs):
        """The one file a variant's harness gave back in a mode: the same bytes for every input."""
        found = {outputs.require("f", f"{root}{OUTPUT}/{e.name}") for e in inputs if e.side == "f"}
        if len(found) != 1:
            raise Refusal("the harness gave back different bytes for two inputs of one mode")
        return found.pop()

    def verify(self, a, b, inputs):
        data_a, data_b = self.file_of(a, "", inputs), self.file_of(b, "", inputs)
        try:
            self.excess(data_a)
        except sortnet.Bad as why:
            raise JudgeError(f"the tip's own {self.path} is not a sorting network of its case: {why}") from None
        try:
            self.excess(data_b)
        except sortnet.Bad as why:
            raise Refusal(f"{self.path} is not a sorting network of its case: {why}") from None
        self.verified = {"A": hashlib.sha256(data_a).hexdigest(), "B": hashlib.sha256(data_b).hexdigest()}
        return sum(1 for e in inputs if e.side == "f")

    def fixed(self, outputs, corpus):
        return {"excess": self.excess(self.file_of(outputs, "", [Input("f", name, d, len(d)) for name, d in corpus]))}

    def scenario(self, s, a, b, inputs, measurement):
        """Each output of the timed run is the file's bytes, the very bytes its variant gave in verification."""
        data = self.file_of(b, f"{s}/", inputs)
        key = hashlib.sha256(data).hexdigest()
        if key not in self.verified.values():
            if key == hashlib.sha256(self.file_of(a, f"{s}/", inputs)).hexdigest():
                raise JudgeError("the tip's harness gave back other bytes in a timed run than in verification")
            raise Refusal("the harness gave back other bytes in a timed run than in verification")
        return {"excess": self.excess(data)}, sum(1 for e in inputs if e.side == "f")
