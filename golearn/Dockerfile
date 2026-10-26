# GoLearn (github.com/kanokh1n/GoLearn) for the server. deploy.sh copies its checkout into golearn/src.
FROM golang:1.26-bookworm AS build
WORKDIR /src
COPY src/go.mod src/go.sum ./
RUN go mod download
COPY src/ ./
RUN CGO_ENABLED=0 go build -o /golearn ./cmd/golearn

# Lessons need the Go toolchain, bash and git at runtime, so the runtime image is the Go image too.
FROM golang:1.26-bookworm
RUN useradd -m -u 1000 learner
COPY --from=build /golearn /usr/local/bin/golearn
COPY src/lessons /app/lessons
WORKDIR /app
ENV GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=mod HOME=/app/data/home GOCACHE=/app/data/cache/build \
    GOPATH=/app/data/cache/gopath TMPDIR=/tmp
USER learner
# The first compile of the standard library takes minutes on the server, longer than a lesson's 20 s limit,
# so it is warmed in the background while the site already starts.
CMD ["sh", "-c", "mkdir -p $HOME $GOCACHE && (go build -p 1 std >/dev/null 2>&1 &) && exec golearn -addr 0.0.0.0:7070 -lessons /app/lessons -progress /app/data/progress.json -workspaces /app/data/workspaces"]
