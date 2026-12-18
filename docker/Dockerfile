# Educational AIMD e2e image: official CP2K + GROMACS + TRAVIS + Python/uv
# CPU / OpenMP+MPI (no CUDA in v1). All components open source.
#
# Pinned base: cp2k/cp2k:2024.3 (Ubuntu 22.04)
# GROMACS / TRAVIS: Ubuntu jammy distro packages (versions recorded at build)

FROM cp2k/cp2k:2024.3

LABEL org.opencontainers.image.title="water-raman-theory-aimd"
LABEL org.opencontainers.image.description="GROMACS + CP2K + TRAVIS for liquid water Raman e2e"
LABEL org.opencontainers.image.source="https://github.com/fractalclockwork/water-raman-theory"

ENV DEBIAN_FRONTEND=noninteractive \
    CP2K_DATA_DIR=/opt/cp2k/data \
    PATH="/opt/cp2k/exe/local:/usr/local/bin:${PATH}" \
    OMP_NUM_THREADS=4 \
    UV_LINK_MODE=copy

# Classical MD (gmx), TRAVIS analyzer, build/python tooling
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gromacs \
        travis \
        python3 \
        python3-venv \
        python3-pip \
        curl \
        ca-certificates \
        git \
        expect \
        vim-tiny \
    && rm -rf /var/lib/apt/lists/* \
    && gmx --version 2>&1 | head -1 \
    && (travis 2>&1 | head -2 || true) \
    && cp2k.psmp --version 2>&1 | head -3 \
    && echo "GROMACS_PKG=$(dpkg-query -W -f='${Version}' gromacs)" \
    && echo "TRAVIS_PKG=$(dpkg-query -W -f='${Version}' travis)" \
    && echo "CP2K_IMAGE=cp2k/cp2k:2024.3"

# uv for project Python deps (Stokes / compare scripts)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
    && ln -sf /root/.local/bin/uv /usr/local/bin/uv

WORKDIR /work/water-raman-theory

COPY entrypoint.sh /usr/local/bin/aimd-entrypoint.sh
RUN chmod +x /usr/local/bin/aimd-entrypoint.sh

ENTRYPOINT ["/usr/local/bin/aimd-entrypoint.sh"]
CMD ["bash"]
