# syntax=docker/dockerfile:1@sha256:ecfaec9ed6d810b56388c508f4121597bfbba70d41a6dfeee4d8cad5f295fc32

ARG STATIC_BUILDER_IMAGE=node:20-alpine
ARG RUNTIME_BASE_IMAGE=python:3.12-slim
FROM ${STATIC_BUILDER_IMAGE} AS static-builder
WORKDIR /app
COPY wepppy/weppcloud/static-src/package.json wepppy/weppcloud/static-src/package-lock.json ./
RUN npm ci --legacy-peer-deps
COPY wepppy/weppcloud/static-src/ ./
RUN npm run build


FROM golang:1.26.11-bookworm@sha256:dc40a13b61304647ed7e5d581d246b86413dfc29d63c6d018310feb93cd98fc0 AS security-go-toolchain

FROM security-go-toolchain AS quarto-esbuild
WORKDIR /build
RUN git clone --depth=1 --branch v0.25.10 https://github.com/evanw/esbuild.git src && \
    test "$(git -C src rev-parse HEAD)" = d6b668f96fb00d6a6d035f058e38b6bd2507beb6 && \
    GOTOOLCHAIN=local go work init ./src && \
    cd src && CGO_ENABLED=0 GOTOOLCHAIN=local go build -trimpath -ldflags="-s -w" -o /out/esbuild ./cmd/esbuild

FROM security-go-toolchain AS git-lfs-builder
RUN apt-get update && apt-get install -y --no-install-recommends debhelper dh-golang asciidoctor gettext
WORKDIR /build
COPY docker/native_security/build_git_lfs_deb.sh ./
RUN sh build_git_lfs_deb.sh

FROM rust:1.92.0-slim-trixie@sha256:bf3368a992915f128293ac76917ab6e561e4dda883273c8f5c9f6f8ea37a378e AS parquet-csv-builder
RUN apt-get update && apt-get install -y --no-install-recommends python3 pkg-config && rm -rf /var/lib/apt/lists/*
WORKDIR /src/parquet-csv
COPY tools/parquet_csv_cli/rust/Cargo.toml tools/parquet_csv_cli/rust/Cargo.lock ./rust/
COPY tools/parquet_csv_cli/rust/src ./rust/src
COPY wepppy/microservices/parquet_csv/provenance.py ./provenance.py
RUN cargo build --release --locked --manifest-path rust/Cargo.toml && \
    python3 provenance.py rust/target/release/parquet_csv_cli provenance.json --source-root /src/parquet-csv

FROM ${RUNTIME_BASE_IMAGE} AS base

LABEL org.opencontainers.image.source="https://github.com/rogerlew/wepppy"

ARG DEBIAN_FRONTEND=noninteractive
ARG DOCKER_CLI_VERSION=29.10.0
ARG DOCKER_CLI_SHA256=94e8261e6e566c719973a81b22906d7b0a2655440b83fca0ea9c26215437541a

# Allow enforcing a non-root runtime user at build time.
ARG APP_USER=wepp
ARG APP_GROUP=wepp
ARG APP_UID=1000
ARG APP_GID=1000

# External repositories that historically lived beside the working tree.
ARG WBT_REPO=https://github.com/rogerlew/weppcloud-wbt.git
ARG WBT_REF=master
ARG WEPPCLOUD2_REPO=https://github.com/wepp-in-the-woods/weppcloud2.git
ARG WEPPCLOUD2_REF=main
ARG WEPPPYO3_REPO=https://github.com/wepp-in-the-woods/wepppyo3.git
ARG WEPPPYO3_REF=66df10ff2c2b59e293d6425c740d87fc44e34a2a
ARG ROSETTA_REPO=https://github.com/rogerlew/rosetta.git
ARG ROSETTA_REF=main
ARG UV_INSTALLER_URL=https://astral.sh/uv/install.sh

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN --mount=type=bind,from=git-lfs-builder,source=/out,target=/tmp/lfs-package \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        git \
        /tmp/lfs-package/git-lfs.deb \
        gfortran \
        pkg-config \
        cmake \
        gdal-bin \
        libgdal-dev \
        libproj-dev \
        proj-bin \
        libgeos-dev \
        libhdf5-dev \
        libnetcdf-dev \
        libopenblas-dev \
        liblapack-dev \
        libcurl4-openssl-dev \
        libssl-dev \
        libffi-dev \
        libpq-dev \
        libxml2-dev \
        libxslt1-dev \
        libjpeg-dev \
        libpng-dev \
        libtiff-dev \
        libwebp-dev \
        libzip-dev \
        libbz2-dev \
        liblzma-dev \
        zlib1g-dev \
        rsync \
        aria2 \
        ca-certificates && \
    git lfs install --system

RUN curl -fsSL "https://download.docker.com/linux/static/stable/x86_64/docker-cli_${DOCKER_CLI_VERSION}.tgz" -o /tmp/docker-cli.tgz && \
    echo "${DOCKER_CLI_SHA256}  /tmp/docker-cli.tgz" | sha256sum -c - && \
    tar -xzf /tmp/docker-cli.tgz -C /usr/local/bin --strip-components=1 bin/docker && \
    rm /tmp/docker-cli.tgz

ENV UV_SKIP_UPDATE_CHECK=1

RUN curl -LsSf "${UV_INSTALLER_URL}" | sh && \
    ln -s /root/.local/bin/uv /usr/local/bin/uv

# Resolve Python dependencies with uv inside a dedicated virtual environment.
COPY docker/requirements-uv.txt /tmp/requirements-uv.txt
COPY docker/native_security/build_pillow_wheel.py /tmp/build_pillow_wheel.py
RUN --mount=type=tmpfs,target=/root/.cache/uv python /tmp/build_pillow_wheel.py /tmp/wepppy-wheels && \
    uv venv /opt/venv && \
    source /opt/venv/bin/activate && \
    uv pip install --no-deps --no-cache /tmp/wepppy-wheels/*.whl && \
    rm -r /tmp/wepppy-wheels && \
    uv pip install --requirement /tmp/requirements-uv.txt && \
    GDAL_CONFIG=/usr/bin/gdal-config uv pip install \
        --no-binary fiona \
        --reinstall-package fiona \
        fiona==1.10.1

# Install and load DuckDB's spatial extension using the venv's python.
RUN /opt/venv/bin/python -c "import duckdb; \
               con = duckdb.connect(); \
               con.execute('SET home_directory=\'/tmp\''); \
               con.execute('INSTALL spatial;'); \
               con.execute('LOAD spatial;'); \
               con.close()"

# Vendor Rosetta directly from GitHub into site-packages, including LFS assets.
RUN SITE_PACKAGES=$(/opt/venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])') && \
    git init /tmp/rosetta && \
    pushd /tmp/rosetta >/dev/null && \
    git fetch --depth=1 "${ROSETTA_REPO}" "${ROSETTA_REF}" && \
    git checkout --detach FETCH_HEAD && \
    git lfs pull && \
    popd >/dev/null && \
    rm -rf /tmp/rosetta/.git && \
    mv /tmp/rosetta "${SITE_PACKAGES}/rosetta"

# Prepare filesystem layout that historically lived at /workdir.
RUN mkdir -p /workdir /opt/vendor /var/log/wepppy /var/lib/wepppy && \
    chown -R root:root /workdir /opt/vendor /var/log/wepppy /var/lib/wepppy

# Bring the application source into the image.
COPY --chown=${APP_UID}:${APP_GID} . /workdir/wepppy

# Workers must not be able to replace a verified CLIGEN executable or sidecar.
COPY --chown=0:0 wepppy/climates/cligen/bin/cligen-rs-6.0.0/ /opt/cligen-rs-6.0.0/
RUN chmod 0755 /opt/cligen-rs-6.0.0 && \
    chmod 0644 /opt/cligen-rs-6.0.0/* && \
    chmod 0755 /opt/cligen-rs-6.0.0/cligen

# The release checkout must contain real LFS objects, never pointer stubs. This
# repeats the workflow gate inside the image build so local and alternate
# builders fail closed as well.
RUN python3 /workdir/wepppy/tools/verify_lfs_materialized.py \
        --scan-root /workdir/wepppy

# Copy pre-built static vendor assets generated in the Node stage.
COPY --from=static-builder /app/dist/vendor/ /workdir/wepppy/wepppy/weppcloud/static/vendor/
# Copy archive console bundle into static/js.
COPY --from=static-builder /app/dist/js/archive_console.js /workdir/wepppy/wepppy/weppcloud/static/js/archive_console.js

# Seed sibling repositories that were previously mounted via .pth files.
RUN set -euxo pipefail; \
    clone_repo() { \
        local repo_ref="$1" repo_url="$2" dest="$3"; \
        git clone --depth=1 --branch "${repo_ref}" "${repo_url}" "${dest}" || { \
            git clone --depth=1 "${repo_url}" "${dest}"; \
            pushd "${dest}" >/dev/null; \
            git fetch --depth=1 origin "${repo_ref}"; \
            git checkout "${repo_ref}"; \
            popd >/dev/null; \
        }; \
        pushd "${dest}" >/dev/null; \
        git lfs pull --include="*" --exclude=""; \
        popd >/dev/null; \
        python3 /workdir/wepppy/tools/verify_lfs_materialized.py --scan-root "${dest}"; \
        rm -rf "${dest}/.git"; \
    }; \
    clone_repo "${WEPPCLOUD2_REF}" "${WEPPCLOUD2_REPO}" /opt/vendor/weppcloud2; \
    clone_repo "${WBT_REF}" "${WBT_REPO}" /opt/vendor/weppcloud-wbt; \
    clone_repo "${WEPPPYO3_REF}" "${WEPPPYO3_REPO}" /opt/vendor/wepppyo3; \
    rm -rf /workdir/weppcloud2 /workdir/weppcloud-wbt /workdir/wepppyo3; \
    ln -s /opt/vendor/weppcloud2 /workdir/weppcloud2; \
    ln -s /opt/vendor/weppcloud-wbt /workdir/weppcloud-wbt; \
    ln -s /opt/vendor/wepppyo3 /workdir/wepppyo3

# Generate equivalent .pth injections inside the virtual environment. WEPPpyo3
# has one canonical package tree: the vendored release reached through the
# /workdir/wepppyo3 symlink. Do not duplicate it into site-packages because that
# copy would precede the .pth entry and could mask release/provenance drift.
RUN set -euxo pipefail; \
    SITE_PACKAGES=$(/opt/venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])'); \
    printf "/workdir/wepppy/\n" > "${SITE_PACKAGES}/wepppy.pth"; \
    printf "/workdir/wepppy/services/cao/src/\n" > "${SITE_PACKAGES}/cao.pth"; \
    printf "/workdir/weppcloud2/\n" > "${SITE_PACKAGES}/weppcloud2.pth"; \
    printf "/workdir/weppcloud-wbt/WBT/\n" > "${SITE_PACKAGES}/wbt.pth"; \
    printf "/workdir/wepppyo3/release/linux/py312/\n" > "${SITE_PACKAGES}/wepppyo3.pth"

# Quarto CLI for PATH-CE HTML report rendering (in-worker; ADR-0023 / D1).
# Kernelspec registration lets Quarto's jupyter engine resolve `python3`.
ARG QUARTO_VERSION=1.9.38
ARG QUARTO_SHA256=bd0d73c1042fc5f719fb87753f0874c11344e516ee2cfbe4fe3ed4e4458c3988
RUN --mount=type=bind,from=quarto-esbuild,source=/out,target=/tmp/quarto-tools \
    curl -fsSL "https://github.com/quarto-dev/quarto-cli/releases/download/v${QUARTO_VERSION}/quarto-${QUARTO_VERSION}-linux-amd64.deb" -o /tmp/quarto.deb && \
    echo "${QUARTO_SHA256}  /tmp/quarto.deb" | sha256sum -c - && \
    apt-get update && \
    apt-get install -y --no-install-recommends /tmp/quarto.deb && \
    test "$(/opt/quarto/bin/tools/x86_64/esbuild --version)" = "$(/tmp/quarto-tools/esbuild --version)" && \
    install -m 0755 /tmp/quarto-tools/esbuild /opt/quarto/bin/tools/x86_64/esbuild && \
    rm -f /tmp/quarto.deb && \
    rm -rf /var/lib/apt/lists/* && \
    /opt/venv/bin/python -m ipykernel install --prefix /opt/venv --name python3 && \
    quarto --version

# rsync's private WMesque transport needs the client, never an SSH server.
RUN apt-get update && \
    apt-get install -y --no-install-recommends openssh-client && \
    rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/opt/venv
ENV PATH="/opt/venv/bin:$PATH"
ENV PROJ_LIB=/usr/share/proj
ENV GDAL_DATA=/usr/share/gdal
ENV PYTHONUNBUFFERED=1
ENV MPLCONFIGDIR=/tmp/matplotlib
ENV QUARTO_PYTHON=/opt/venv/bin/python

RUN set -euxo pipefail; \
    GROUP_NAME="${APP_GROUP}"; \
    if getent group "${APP_GID}" >/dev/null; then \
        GROUP_NAME="$(getent group "${APP_GID}" | cut -d: -f1)"; \
    elif getent group "${APP_GROUP}" >/dev/null; then \
        groupmod -g "${APP_GID}" "${APP_GROUP}"; \
    else \
        groupadd -g "${APP_GID}" "${APP_GROUP}"; \
    fi; \
    if id -u "${APP_USER}" >/dev/null 2>&1; then \
        usermod -g "${GROUP_NAME}" -u "${APP_UID}" "${APP_USER}"; \
    else \
        useradd --no-log-init -r -g "${GROUP_NAME}" -u "${APP_UID}" -m "${APP_USER}"; \
    fi; \
    chown "${APP_USER}:${GROUP_NAME}" /var/log/wepppy /var/lib/wepppy


# Required native CSV backend; fixed installed source identity survives checkout mounts.
COPY --from=parquet-csv-builder /src/parquet-csv/rust/target/release/parquet_csv_cli /usr/local/bin/parquet_csv_cli
COPY --from=parquet-csv-builder /src/parquet-csv/provenance.json /opt/parquet-csv/provenance.json
COPY tools/parquet_csv_cli/rust/Cargo.toml tools/parquet_csv_cli/rust/Cargo.lock /opt/parquet-csv/rust/
COPY tools/parquet_csv_cli/rust/src /opt/parquet-csv/rust/src
COPY tools/parquet_csv_cli/fixtures/readiness.parquet tools/parquet_csv_cli/fixtures/readiness.csv /opt/parquet-csv/

USER ${APP_USER}

WORKDIR /workdir/wepppy
# Build-only scratch must not bind the runtime to the image build UID.
RUN /opt/venv/bin/python -m wepppy.microservices.parquet_csv.preflight && \
    rm -rf /tmp/wepppy-parquet-csv

EXPOSE 8000

CMD ["gunicorn", "--workers", "4", "--threads", "2", "--timeout", "1800", "--bind", "0.0.0.0:8000", "--log-level", "info", "wepppy.weppcloud.app:app"]
