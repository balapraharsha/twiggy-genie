import subprocess, tempfile, os, sys, time, httpx

base = "http://127.0.0.1:8177"
with tempfile.TemporaryDirectory() as tmp:
    env = dict(
        os.environ,
        PYTHONPATH=os.pathsep.join(sys.path),
        DATABASE_URL="sqlite:///" + tmp + "/probe.db",
        BASE_URL=base,
    )
    for iteration in range(2):
        process = subprocess.Popen(
            [sys._base_executable, "-m", "uvicorn", "server:app", "--port", "8177"],
            env=env,
        )
        try:
            for _ in range(40):
                try:
                    if httpx.get(base + "/ready").is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.25)
            if not iteration:
                subprocess.run([sys._base_executable, "probe.py"], env=env, check=True)
                token = httpx.post(
                    base + "/api/eval/token", json=dict(city="Chennai", diet="jain")
                ).json()["token"]
            else:
                assert (
                    httpx.get(
                        base + "/api/me", headers={"Authorization": "Bearer " + token}
                    ).json()["profile"]["city"]
                    == "Chennai"
                )
                print("Restart passed")
        finally:
            process.terminate()
            process.wait()
