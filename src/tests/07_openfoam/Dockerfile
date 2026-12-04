FROM opencfd/openfoam-dev:2512

RUN apt-get update && apt-get install -y --no-install-recommends \
        vim \
        gdb \
        valgrind \
        python3 \
		python3-gmsh \
        python3-pip \
        htop \
        mc \
    && rm -rf /var/lib/apt/lists/*

# ================ SET USER
RUN usermod -l user ubuntu && \
    groupmod -n user ubuntu && \
    usermod -d /home/user -m user && \
    echo "user ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

ARG HOST_UID=1000
ARG HOST_GID=1000

RUN if [ "$HOST_UID" != "1000" ]; then usermod -u $HOST_UID user; fi && \
    if [ "$HOST_GID" != "1000" ]; then \
        if ! getent group $HOST_GID >/dev/null; then \
            groupmod -g $HOST_GID user; \
        else \
            usermod -g $HOST_GID user; \
        fi \
    fi

USER user

WORKDIR /app
