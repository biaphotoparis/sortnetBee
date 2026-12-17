# The sandbox of sortnetBee, as an image: what reading and figuring a sorting network needs (Python 3's standard
# library), and nothing of yours. The same Ubuntu as Bee-ruche/sphereBee's sandbox, pinned by its digest.
#
#   docker build -t bee-sortnet bee/sandbox        (with network; a worker: only right after `hive start` printed `STARTED`, before any project code ran since; anyone else: from a fresh clone)
#   then the `docker run` line of bee/README.md: no network, no capability, the clone mounted, an unprivileged user.
FROM mirror.gcr.io/library/ubuntu@sha256:24737cef17f4e22b1977df7d9a05e77c4e28b7da5b8911f8d8ccda136bf3573c

RUN apt-get update -q \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends python3 \
 && rm -rf /var/lib/apt/lists/*

USER 65534:65534
WORKDIR /
