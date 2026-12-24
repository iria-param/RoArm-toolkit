#!/bin/sh
cd "$(dirname "$0")" && python3 scripts/hub.py --arm sim --code 1234 --open
