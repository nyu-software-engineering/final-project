import re
import secrets

def make_slug(name):
    # lowercase, only letters/numbers/spaces/dashes
    name = name.lower()
    name = re.sub(r"[^a-z0-9\s-]", "", name)
    # spaces become dashes, clean up extra dashes
    name = re.sub(r"[\s-]+", "-", name).strip("-")
    # fallback to default
    if name == "":
        name = "household"
    # random 4 char ending to help uniqueness
    suffix = secrets.token_hex(2)
    return name + "-" + suffix