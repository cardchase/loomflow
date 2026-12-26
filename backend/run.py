import copy
import os

import uvicorn


def log_config() -> dict:
    config = copy.deepcopy(uvicorn.config.LOGGING_CONFIG)
    config["formatters"]["default"].update(fmt="[%(asctime)s] %(levelprefix)s %(message)s", datefmt="%H:%M:%S")
    config["formatters"]["access"].update(fmt='[%(asctime)s] %(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s', datefmt="%H:%M:%S")
    config["loggers"]["loomflow"] = {"handlers": ["default"], "level": "INFO", "propagate": False}
    return config


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    # Reloading on every file change is handy while writing tools, but it would stop workflows that are running.
    reload = os.environ.get("LOOMFLOW_RELOAD", "").lower() in ("1", "true", "yes")
    uvicorn.run("app.main:app", host=os.environ.get("HOST", "127.0.0.1"), port=port, reload=reload,
                reload_dirs=["app", "sandbox"] if reload else None, log_config=log_config())
