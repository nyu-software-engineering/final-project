# Final Project

An exercise to put to practice software development teamwork, subsystem communication, containers, deployment, and CI/CD pipelines. See [instructions](./instructions.md) for details.

## Run Washington Square City Walk locally

Install Docker with the Compose plugin, then run these commands from the repository root.

```sh
cp .env.example .env
docker compose up --build -d --wait
docker compose exec -T web flask --app web_app.app import-places
```

On PowerShell, use `Copy-Item .env.example .env` for the first command. The import command loads the five bundled Washington Square sample places. Run it on first setup or when you intend to replace the place catalog.

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Try a 90-minute walk with a $15 budget and select Books and Coffee. The sample route includes four stops and costs $9.50. If port 8080 is already in use, change `WEB_PORT` in `.env` and use that port in the browser.

Run `docker compose down` to stop the stack while keeping the place catalog and saved routes in the MongoDB volume.
