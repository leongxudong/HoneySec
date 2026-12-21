FROM python:3.12-slim-bookworm AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app HOME=/tmp
RUN groupadd -g 10001 honeysec && useradd -u 10001 -g 10001 -M -s /usr/sbin/nologin honeysec \
    && mkdir -p /app /var/lib/honeysec /var/lib/honeysec-peers \
    && touch /var/lib/honeysec/.keep /var/lib/honeysec-peers/.keep \
    && chown -R 10001:10001 /var/lib/honeysec /var/lib/honeysec-peers \
    && chmod 0700 /var/lib/honeysec /var/lib/honeysec-peers
WORKDIR /app
COPY honeysec /app/honeysec

FROM base AS sensor
# Install a specifically versioned upstream engine; do not vendor or modify its code.
RUN pip install --no-cache-dir opencanary==0.9.10 && pip check
COPY config/opencanary.conf /etc/opencanaryd/opencanary.conf
USER 10001:10001
CMD ["sh","-c","umask 077; exec twistd -n -y /usr/local/bin/opencanary.tac --pidfile= --logfile=/dev/null"]

FROM base AS dashboard
COPY web /app/web
USER 10001:10001
CMD ["python","-m","honeysec.dashboard"]

FROM base AS selftest
RUN pip install --no-cache-dir paramiko==4.0.0 && pip check
COPY scripts/selftest.py /app/selftest.py
USER 10001:10001
CMD ["python","/app/selftest.py"]

FROM base AS ingress
USER 10001:10001
CMD ["sh","-c","umask 077; exec python -m honeysec.ingress"]
