# Same image the venv was built in (Python 3.10.13, Debian Bookworm, glibc 2.36)
FROM python:3.10.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUTF8=1 \
    LANG=C.UTF-8

# System libraries: compiled scientific packages + tkinter (GUI)
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        libglib2.0-0 \
        libtk8.6 \
        libtcl8.6 \
        munge \          
        libmunge-dev \   
    && rm -rf /var/lib/apt/lists/*

# 1) Download complete copies of the packages that are broken in the venv,
#    at their exact versions, into a separate folder.
#    (Done BEFORE copying the venv, because the venv's own pip is broken too.)
COPY repair-requirements.txt /tmp/repair-requirements.txt
RUN pip install --no-cache-dir --no-deps --target /opt/repair -r /tmp/repair-requirements.txt

# 2) Copy the packages from the venv (including those no longer on PyPI)
#    (venv/lib64 is a shortcut to venv/lib, so the packages are copied from venv/lib)
COPY venv/lib/python3.10/site-packages/ /usr/local/lib/python3.10/site-packages/

# 3) Put the complete copies on top, filling in the missing files
RUN cp -a /opt/repair/. /usr/local/lib/python3.10/site-packages/ \
 && rm -rf /opt/repair /usr/local/lib/python3.10/site-packages/bin

# OpenGL (vispy/napari) and Qt display libraries.
# Kept in a separate, late step so adding libraries here doesn't redo the long pip step above.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libegl1 \
        libgles2 \
        libfontconfig1 \
        libdbus-1-3 \
        libxkbcommon-x11-0 \
        libxcb-icccm4 \
        libxcb-image0 \
        libxcb-keysyms1 \
        libxcb-randr0 \
        libxcb-render-util0 \
        libxcb-xinerama0 \
        libxcb-xfixes0 \
        libxcb-shape0 \
        libxcb-cursor0 \
        libxrender1 \
        libxi6 \
        libsm6 \
        libice6 \
    && rm -rf /var/lib/apt/lists/*

# Docker command line, so the GLOW launcher can start the pipeline jobs as containers
# (it talks to the host's Docker through the socket mounted in docker-compose.yml)
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker

# User with the same UID/GID as on the host, so created files belong to you
ARG UID=1000
ARG GID=1000
RUN groupadd --gid ${GID} appuser \
 && useradd --uid ${UID} --gid ${GID} --create-home --shell /bin/bash appuser \
 && chmod 1777 /home/appuser
# (chmod: the home folder stays writable when the image is run with another UID,
#  e.g. by someone who downloaded it from Docker Hub)

WORKDIR /app
COPY --chown=${UID}:${GID} ScPARK /app/ScPARK
COPY --chown=${UID}:${GID} GLOW /app/GLOW

USER appuser

CMD ["python", "-c", "print('Usage - docker compose run --rm app python <script.py>')"]