#!/usr/bin/env bash

timeout 12s systemctl --user stop carla-lab.scope
status=$?
if [[ "$status" == 124 ]]; then
    systemctl --user kill --signal=KILL carla-lab.scope
else
    exit "$status"
fi
