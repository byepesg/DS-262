#!/usr/bin/env bash
set -euo pipefail
mkdir -p out
javac -encoding UTF-8 -d out src/pathlab/*.java
java -Xms256m -Xmx512m -cp out pathlab.Experiment resultados
