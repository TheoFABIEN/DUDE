"""
Helper file to discover DUDE specialists from their dedicated directory.
Each specialist live in its own folder, and is defined with two files:
a linear_head.pt (model weights) and a config.yaml (model metadata).
"""

import os
import re
import yaml

WEIGHTS_FILE = "linear_head.pt"
CONFIG_FILE = "config.yaml"
VALID_ID = re.compile(r"^[A-Za-z0-9_.-]+$")

def read_specialist_folder(folder):
    """Read and validate a specialist folder."""
    weights_path = os.path.join(folder, WEIGHTS_FILE)
    config_path = os.path.join(folder, CONFIG_FILE)
    for path in (weights_path, config_path):
        if not os.path.isfile(path):
            raise ValueError(f"missing file {os.path.basename(path)}")

    try:
        with open(config_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"invalid {CONFIG_FILE}: {e}") from e

    if not isinstance(config, dict) or not config.get("name"):
        raise ValueError(f"{CONFIG_FILE} needs a 'name' field")

    num_classes = config.get("num_classes")
    if num_classes is not None and not isinstance(num_classes, int):
        raise ValueError("'num_classes' must be an integer")

    return {
        "name": str(config["name"]),
        "description": str(config.get("description", "")),
        "version": str(config.get("version", "")),
        "author": str(config.get("author", "")),
        "contact": str(config.get("contact", "")),
        "num_classes": num_classes,
        "path": weights_path
    }


def discover_specialists(specialists_dir):
    """
    Scans specialists_dir and returns {specialists_id: metadata} for every valid specialist folder.
    Invalid folders are ignored.
    """
    specialists = {}
    if not os.path.isdir(specialists_dir):
        print(f"Specialists directory not found: {specialists_dir}", flush=True)
        return specialists

    for entry in sorted(os.listdir(specialists_dir)):
        folder = os.path.join(specialists_dir, entry)
        if not os.path.isdir(folder):
            continue
        if not VALID_ID.match(entry):
            print(f"Specialist folder '{entry}' ignored: invalid name", flush=True)
            continue
        try:
            specialists[entry] = read_specialist_folder(folder)
        except ValueError as e:
            print(f"Specialist folder {entry} ignored: {e}", flush=True)
    return specialists