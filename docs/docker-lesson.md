# Docker, for this repository

This is a first lesson. You do not need Docker to run the tests or to regenerate the synthetic documents. Those commands are `make test` and `make generate-data`, and they use the Python on your machine. Docker is here so that Postgres, and later a triple store and Ontop, can be started the same way on every machine without installing each one by hand.

The file that describes the setup is [docker-compose.yml](../docker-compose.yml) in the repository root. Read it beside this lesson. The comments in that file name the services.

## The four words

**Image.** A packed filesystem plus a start command. `postgres:16` is an image someone else built. Our `Dockerfile` builds a second image: Python 3.12 with the packages from `requirements.txt`. An image does not run anything by itself. Building it does not start a database.

**Container.** A running (or stopped) instance of an image. You can start two containers from one image. Deleting a container does not delete the image. The container's own disk disappears with it, except for data you put in a volume.

**Volume.** A place for data that should outlive a container. The Compose file defines a volume named `pgdata` and mounts it where Postgres keeps its files. Restarting the Postgres container keeps the database. `docker compose down -v` deletes the volume, which deletes the database files. That is the difference between stopping and throwing the data away.

**Compose.** A file that starts several containers together and wires them. `docker-compose.yml` says: start Postgres, build the Python image, mount this repository into the Python container at `/work`, and do not start the Python container until Postgres answers a health check. It also starts GraphDB. One command starts them together.

Postgres creates a database called `cmc_stability` and, the first time its volume is created, runs `sql/001_gold_schema.sql` and `sql/002_happy_load.sql`. That load is only the Northstar frozen RNA-integrity chain. Ontop reads those tables and answers one SPARQL question. See [the happy flow](happy-flow.md). GraphDB's `cmc-stability` repository stays empty.

## Install

Install Docker Desktop on macOS or Windows, or Docker Engine plus the Compose plugin on Linux. Check the install with:

```sh
docker version
docker compose version
```

Both commands should print a version. If the second command is not found, the Compose plugin is missing. The older `docker-compose` (with a hyphen) is a different program; the file in this repository is for `docker compose` (with a space).

You do not need a Docker account to run this file.

## Commands for this repository

Open a terminal in the repository root, the directory that contains `docker-compose.yml`.

Validate the file without starting anything:

```sh
docker compose config
```

You should see YAML with a `postgres` service and a `dev` service. `config` only parses the file. It does not download images and it does not start containers. If this command fails, fix the file before `up`.

Start only the database:

```sh
docker compose up -d postgres
```

`-d` means detached: the container keeps running and the terminal comes back. The first run downloads the `postgres:16` image, which takes a few minutes.

See whether it is running:

```sh
docker compose ps
```

The Postgres service should be `running` and, after a few seconds, `healthy`.

Read the log:

```sh
docker compose logs postgres
```

Add `-f` to follow new lines, and press Ctrl-C to stop following. The log should say the database is ready to accept connections. It should not mention loading a SQL file, because there isn't one.

Open a SQL prompt inside the container and ask what tables exist:

```sh
docker compose exec postgres psql -U cmc -d cmc_stability -c '\dt'
```

The answer is that no relations were found. The database is empty. That is the intended state. Quit is automatic because `-c` runs one command.

The user is `cmc`, the password is `cmc`, and the database name is `cmc_stability`. The password is a laptop default written in the Compose file. Do not reuse it anywhere real. From a program on your machine the host port is `localhost:5432`.

Start the Python container as well:

```sh
docker compose up -d
```

The first time, Compose builds the image from the `Dockerfile`. That installs `rdflib` and `pytest` inside the image. The repository is not copied into the image. It is mounted, so a file you edit on your machine is the file the container sees.

Run the tests in the container:

```sh
docker compose exec dev pytest
```

Run a generator:

```sh
docker compose exec dev python scripts/generate_cdmo_documents.py
```

That writes the same files you would get from `make generate-data`, into the repository on your machine, because `/work` is the repository.

## Stop and clean up

Stop the containers, but keep the volume:

```sh
docker compose down
```

`docker compose ps` then shows nothing. The next `up` reuses the same empty database files. They stay empty unless you create tables yourself.

Stop the containers and delete the volume:

```sh
docker compose down -v
```

Use `-v` when you want the next start to be a brand-new empty database. Do not use it later if a volume holds data you meant to keep. Today the volume holds an empty database, so deleting it loses nothing important.

`docker compose down` does not delete images. Images stay on disk so the next start is faster. Removing unused images is `docker image prune`, and you do not need it for this lesson.

## When something goes wrong

**`docker: command not found`.** Docker is not installed, or the terminal was opened before the install finished. Install it, then open a new terminal.

**`Cannot connect to the Docker daemon`.** Docker Desktop is not running, or your user cannot talk to the engine. Start Docker Desktop and wait until it says it is running.

**`port is already allocated` on 5432.** Something else is using that port, often a Postgres you installed earlier. Stop that Postgres, or change the left-hand port in the Compose file from `"5432:5432"` to `"5433:5432"` and connect to `localhost:5433`. The number on the right is the port inside the container and should stay 5432.

**`compose` is not a docker command.** The plugin is missing. Install the Compose plugin, or use Docker Desktop, which includes it.

**The `dev` container exits immediately.** Its command is `sleep infinity`, which should keep it up. Check `docker compose logs dev`. A build failure is in `docker compose build` and usually means `pip` could not download packages.

**`pytest` is not found in the container.** The image was built before `requirements.txt` existed, or the build failed. Run `docker compose build dev` and then `docker compose up -d`.

**I edited a file and the container shows the old copy.** The Compose file mounts the repository at `/work`. If you started the container from another directory, you are looking at a different folder. `docker compose exec dev pwd` should print `/work`.

**The database has tables I did not create.** Another project used the same volume name, or a later change added an init script. `docker compose down -v` from this directory removes this project's volume. Read the Compose file before you do that in a project that has real data.

## Exercises

Do these from the repository root. Stop after each one and look at the output before the next.

1. Run `docker compose config`. Find the service names, the Postgres user, and the volume name. Confirm there is no `volumes:` entry that points at a SQL file.

2. Run `docker compose up -d postgres`, then `docker compose ps`, then `docker compose logs postgres`. Wait until the log says the database is ready. Then run the `psql` command above and confirm there are no tables.

3. Run `docker compose down` and then `docker compose ps`. Start Postgres again with `docker compose up -d postgres`. It should still have no tables. Then run `docker compose down -v` and start it once more. Still no tables. You have now seen that the volume was empty both times.

4. Run `docker compose up -d` so the `dev` service starts too. Run `docker compose exec dev python -c "import rdflib; print(rdflib.__version__)"`. Then run `docker compose exec dev pytest -q`. The tests are the same tests as `make test` on the host.

5. Stop everything with `docker compose down`. Decide whether you also want `-v`. For this repository today, either choice leaves you with an empty database the next time you start.

## GraphDB

The Compose file starts GraphDB 11.4.1 in Free mode. No license file is mounted. Security is turned off with `graphdb.auth.security.enabled=false`, and no password is stored.

| Setting | Value |
|---|---|
| Image | `ontotext/graphdb:11.4.1` |
| Workbench on your machine | http://127.0.0.1:7200 |
| Repository id | `cmc-stability` |
| Ruleset | RDFS |
| Contents | Empty until a later load |

The port is published only on localhost. With security off, anyone who can open that port can read and write the repository, so it is not published on the wider network.

Start GraphDB, then create the empty repository:

```sh
docker compose up -d graphdb
docker compose logs -f graphdb
```

Wait until the log says the server is listening. Then:

```sh
docker compose up graphdb-init
```

`graphdb-init` calls GraphDB's repository API. If `cmc-stability` is already there, it leaves it alone. The first time, it creates `cmc-stability` from `docker/graphdb/cmc-stability-config.ttl` and loads no triples.

Open http://127.0.0.1:7200 and choose `cmc-stability`. The SPARQL endpoint is:

```text
http://127.0.0.1:7200/repositories/cmc-stability
```

This container is a new GraphDB instance. It does not connect to another GraphDB that already has data under the same repository name.

## Happy flow

After Docker is running, the commands in [the happy flow](happy-flow.md) start Postgres and Ontop and ask the one RNA-integrity question. Use `docker compose down -v` once before that first run so Postgres applies the new SQL files. GraphDB is not required for that question.

## What this project will add later

A later load can add the other studies. Copying the Ontop answer into `cmc-stability` is a separate step. The Postgres happy-flow rows are the only data loaded today.
