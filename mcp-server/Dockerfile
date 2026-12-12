FROM python:3.11-alpine
WORKDIR /app
COPY mcp-server/server.py /app/mcp-server/server.py
COPY docs/api/2027-policy-deadlines.json /app/docs/api/2027-policy-deadlines.json
COPY docs/api/rejection-traps.json /app/docs/api/rejection-traps.json
COPY docs/api/stacking-combos.json /app/docs/api/stacking-combos.json
ENTRYPOINT ["python3", "/app/mcp-server/server.py"]
