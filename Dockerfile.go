FROM golang:1.24-bookworm AS compiler
FROM forge-backend:2
USER root
RUN apt-get -o Acquire::Retries=4 update && apt-get -o Acquire::Retries=4 install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
COPY --from=compiler /usr/local/go /usr/local/go
ENV PATH="/usr/local/go/bin:${PATH}" GOPATH=/home/student/go GOCACHE=/home/student/.cache/go-build GOTOOLCHAIN=local GOMAXPROCS=2 GORACE=atexit_sleep_ms=0
COPY --chown=student:student sdk/ /opt/forge/
WORKDIR /opt/forge
USER student
RUN go mod download && go test ./... && go build -race sync net/http/httptest testing
ENV GOPROXY=off
WORKDIR /lab
