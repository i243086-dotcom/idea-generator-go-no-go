"""Optional full regression against fresh task-specific PG/Redis, never development data."""

import json
import os
import secrets
import subprocess
import sys
import time


def main() -> int:
    suffix = secrets.token_hex(6)
    names: list[str] = []
    env = os.environ.copy()
    password = secrets.token_hex(32)
    env["POSTGRES_PASSWORD"] = password

    def docker(*args: str) -> str:
        result = subprocess.run(
            ["docker", *args], env=env, capture_output=True, text=True, timeout=120
        )
        if result.returncode:
            raise RuntimeError("isolated Docker operation failed; no credentials logged")
        return result.stdout.strip()

    try:
        pg, redis = f"scd-p3-m2-pg-{suffix}", f"scd-p3-m2-redis-{suffix}"
        docker(
            "run",
            "-d",
            "--name",
            pg,
            "--memory",
            "256m",
            "-e",
            "POSTGRES_PASSWORD",
            "-e",
            "POSTGRES_USER=p3test",
            "-e",
            "POSTGRES_DB=p3test",
            "-p",
            "127.0.0.1::5432",
            "pgvector/pgvector:0.8.0-pg17",
        )
        names.append(pg)
        docker(
            "run",
            "-d",
            "--name",
            redis,
            "--memory",
            "128m",
            "-p",
            "127.0.0.1::6379",
            "redis:7.4.1-alpine",
            "redis-server",
            "--save",
            "",
            "--appendonly",
            "no",
        )
        names.append(redis)
        pgport = json.loads(docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", pg))[
            "5432/tcp"
        ][0]["HostPort"]
        redisport = json.loads(
            docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", redis)
        )["6379/tcp"][0]["HostPort"]
        deadline = time.monotonic() + 60
        while True:
            ready = subprocess.run(
                ["docker", "exec", pg, "pg_isready", "-U", "p3test", "-d", "p3test"],
                capture_output=True,
                timeout=10,
            )
            if ready.returncode == 0:
                break
            if time.monotonic() > deadline:
                raise RuntimeError("isolated PostgreSQL startup timeout")
            time.sleep(1)
        env.update(
            TEST_DATABASE_URL=f"postgresql+psycopg://p3test:{password}@127.0.0.1:{pgport}/p3test",
            REDIS_URL=f"redis://127.0.0.1:{redisport}/1",
        )
        return subprocess.call([sys.executable, "-m", "jobs.finetune.verify"], env=env)
    finally:
        for name in reversed(names):
            # Exact newly-created task container only; includes its anonymous test volume.
            subprocess.run(["docker", "rm", "-fv", name], capture_output=True, timeout=30)


if __name__ == "__main__":
    raise SystemExit(main())
