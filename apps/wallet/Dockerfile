# SPDX-License-Identifier: AGPL-3.0-or-later
FROM rust:1-trixie AS build
WORKDIR /build
COPY Cargo.toml Cargo.lock ./
# Dependencies take minutes to build, so they are cached separately from our code
RUN mkdir src && echo 'fn main() {}' > src/main.rs && cargo build --release --locked && rm -r src
COPY src src
RUN touch src/main.rs && cargo build --release --locked

FROM debian:trixie-slim
RUN useradd --uid 10001 wallet && install -d -o wallet -m 700 /data
COPY --from=build /build/target/release/zeld-wallet /usr/local/bin/
USER wallet
ENV WALLET_LISTEN=0.0.0.0:8080 WALLET_DATA_DIR=/data
VOLUME /data
CMD ["zeld-wallet"]
