#!/bin/bash
set -eu
runtime=$(cd "$(dirname "$0")" && pwd)
cd "$runtime/../user"
mkdir -p ImpulsiveBurn
exec "$runtime/orbiter-production" --assets "$runtime/../assets" --data "$runtime/../data" \
    --planets "$runtime/../planets" --modules "$runtime/NativeModules" --config "$PWD/Orbiter.cfg" \
    --scenario "$runtime/gimballed-deltaglider.scn" --save "$PWD/ImpulsiveBurn/saved.scn" \
    --evidence "$PWD/ImpulsiveBurn" --run "$@"
