# ponytail: use this patched build until the official Caddy image is compiled with these dependency versions.
FROM golang:1.26.6-alpine3.24 AS builder

ARG CADDY_VERSION=v2.11.4
ARG CADDY_COMMIT=e2eee6a7fce366321294c9c2a79f3146891dcbdf

RUN apk add --no-cache git
WORKDIR /src
RUN git clone --depth 1 --branch "$CADDY_VERSION" https://github.com/caddyserver/caddy.git . \
    && test "$(git rev-parse HEAD)" = "$CADDY_COMMIT"
RUN go get golang.org/x/net@v0.56.0 google.golang.org/grpc@v1.82.1 \
    && go mod tidy \
    && CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/caddy ./cmd/caddy

FROM alpine:3.24.1

RUN apk add --no-cache ca-certificates mailcap \
    && addgroup -S -g 1000 caddy \
    && adduser -S -D -H -u 1000 -G caddy caddy \
    && mkdir -p /config/caddy /data/caddy /etc/caddy \
    && chown -R caddy:caddy /config /data
COPY --from=builder /out/caddy /usr/bin/caddy

ENV XDG_CONFIG_HOME=/config
ENV XDG_DATA_HOME=/data

EXPOSE 80 443 443/udp 2019
VOLUME ["/data", "/config"]
USER caddy
ENTRYPOINT ["caddy"]
CMD ["run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
