"""One-time preregistration of the experiment. Fails if a lock already exists."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
pins={f:hashlib.sha256((here/f).read_bytes()).hexdigest() for f in ("rules.py","validate.py","holdout.py","../mutations.py")}
assert pins["holdout.py"]=="8321530aff59be880e09fff87ccb9364d77d731d9fa637c0b408d8db88825be6"
with (here/"freeze.json").open("x") as f:json.dump(pins,f,indent=2)
print(pins)
