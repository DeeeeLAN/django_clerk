FROM python:3.12.3-bookworm AS base

FROM base AS deps

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.7.22 /uv /uvx /bin/

COPY pyproject.toml uv.lock ./

RUN uv export --frozen --all-groups --format requirements.txt --no-hashes --output-file requirements.txt


FROM base AS final

RUN apt update --fix-missing
RUN apt install -y firefox-esr chromium
RUN ln -sf /usr/bin/chromium /usr/bin/google-chrome
RUN ln -sf /usr/bin/chromium /usr/bin/google-chrome-stable

WORKDIR /app/backend

COPY --from=deps /app/requirements.txt .
COPY django_clerk/docker-entrypoint.sh /app/backend/django_clerk/docker-entrypoint.sh

RUN pip install --no-cache-dir -r requirements.txt

RUN addgroup --system --gid 1000 clerk
RUN adduser --system --uid 1000 --ingroup clerk --home /home/clerk --shell /bin/bash clerk
RUN mkdir /app/static
RUN sed -i 's/\r$//' /app/backend/django_clerk/docker-entrypoint.sh
RUN chmod +x /app/backend/django_clerk/docker-entrypoint.sh
RUN chown -R clerk:clerk /app
USER clerk

WORKDIR /app/backend/django_clerk

ENTRYPOINT [ "./docker-entrypoint.sh" ]
