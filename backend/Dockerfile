FROM python:3.12.3-bookworm as base

FROM base AS deps

WORKDIR /app

COPY pyproject.toml poetry.lock ./

RUN pip install poetry
RUN pip install poetry-plugin-export
RUN poetry config warnings.export false
RUN poetry export --with dev --without-hashes -f requirements.txt --output requirements.txt


FROM base AS final

RUN apt update --fix-missing
RUN apt install -y firefox-esr

WORKDIR /app/backend

COPY --from=deps /app/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN addgroup --system --gid 1000 clerk
RUN adduser --system --uid 1000 --ingroup clerk --home /home/clerk --shell /bin/bash clerk
RUN mkdir /app/static
RUN chown -R clerk:clerk /app
USER clerk

WORKDIR /app/backend/django_clerk

ENTRYPOINT [ "./docker-entrypoint.sh" ]
