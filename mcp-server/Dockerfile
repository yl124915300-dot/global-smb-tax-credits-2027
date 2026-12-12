FROM python:3.11-alpine

ENV PYTHONUNBUFFERED=1

RUN addgroup -S mcp && adduser -S mcpuser -G mcp

WORKDIR /app
COPY mcp-server/server.py /app/mcp-server/server.py
COPY docs/api/2027-policy-deadlines.json /app/docs/api/2027-policy-deadlines.json
COPY docs/api/rejection-traps.json /app/docs/api/rejection-traps.json
COPY docs/api/stacking-combos.json /app/docs/api/stacking-combos.json

RUN chown -R mcpuser:mcp /app
USER mcpuser

ENTRYPOINT ["python3", "/app/mcp-server/server.py"]
