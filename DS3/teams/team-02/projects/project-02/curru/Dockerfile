# Builds the binary; bundles the console, the technique vectors and the pinned ATT&CK bundle. Tested with Docker 29 (image 228 MB; first build about 6 minutes).
FROM rust:1-bookworm AS build
WORKDIR /src
COPY . .
RUN cargo build --release -p curru

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/* && useradd -r -u 10001 curru
COPY --from=build /src/target/release/curru /usr/local/bin/curru
COPY web /opt/curru/web
COPY assets /opt/curru/assets
RUN mkdir -p /data && curl -fsSL -o /opt/curru/enterprise-attack.json https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack-20.1.json && chown -R curru /data
USER curru
ENV CURRU_CONFIG=/data/config.toml
EXPOSE 8000
ENTRYPOINT ["curru"]
CMD ["serve"]
