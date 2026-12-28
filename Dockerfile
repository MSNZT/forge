ARG BASE=debian:bookworm-slim
FROM ${BASE}
RUN apt-get -o Acquire::Retries=4 update && DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Retries=4 install -y --no-install-recommends bash coreutils grep sed gawk findutils diffutils tar gzip unzip zip less nano vim-tiny procps iproute2 iputils-ping curl python3 git jq sqlite3 file tree lsof netcat-openbsd bash-completion && rm -rf /var/lib/apt/lists/* && useradd -m -s /bin/bash student && mkdir /lab && chown student:student /lab
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 TERM=xterm-256color
USER student
WORKDIR /lab
CMD ["sleep","infinity"]
