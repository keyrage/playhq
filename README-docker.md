# Docker: Streamlit app + getstats

Files added:

- `Dockerfile.streamlit` — image for the Streamlit app
- `Dockerfile.getstats` — image for the `getstats.py` script
- `docker-compose.yml` — starts both services and mounts a shared `stats_data` volume
- `.dockerignore` — excludes local venv, `stats/`, etc.

Run (build and start both containers):

```bash
docker-compose up --build
```

Notes:

- The two services share a named Docker volume `stats_data` mounted at `/app/stats` inside each container. The `getstats` container should write files into `/app/stats` and the Streamlit app should read from `/app/stats`.
- If you prefer to see local code changes without rebuilding images, replace the service `build` with a bind-mount in `docker-compose.yml` during development.

Scheduling and non-root notes:

- The `getstats` image runs a per-user cron (busybox `crond`) as a non-root user `appuser` (UID 1000). At build time a default crontab is created that runs `python /app/getstats.py` hourly.
- To change the schedule without rebuilding the image, mount a custom crontab into the container by adding a bind mount to `docker-compose.yml`:

```yaml
	getstats:
		# ...
		volumes:
			- stats_data:/app/stats
			- ./crontabs/appuser:/etc/crontabs/appuser:ro

```

Create `./crontabs/appuser` on the host with a single-line cron expression and command, for example:

```
0 2 * * * python /app/getstats.py >> /app/getstats.log 2>&1
```

- Both services are configured in `docker-compose.yml` to run as UID 1000 via the `user: "1000:1000"` directive so they don't run as root. Ensure the host volume `stats_data` is writable by UID 1000 or use the bind-mount technique above.
