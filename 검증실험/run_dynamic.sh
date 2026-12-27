#!/bin/bash
# 동적 검증: 세트 폴더마다 ExperimentRunner를 차례로(동시에 돌리지 않음, robinBaumgarten 시간 예산 때문) 돌린다.
# 결과는 MarioAI/experiments/<시각>_<세트>/에 새로 쓴다. 사용: bash run_dynamic.sh <세트이름> <맵폴더> [<세트이름> <맵폴더> ...]
cd "$(dirname "$0")/../MarioAI" || exit 1
while [ $# -ge 2 ]; do
  name=$1; levels=$2; shift 2
  out="experiments/$(date +%Y%m%d-%H%M%S)_$name"
  if [ -e "$out" ]; then echo "이미 있음: $out"; exit 1; fi
  echo "== $name: $levels -> $out ($(date +%T))"
  start=$(date +%s)
  java -cp out experiment.ExperimentRunner --levels "$levels" --trials 3 --out "$out" > /dev/null || { echo "실패: $name"; exit 1; }
  echo "   끝 $(( $(date +%s) - start ))초"
done
