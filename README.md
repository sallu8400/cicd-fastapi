# CI/CD with FastAPI, React, Docker, Jenkins and a Hostinger VPS

## The big picture

```
Your PC              GitHub                 Hostinger VPS
-------              ------                 -----------------------------------------
write code
git push dev  --->   dev branch   <-------  Jenkins checks GitHub every 2 minutes
                                              1. Test     (pytest + vitest)
                                              2. Build    (Docker images)
                                              3. Deploy   -> STAGING     port 8091
you check staging
merge dev->main -->  main branch  <-------  Jenkins does the same steps
                                              3. Deploy   -> PRODUCTION  port 8090
```

Each environment has its own 3 containers and its own database:

```
browser -> web (nginx + React) -> api (FastAPI) -> db (Postgres)
```

| Word | Meaning |
|---|---|
| **CI** (Continuous Integration) | Every push is tested and built automatically. |
| **CD** (Continuous Deployment) | Code that passes is deployed automatically. |
| **Pipeline** | The list of steps: test, build, deploy. It is written in `Jenkinsfile`. |
| **Image** | A packed app: code + everything it needs. |
| **Container** | A running image. |
| **Volume** | Storage outside the container. The database survives when the container is replaced. |
| **Staging** | A copy of production, where you check changes first. |
| **Rollback** | Going back to the last working version. |

## Which file does what

| File | Job | Who writes it |
|---|---|---|
| `api/`, `frontend/` | The app and its tests | Ready |
| `api/Dockerfile`, `frontend/Dockerfile` | How to test and pack each part | Ready |
| `docker-compose.yml` | How the 3 containers run together | **You (Step 1)** |
| `Jenkinsfile` | The pipeline steps | Ready |
| `deploy/deploy.sh` | Deploy, check health, roll back if it fails | Ready |
| `jenkins/` | Runs Jenkins itself on the VPS | Ready |

---

## Step 1: Write `docker-compose.yml` (your PC)

Create `docker-compose.yml` in this folder, next to `Jenkinsfile`. It needs three services and one volume.

**`db`**
- image `postgres:16-alpine`
- environment: `POSTGRES_USER` = `shop`, `POSTGRES_DB` = `shop`, `POSTGRES_PASSWORD` = `${DB_PASSWORD}`
- volume: `pgdata` mounted at `/var/lib/postgresql/data`
- no `ports`. Think: why should the database not be open to the internet?

**`api`**
- build: context `./api`, target `production`
- image `shop-api:${IMAGE_TAG:-local}`
- environment: `DB_HOST` = `db`, `DB_PASSWORD` = `${DB_PASSWORD}`, `APP_VERSION` = `${IMAGE_TAG:-local}`
- depends on `db`, with condition `service_healthy`

**`web`**
- build: context `./frontend`, target `production`
- image `shop-web:${IMAGE_TAG:-local}`
- ports: `"${WEB_PORT:-8090}:80"`
- depends on `api`, with condition `service_healthy`

**All three:** `restart: unless-stopped`

**Health checks.** Copy these, one into each service. The deploy script needs them.

```yaml
    # db
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U shop -d shop"]
      interval: 5s
      retries: 12

    # api
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"]
      interval: 5s
      retries: 6
      start_period: 15s

    # web
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://127.0.0.1/api/health"]
      interval: 5s
      retries: 6
```

Rules:
- `${NAME:-x}` means "use NAME, or `x` if it is empty".
- **Do not use `container_name`.** Staging and production run on the same VPS, and two containers cannot have the same name.
- Declare the volume at the bottom of the file: `volumes:` and then `pgdata:`.

Test it:

```powershell
cd D:\salman\erp-appraisal\cicd-fastapi
copy .env.example .env
docker compose config          # shows mistakes in the file
docker compose up -d --build
docker compose ps              # all 3 must say "healthy"
```

Open http://localhost:8090 and add a product. API docs: http://localhost:8090/api/docs

Now prove that the volume works. Run `docker compose down`, then `docker compose up -d`. Your product is still there.
(`docker compose down -v` also deletes the volume, so all data is lost. Never use `-v` on the VPS.)

## Step 2: Git and GitHub (your PC)

1. On GitHub, create an **empty, public** repo named `cicd-fastapi`. Do not add a README.
   (Public means Jenkins can read it without a token.)
2. Then:

```powershell
cd D:\salman\erp-appraisal\cicd-fastapi
git init -b main
git add .
git status                     # check: .env must NOT be in the list
git commit -m "Initial project"
git remote add origin https://github.com/YOUR_USER/cicd-fastapi.git
git push -u origin main

git switch -c dev              # create the dev branch
git push -u origin dev
```

You should see both branches on GitHub.

## Step 3: Prepare the VPS

Get the IP address from the Hostinger panel, then connect:

```bash
ssh root@YOUR_VPS_IP
```

Look first, before you change anything:

```bash
free -h                                       # memory: about 2 GB free is comfortable
df -h /                                       # disk: keep 10 GB or more free
docker --version                              # is Docker already installed?
ss -tlnp | grep -E ':(8080|8090|8091) '       # should print nothing (ports are free)
```

If Docker is missing (Ubuntu or Debian):

```bash
curl -fsSL https://get.docker.com | sh
```

If you use the Hostinger firewall, allow TCP ports 22, 8090 and 8091. **Do not open 8080.**

## Step 4: Start Jenkins on the VPS

Jenkins sets itself up from files. This is called **Configuration as Code**:

| File | Job |
|---|---|
| `jenkins/plugins.txt` | Which plugins to install |
| `jenkins/casc.yaml` | Creates the admin user, the two database passwords and the `shop` pipeline |
| `jenkins/.env` (only on the VPS) | The real passwords. Never in Git. |

If your GitHub user is different, change the repo URL in `jenkins/casc.yaml` first.

```bash
cd /opt
git clone https://github.com/YOUR_USER/cicd-fastapi.git
cd cicd-fastapi/jenkins
```

Create `.env` **one time only**. Use a free port (`ss -tlnp` shows the used ones):

```bash
cat > .env <<EOF
JENKINS_PORT=8095
ADMIN_PASSWORD=$(openssl rand -hex 16)
STAGING_DB_PASSWORD=$(openssl rand -hex 24)
PRODUCTION_DB_PASSWORD=$(openssl rand -hex 24)
EOF
chmod 600 .env
docker compose up -d --build
```

Do not create new database passwords later. Postgres keeps the first one, so the API could not connect.

## Step 5: Watch the builds

Jenkins finds `dev` and `main` and builds both. After that, it checks GitHub every 2 minutes.

```bash
# read the log of build 1 of dev (Ctrl + C stops watching, not the build)
docker compose exec jenkins tail -n +1 -f /var/jenkins_home/jobs/shop/branches/dev/builds/1/log
```

- Staging: `http://YOUR_VPS_IP:8091` shows **Version dev-1** (or a higher number)
- Production: `http://YOUR_VPS_IP:8090` shows **Version main-1** (or a higher number)

## Step 6: Open the Jenkins page (optional)

Jenkins can control the whole VPS, so it is not open to the internet. From a PC where SSH is allowed, use an SSH tunnel and keep the window open:

```powershell
ssh -L 9000:127.0.0.1:8095 root@YOUR_VPS_IP
```

Open http://localhost:9000. User: `admin`. Password: `grep ADMIN jenkins/.env` on the VPS.

---

## Step 7: Practice. This is where you learn.

### A. A normal change

1. On `dev`, change `Jewellery Shop` in `frontend/src/App.jsx`.
2. Push it:
   ```powershell
   git switch dev
   git add .
   git commit -m "Change title"
   git push
   ```
3. Wait 2 minutes and watch Jenkins. Staging changes. Production does **not**.
4. On GitHub, open a **pull request**: base `main`, compare `dev`. Merge it.
5. Jenkins now deploys production.

### B. A failing test protects you

On `dev`, change `status_code=404` to `400` in `api/app/main.py`, and push.
The **Test** stage becomes red and Deploy is skipped. Staging still runs the old version. Fix it and push again.

### C. Automatic rollback

On `dev`, change `SELECT 1` to `SELECT wrong` in `api/app/main.py`, and also delete the function `test_health` in `api/tests/test_products.py`. Push.
Tests pass, but the new version is not healthy. Read the log: `DEPLOY FAILED`, then `ROLLBACK OK`. The site still works. Then undo it with `git revert HEAD` and push.

---

## When something goes wrong

| Problem | Check |
|---|---|
| Red build | Click the build → **Console Output** → read the first error, not the last |
| Page does not open | On the VPS: `docker ps`. Then check the Hostinger firewall. |
| `password authentication failed` | The password in `jenkins/.env` is different from the first one (see Step 4) |
| `Could not find credentials entry` | The id in `casc.yaml` and `Jenkinsfile` must be the same |
| `port is already allocated` | Another app uses the port. Change `WEB_PORT` in `Jenkinsfile`. |
| API logs | `docker logs shop-staging-api-1` or `docker logs shop-prod-api-1` |
| Disk is getting full | `docker system df`, then `docker builder prune` (deletes only build cache) |

## What to add later

1. Domain + HTTPS (nginx or Caddy in front). Until then the site is plain HTTP, and anyone with the address can add products.
2. GitHub webhook, so Jenkins starts at once and not after 2 minutes.
3. Database backups with `pg_dump`.
4. Alembic, for changing tables safely.

## Say it in an interview

> "I built a CI/CD pipeline with Jenkins for a FastAPI and React application. Jenkins runs in Docker on my VPS and watches two branches. When I push to dev, it runs the tests, builds Docker images and deploys to staging. When dev is merged into main, it deploys to production. Every image is tagged with the branch and build number. After each deployment the pipeline checks the health endpoint, and if it fails, it automatically rolls back to the previous version. Passwords are stored in Jenkins Credentials, not in Git."
