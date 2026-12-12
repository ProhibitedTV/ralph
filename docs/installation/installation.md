# Installation guide

Ralph is distributed as Docker images published to Docker Hub:

  * [allegro/ralph](https://hub.docker.com/r/allegro/ralph) — the application image
  * [allegro/ralph-static-nginx](https://hub.docker.com/r/allegro/ralph-static-nginx) — static files served by Nginx

> **Note:** Debian/Ubuntu packages are no longer published. The packages
> already available on [packagecloud](https://packagecloud.io/allegro/ralph)
> remain installable but will not receive any updates. Please migrate to the
> Docker-based installation.

## Docker installation — recommended

Install a current version of [Docker Engine](https://docs.docker.com/engine/install/)
with the Compose plugin first.

### Create compose configuration

Use [docker/docker-compose.yml](https://github.com/allegro/ralph/blob/ng/docker/docker-compose.yml)
from a Ralph repository checkout as a starting point. Run the commands below
from the checkout's `docker/` directory so the example's relative build path
continues to work.

The example contains sample database passwords and publishes ports on the host.
Before starting a **local evaluation**, update the Compose file:

1. Choose new values for `MYSQL_ROOT_PASSWORD` and `MYSQL_PASSWORD` under `db`.
   Set `web`'s `DATABASE_PASSWORD` to the same value as `MYSQL_PASSWORD`.
2. Remove the `ports` entries from `web` and `redis`. They communicate over the
   Compose network and don't need host ports.
3. Replace `nginx`'s `"80:80"` mapping with `"127.0.0.1:8080:80"` so the browser
   can connect from the Docker host without publishing the app on all interfaces.
4. Under `web.environment`, set `RALPH_DEFAULT_SUPERUSER_NAME` and
   `RALPH_DEFAULT_SUPERUSER_PASSWORD` before initialization. Use a unique
   password, separate from the database passwords. Do not commit these values.

Check the edited configuration with `docker compose config --quiet` before
starting it. These settings are for a local evaluation, not a production setup.

### Initialize the database

On a fresh installation, start the supporting services, then initialize Ralph:

    docker compose up -d db redis nginx
    docker compose run --rm web init

This waits for the database, applies migrations, rebuilds the menu and
creates the configured superuser if it does not already exist. It does not
prompt for credentials or reset an existing account's password. Initial
migrations can take several minutes. On a slow first
boot, if `init` times out waiting for MySQL, check `docker compose logs db`
and retry once MySQL is ready.

### Run

    docker compose up -d web nginx db redis

This starts the core services without building the optional Inkpy PDF worker.

Open `http://127.0.0.1:8080` on the Docker host and sign in with the superuser
account created during initialization. The proxy can take a short time to
start after the web service comes up. If the page still does not load, check
`docker compose ps` and `docker compose logs web nginx`.

### Upgrades

After pulling newer images, apply migrations with:

    docker compose run --rm web upgrade

### Configuration

The images read settings from environment variables (see the ``environment``
sections in the compose file), e.g. ``DATABASE_HOST``, ``DATABASE_USER``,
``DATABASE_PASSWORD``, ``REDIS_HOST``. They are translated to Django settings
inside the container. See the [configuration](./configuration.md) section for
the full reference.

### Troubleshooting

If something goes wrong, you can take a peek at these log files inside the
``web`` container:

    /var/log/ralph/ralph.log
    /var/log/ralph/gunicorn.error.log
    /var/log/ralph/gunicorn.access.log

### Next steps

For production usage it is a good idea to host the database outside of the
compose stack, use non-default credentials and terminate SSL on a load
balancer in front of Nginx.

Don't forget to read our quick start:
[https://ralph-ng.readthedocs.io/en/latest/user/quickstart/](https://ralph-ng.readthedocs.io/en/latest/user/quickstart/)!
