#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -d ../../_workspace/lib ]; then
    export PYTHONPATH="../../_workspace/lib${PYTHONPATH:+:$PYTHONPATH}"
fi
exec python3 -m flask --app app run --host 127.0.0.1 --port 8908
